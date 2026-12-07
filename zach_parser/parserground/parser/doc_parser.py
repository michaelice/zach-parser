from pathlib import Path
from urllib.parse import urlsplit
from zach_parser.common.file_utils import read_file_from_original_url
from zach_parser.common.upload_oss import put_document
from zach_parser.common.office import convert


def doc2docx(original_url, object_name):
    source = 'doc'
    result = convert(read_file_from_original_url(original_url), source, "docx")
    return put_document("converted.docx", result)
