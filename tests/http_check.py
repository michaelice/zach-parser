"""Run one end-to-end parse against a local instance."""
import argparse
import json
from pathlib import Path
import time
import uuid
import requests

def check(base, path, expected=None):
    session = requests.Session()
    session.trust_env = False
    def post(route, **kwargs):
        response = session.post(base + route, timeout=120, **kwargs)
        response.raise_for_status()
        return response.json()
    with path.open("rb") as stream:
        uploaded = post("/loader/upload", files={"file": (path.name, stream)})
    assert uploaded["status"] == "success", uploaded
    job = uuid.uuid4().hex
    started = post("/loader/deep_parse/async", data={"filename": path.name,
                   "original_url": uploaded["data"], "request_id": job})
    assert started["status"] == "success", started
    deadline = time.monotonic() + 900
    while time.monotonic() < deadline:
        result = post("/loader/status", data={"request_id": job})
        if result["status"] != "in_progress":
            assert result["status"] == "success", result
            output = session.get(result["data"], timeout=60)
            output.raise_for_status()
            payload = output.json()
            assert payload, "Empty parser result"
            if expected:
                assert expected in json.dumps(payload, ensure_ascii=False), "Expected text missing"
            return payload
        time.sleep(0.5)
    raise TimeoutError("Job did not finish.")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path)
    parser.add_argument("--base", default="http://127.0.0.1:8080")
    parser.add_argument("--expect")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    data = check(args.base, args.file, args.expect)
    if args.output:
        args.output.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    print("End-to-end parse passed.")
