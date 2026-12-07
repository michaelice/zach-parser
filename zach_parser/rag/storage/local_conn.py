import os
from pathlib import Path
from tempfile import NamedTemporaryFile


class LocalStorage:
    def __init__(self):
        self.root = Path(os.getenv("ZACH_PARSER_OBJECT_ROOT", ".runtime/objects")).resolve()
        self.root.mkdir(parents=True, exist_ok=True)

    def path(self, bucket, key):
        if any(not p or p in {".", ".."} or "/" in p or "\\" in p for p in (bucket, key)):
            raise ValueError("Invalid object key.")
        path = (self.root / bucket / key).resolve()
        if not path.is_relative_to(self.root):
            raise ValueError("Invalid object location.")
        return path

    def put(self, bucket, key, data):
        dest = self.path(bucket, key)
        dest.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=dest.parent, delete=False) as output:
            output.write(data)
        Path(output.name).replace(dest)

    def get(self, bucket, key):
        return self.path(bucket, key).read_bytes()
