import os
from io import BytesIO
from zach_parser.rag.storage.storage_factory import STORAGE_IMPL
from zach_parser.common.file_utils import upload2cdn
from zach_parser.common.types_utils import get_random_uuid
from zach_parser.common.config import SERVICE, MINIO
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)


default_bucket = SERVICE["default_bucket"]


def put_document(object_name, data):
    from pathlib import Path
    from urllib.parse import urlsplit
    from zach_parser.common.config import S3
    suffix = Path(urlsplit(object_name).path).suffix.lower()
    if not suffix.isascii() or len(suffix) > 12:
        raise ValueError("Invalid document suffix.")
    name = get_random_uuid() + suffix
    if SERVICE["environment"] != "OBJECT_STORAGE":
        return upload2cdn(name, data)
    STORAGE_IMPL.put(default_bucket, name, data)
    prefix = (S3 if SERVICE["use_storage"] == "S3" else MINIO)["prefix"]
    return prefix.rstrip("/") + "/" + default_bucket + "/" + name


def upload_oss_api(file):
    return put_document(file.filename, file.file.read())


def upload_file(file_path, object_name):
    with open(file_path, "rb") as stream:
        return put_document(object_name, stream.read())
