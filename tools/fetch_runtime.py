"""Prepare external runtime resources using the pinned public manifest."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory
import zipfile


def digest(path):
    with path.open("rb") as f:
        h = hashlib.sha256()
        for chunk in iter(lambda: f.read(1048576), b""):
            h.update(chunk)
        return h.hexdigest()


def prepare(root):
    root.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(Path(__file__).with_name("public-resources.json").read_text())
    for item in manifest:
        targets = [root / name for name in item["targets"]]
        if targets and all(p.exists() and digest(p) == item["sha256"] for p in targets):
            continue
        with TemporaryDirectory(dir=root) as temp:
            blob = Path(temp) / "download"
            subprocess.run(["curl", "--fail", "--location", "--retry", "3", "--silent",
                            "--show-error", "--connect-timeout", "20", "--max-time", "600",
                            "--output", str(blob), item["url"]], check=True)
            if digest(blob) != item["sha256"]:
                raise ValueError("Runtime resource failed integrity verification: " + item["url"])
            for target in targets:
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(blob, target)
            if item["url"].endswith("/punkt_tab.zip"):
                with zipfile.ZipFile(blob) as z:
                    for name in ("english/abbrev_types.txt", "english/collocations.tab",
                                 "english/ortho_context.tab", "english/sent_starters.txt", "README"):
                        target = root / "nltk_data/tokenizers/punkt_tab" / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(z.read("punkt_tab/" + name))
            if item["url"].endswith(".tgz"):
                with tarfile.open(blob) as tar:
                    for name in ("swagger-ui-bundle.js","swagger-ui.css","LICENSE","NOTICE"):
                        target = root / "static" / name
                        target.parent.mkdir(parents=True, exist_ok=True)
                        target.write_bytes(tar.extractfile("package/" + name).read())
    print("Runtime resources are ready.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    prepare(parser.parse_args().destination.resolve())
