import unittest

import httpx

from bili_cc.bili import Bilibili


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
