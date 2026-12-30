import unittest

import httpx

from bili_cc.bili import Bilibili, ServiceError, _VideoState


class StreamTests(unittest.IsolatedAsyncioTestCase):
    async def test_closing_script_across_every_chunk_boundary(self):
        marker = b"window.__INITIAL_STATE__="
        closing = b"</script>"
        for overlap in range(len(closing)):
            state = b"x" * (2 * 65536 - len(marker) - overlap)
            body = marker + state + closing + b"ignored"
            transport = httpx.MockTransport(lambda request: httpx.Response(200, content=body))
            async with httpx.AsyncClient(transport=transport) as client:
                _, result = await Bilibili(client).get(
                    "https://www.bilibili.com/video/test", video_state=True, limit=len(body)
                )
            self.assertEqual(result, state)

    def test_every_split_of_assignment_and_invalid_reference(self):
        marker = b"window.__INITIAL_STATE__"
        doc = marker + b"   ;" + marker + b" \n\t=  {};</script>tail"
        for i in range(len(doc) + 1):
            state = _VideoState()
            self.assertTrue(state.feed(doc[:i]) or state.feed(doc[i:]))
            self.assertEqual(state.body.lstrip(), b"{};")
        state = _VideoState()
        for part in [b"x" * 65536] * 4 + [marker, b" " * 65536, b"\t"]:
            self.assertFalse(state.feed(part))
            self.assertLessEqual(len(state.body), len(marker))
        self.assertTrue(state.feed(b"={} </script>"))
        self.assertEqual(state.body, b"{} ")

    async def test_total_limit_missing_marker_and_unclosed_script(self):
        async def read(body, limit):
            transport = httpx.MockTransport(lambda request: httpx.Response(200, content=body))
            async with httpx.AsyncClient(transport=transport) as client:
                return (await Bilibili(client).get("https://www.bilibili.com/", video_state=True, limit=limit))[1]

        prefix = b"x" * 131072 + b"window.__INITIAL_STATE__={}"
        doc = prefix + b"</script>"
        self.assertEqual(await read(doc + b"tail", len(doc)), b"{}")
        self.assertEqual(await read(prefix, len(prefix)), b"{}")
        for data, limit, code in [(doc, len(doc) - 1, "upstream_too_large"),
                                  (doc, 65536, "upstream_too_large"), (b"invalid", 20, "upstream_format")]:
            with self.assertRaises(ServiceError) as error:
                await read(data, limit)
            self.assertEqual(error.exception.code, code)
