"""Convert a single document in an isolated office profile."""

import subprocess
from pathlib import Path
from tempfile import TemporaryDirectory
import pypdfium2 as pdfium


def convert(data, source, target):
    if source not in {"doc", "docx", "ppt", "pptx", "wmf"} or target not in {"pdf", "docx", "pptx"}:
        raise ValueError("Unsupported conversion.")
    with TemporaryDirectory() as directory:
        root = Path(directory)
        path = root / ("document." + source)
        path.write_bytes(data)
        subprocess.run(["soffice", "-env:UserInstallation=" + (root / "profile").as_uri(),
                        "--headless", "--convert-to", target, "--outdir", directory, str(path)],
                       cwd=directory, check=True, timeout=120, capture_output=True)
        return path.with_suffix("." + target).read_bytes()


def page_images(data, first=0, last=None):
    from contextlib import closing
    with closing(pdfium.PdfDocument(data)) as doc:
        for i in range(first, min(len(doc), last if last is not None else len(doc))):
            page = doc[i]
            bitmap = page.render(scale=1.5)
            try:
                yield bitmap.to_pil().convert("RGB").copy()
            finally:
                bitmap.close()
                page.close()
