#  Copyright 2024 The InfiniFlow Authors. All Rights Reserved.
# Portions adapted from RAGFlow. Changes for zach-parser include parser integration and local execution.
# Upstream portions are licensed under Apache-2.0. See THIRD_PARTY.md.
import base64
import os
import re
import time
import enum
import copy
import pdfplumber
import pandas as pd
import urllib.request
import requests
from urllib.parse import quote
from PIL import Image
from io import BytesIO
from numpy import ndarray
from pandas import DataFrame
from pydantic import BaseModel, Field, ConfigDict, validator
from typing import Optional, Iterable, List
from abc import abstractmethod

from zach_parser.common import config as settings
from zach_parser.common.config import SERVICE
from zach_parser.common.types_utils import get_random_uuid
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)


def thumbnail_img(filename, blob):
    """
    MySQL LongText max length is 65535
    """
    filename = filename.lower()
    if re.match(r".*\.pdf$", filename):
        pdf = pdfplumber.open(BytesIO(blob))
        buffered = BytesIO()
        resolution = 32
        img = None
        for _ in range(10):

            pdf.pages[0].to_image(resolution=resolution).annotated.save(buffered, format="png")
            img = buffered.getvalue()
            if len(img) >= 64000 and resolution >= 2:
                resolution = resolution / 2
                buffered = BytesIO()
            else:
                break
        return img

    elif re.match(r".*\.(jpg|jpeg|png|tif|gif|icon|ico|webp)$", filename):
        image = Image.open(BytesIO(blob))
        image.thumbnail((30, 30))
        buffered = BytesIO()
        image.save(buffered, format="png")
        return buffered.getvalue()

    elif re.match(r".*\.(ppt|pptx)$", filename):
        from zach_parser.common.office import convert, page_images
        img = next(page_images(convert(blob, filename.rsplit(".", 1)[-1], "pdf"), 0, 1))
        img.thumbnail((96, 96))
        out = BytesIO()
        img.save(out, format="PNG")
        return out.getvalue()
    return None


def thumbnail(filename, blob):
    img = thumbnail_img(filename, blob)
    if img is not None:
        return settings.SERVICE["IMG_BASE64_PREFIX"] +\
            base64.b64encode(img).decode("utf-8")
    else:
        return ''


def traversal_files(base):
    for root, ds, fs in os.walk(base):
        for f in fs:
            fullname = os.path.join(root, f)
            yield fullname


def read_file_from_original_url(url_path, retries=3, delay=5):
    pass
    from urllib.parse import urlsplit, unquote
    from zach_parser.rag.storage.storage_factory import STORAGE_IMPL
    from zach_parser.common.config import MINIO
    prefix = MINIO["prefix"].rstrip("/") + "/"
    if SERVICE["use_storage"] == "LOCAL" and url_path.startswith(prefix):
        bucket, key = unquote(url_path[len(prefix):]).split("/", 1)
        return STORAGE_IMPL.get(bucket, key)
    address = urlsplit(url_path)
    allowed = set(os.getenv("ZACH_PARSER_INPUT_HOSTS", "").split(","))
    if address.scheme not in {"https", "http"} or address.netloc not in allowed:
        raise ValueError("Input origin must be configured by the operator.")
    response = requests.get(url_path, timeout=(5, 60), allow_redirects=False)
    if response.status_code != 200:
        raise ValueError("Could not retrieve input document.")
    return response.content


def upload2cdn(file_name, object) -> str:
    files = {'file': (file_name, object)}
    endpoint = SERVICE["cdn_upload_url"]
    if not endpoint:
        raise ValueError("Configure the complete CDN upload URL before using this mode.")
    resp = requests.post(endpoint, headers={"User-Agent": "zach-parser"}, files=files,
                         timeout=(5, 60), allow_redirects=False)
    resp.raise_for_status()
    data = resp.json()
    if not data.get("success"):
        raise Exception(f"upload2cdn failed: {data['msg']}")
    if "link" in data["data"].keys():
        return data["data"]["link"]
    else:
        raise Exception(f"upload2cdn failed: {data}")


def analyse_table(binary_content):
    xl = pd.ExcelFile(BytesIO(binary_content))
    for name in xl.sheet_names:
        df = pd.read_excel(xl, name)
        page_index = 1
        content = data2markdown(df)
        yield TableChunk(content=content, page_idx=page_index, data=df)
        page_index += 1


def data2markdown(data):
    if isinstance(data, ndarray):
        data = DataFrame(data)
    data.fillna("", inplace=True)
    markdown = data.to_markdown(index=False)
    return markdown


