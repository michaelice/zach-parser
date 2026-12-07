"""Limit optional outbound integrations to explicit operator-selected origins."""
import os
from urllib.parse import urlsplit


def require_origin(url, setting):
    parts = urlsplit(url)
    allowed = {v.strip() for v in os.environ.get(setting, "").split(",") if v.strip()}
    if parts.scheme not in {"http", "https"} or parts.username or parts.password or parts.netloc not in allowed:
        raise ValueError("The operator must enable this integration origin.")
