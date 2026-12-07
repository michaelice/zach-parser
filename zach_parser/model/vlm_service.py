"""Optional multimodal chat client for operator-approved endpoints."""
import json

import requests

from zach_parser.common import config as settings
from zach_parser.common.outbound import require_origin


class VisionClient:
    def __init__(self, config):
        endpoint = config["url"]
        gateway = settings.SERVICE["model_gateway_url"]
        for origin in (endpoint, gateway or endpoint):
            require_origin(origin, "ZACH_PARSER_VISION_HOSTS")
        self.url = (gateway or endpoint).rstrip("/") + "/chat/completions"
        self.headers = {"Authorization": "Bearer " + config["api_key"]}
        if gateway:
            self.headers.update({"x-model-url": endpoint, "x-model-type": "http",
                                 "x-concurrent-limit": str(config.get("concurrent_limit", 10))})
        self.options = {"model": config["model_code"], "temperature": config.get("temperature", 0.8),
                        "top_p": config.get("top_p", 0.6), "max_tokens": config.get("max_tokens", 1024)}

    def generate(self, img_url, prompt, stream=False):
        image = img_url if img_url.startswith("data:") else "data:image/png;base64," + img_url
        parts = [{"type": "image_url", "image_url": {"url": image}}, {"type": "text", "text": prompt}]
        body = dict(self.options, stream=stream, messages=[{"role": "user", "content": parts}])
        with requests.Session() as session:
            session.trust_env = False
            with session.post(self.url, headers=self.headers, json=body, timeout=(5, 120),
                              allow_redirects=False, stream=stream) as response:
                if response.status_code != 200:
                    raise ValueError("Vision endpoint rejected the request.")
                if not stream:
                    return response.json()["choices"][0]["message"]["content"]
                pieces = []
                for line in response.iter_lines():
                    if line.startswith(b"data:"):
                        event = line[5:].strip()
                        if event == b"[DONE]":
                            break
                        choices = json.loads(event).get("choices", [])
                        if choices:
                            pieces.append(choices[0].get("delta", {}).get("content") or "")
                return "".join(pieces)
