import unittest

from bili_cc.bili import ServiceError, render_subtitles


class SubtitleBoundaryTests(unittest.TestCase):
    def test_invalid_numeric_fields_use_the_existing_service_error(self):
        for bad in (10 ** 500, True, False):
            with self.subTest(value=bad):
                with self.assertRaises(ServiceError) as caught:
                    render_subtitles({"body": [{"from": 0, "to": bad, "content": "caption"}]}, 10)
                self.assertEqual(caught.exception.code, "invalid_subtitle")

    def test_unrepresentable_video_duration_is_a_format_error(self):
        for duration in (10 ** 500, float("inf"), float("nan")):
            with self.subTest(duration=duration):
                with self.assertRaises(ServiceError) as caught:
                    render_subtitles({"body": [{"from": 0, "to": 1, "content": "ok"}]}, duration)
                self.assertEqual(caught.exception.code, "upstream_format")
