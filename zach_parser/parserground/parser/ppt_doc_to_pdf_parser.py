from pathlib import Path
from urllib.parse import urlsplit
from zach_parser.common.file_utils import read_file_from_original_url
from zach_parser.common.upload_oss import put_document
from zach_parser.common.office import convert


def ppt_doc_to_pdf(original_url):
    source = Path(urlsplit(original_url).path).suffix.lower().lstrip(".")
    result = convert(read_file_from_original_url(original_url), source, "pdf")
    return put_document("converted.pdf", result)