class ContentType(str, enum.Enum):
    TABLE = "TABLE"
    TITLE = "TITLE"
    TEXT = "TEXT"
    PARSED_TABLE = "PARSED_TABLE"
    IMAGE = "IMAGE"
    OUTLINE = "OUTLINE"


class Chunk(BaseModel):
    id: str = Field(description="Chunk identifier", default_factory=lambda: get_random_uuid())
    content: str = Field(description="Chunk text")
    content_type: ContentType = Field(description="Chunk type", default=ContentType.TEXT)
    page_idx: list[int] = Field(description="One-based page numbers", default=[1])
    extra_data: dict = Field(description="Additional attributes", default_factory=dict)

    def to_json(self):
        return self.model_dump(exclude_none=True)

    @classmethod
    def from_dict(cls, data: dict) -> "Chunk":
        content_type = data["content_type"]
        cls: type[BaseModel] = _content_type2cls[content_type]
        return cls.model_validate(data)


class TextChunk(Chunk):
    content_type: ContentType = ContentType.TEXT


class TableChunk(Chunk):
    model_config = ConfigDict(arbitrary_types_allowed=True)
    content_type: ContentType = ContentType.TABLE
    data: Optional[ndarray | DataFrame] = Field(description="Table data", default=None)
    content: str = Field(description="Table text in Markdown", default=None)

    def to_json(self):
        rs = self.model_dump(exclude_none=True, exclude={"data"})
        return rs

    @validator('data', pre=True, always=True)
    def set_content_based_on_data(cls, v, values, **kwargs):
        if values.get("content") is None:
            content = data2markdown(v)
            values["content"] = content
            return v
        return v


_content_type2cls = {
    ContentType.TABLE: TableChunk
}


def merge_chunks(chunks: Iterable[Chunk], joiner="\n") -> Iterable[Chunk]:
    acc = ""
    cur_text_page_idx = [1]
    for chunk in chunks:
        if chunk.content_type == ContentType.TEXT and not chunk.content:
            continue

        if chunk.content_type == ContentType.TEXT:
            if chunk.page_idx[0] == cur_text_page_idx[0]:
                acc = joiner.join([acc, chunk.content])
            else:
                if acc.strip():
                    yield TextChunk(content=acc, page_idx=cur_text_page_idx)
                acc = chunk.content
                cur_text_page_idx = chunk.page_idx

        else:
            if acc.strip():
                yield TextChunk(content=acc, page_idx=cur_text_page_idx)
            acc = ""
            yield chunk
    if acc.strip():
        yield TextChunk(content=acc, page_idx=cur_text_page_idx)


def get_batched_data(data: Iterable, batch_size: int) -> Iterable[list]:
    pass
    batch = []
    for item in data:
        batch.append(item)
        if len(batch) == batch_size:
            yield batch
            batch = []
    if batch:
        yield batch


def merge_cut_texts(texts: Iterable[str], min_len: int, max_len: int) -> Iterable[str]:
    acc = ""
    for text in texts:
        acc += text
        if len(acc) < min_len:
            continue
        if len(acc) > max_len:
            for item in get_batched_data(acc, max_len):
                item = "".join(item)
                if len(item) >= min_len:
                    yield item
                    acc = ""
                else:
                    acc = item
        else:
            yield acc
            acc = ""
    if acc:
        yield acc


class AbstractSplitter:
    def __init__(self, invalid_chunks: List[str] = []):
        self.invalid_chunks = invalid_chunks

    @abstractmethod
    def split(self, text: str) -> List[str]:
        raise NotImplementedError

    def split_chunk(self, chunk: Chunk) -> Iterable[Chunk]:
        if chunk.content_type == ContentType.IMAGE or chunk.content_type == ContentType.OUTLINE:

            yield chunk
        else:

            for content in self.split(chunk.content):

                if content in self.invalid_chunks:
                    continue
                if content.strip():
                    chunk_dict = copy.copy(chunk.to_json())
                    chunk_dict["content"] = content
                    del chunk_dict["id"]
                    yield Chunk.from_dict(chunk_dict)


class BaseSplitter(AbstractSplitter):

    def __init__(self,
                 separator="\n|。|？|\\?|！|！|，",
                 parse_table=False,
                 max_len=200,
                 min_len=20,
                 **kwargs):
        super().__init__(**kwargs)
        self.parse_table = parse_table
        self.separator = separator
        self.max_len = max_len
        self.min_len = min_len

    def _parse_text(self, text: str) -> str:
        return text

    def split(self, text: str) -> Iterable[str]:
        texts = re.split(self.separator, text)
        texts = [self._parse_text(t) for t in texts]
        mcs = list(merge_cut_texts(texts, self.min_len, self.max_len))
        yield from mcs
