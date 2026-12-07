import unittest
from unittest.mock import patch
import os
from zach_parser.model.model_api import get_vision_model


class VisionTests(unittest.TestCase):
    def test_origin_required(self):
        with patch.dict(os.environ, {"ZACH_PARSER_VISION_HOSTS": ""}):
            with self.assertRaises(ValueError):
                get_vision_model({"url":"http://localhost:8100/v1","model_code":"test","api_key":"unused"})

    def test_response_and_no_redirects(self):
        with patch.dict(os.environ, {"ZACH_PARSER_VISION_HOSTS": "localhost:8100"}), patch(
            "zach_parser.model.vlm_service.requests.Session") as mock:
            post = mock.return_value.__enter__.return_value.post
            response = post.return_value.__enter__.return_value
            response.status_code = 200
            response.json.return_value = {"choices":[{"message":{"content":"sample"}}]}
            client = get_vision_model({"url":"http://localhost:8100/v1","model_code":"test","api_key":"unused"})
            self.assertEqual(client.generate("AA==","Describe."), "sample")
            self.assertFalse(post.call_args.kwargs["allow_redirects"])
            self.assertEqual(post.call_args.args[0], "http://localhost:8100/v1/chat/completions")
