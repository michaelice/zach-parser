import time
import os
import json
import logging

from logging import handlers
from functools import wraps
from typing import Callable, Any, List
from fastapi.params import Body
from multiprocessing import Lock

config_lock = Lock()


def get_logger(logger_name, file_path=None):
    # Original call sites may include document text and configuration.
    # Never persist those messages in the local study edition.
    logger = logging.getLogger(logger_name)
    logger.disabled = True
    return logger


def get_trace(logger_name, file_path=None):
    return get_logger(logger_name)


log = get_logger(__name__)


def parse_body(func: Callable):
    @wraps(func)
    def wrapped(**kwargs):
        for k, v in kwargs.items():
            if isinstance(v, Body):
                kwargs[k] = v.default
        return func(**kwargs)
    return wrapped


def safe_format(template: str, **kwargs):
    for k, v in kwargs.items():
        template = template.replace("{" + k +"}", v)
    return template


def json_load(path, max_retries=3, retry_delay=0.01):
    retries = 0
    while retries < max_retries:
        try:
            content = ''
            with config_lock:
                with open(path, 'r', encoding='utf-8') as file:
                    lines = file.readlines()
                    for line in lines:
                        if line.strip():
                            content += line
                    log.debug(f"[Attempt {retries + 1}] JSON file content: \n{content}")

            if content:
                return json.loads(content)
            else:
                raise ValueError("File content is empty after reading")

        except Exception as e:
            log.error(f"Failed to decode JSON from {path} on attempt {retries + 1}: {e}")
            retries += 1
            time.sleep(retry_delay)

    raise Exception(f"Failed to decode JSON from {path} after {max_retries} retries")


def jsonl_load(path, max_retries=3, retry_delay=0.01):
    retries = 0
    while retries < max_retries:
        try:
            jsonl_result = []
            with config_lock:
                with open(path, 'r', encoding='utf-8') as file:
                    lines = file.readlines()
                    for line in lines:
                        if line.strip():
                            jsonl_result.append(json.loads(line))
                    log.debug(f"[Attempt {retries + 1}] JSON file content: \n{json.dumps(jsonl_result, ensure_ascii=False)}")

            return jsonl_result
        except Exception as e:
            log.error(f"Failed to decode JSON from {path} on attempt {retries + 1}: {e}")
            retries += 1
            time.sleep(retry_delay)

    raise Exception(f"Failed to decode JSON from {path} after {max_retries} retries")


def json_dumps(data):
    if not data:
        raise ValueError(f"json_dumps data is null.")

    try:
        data = json.dumps(data, ensure_ascii=False)
        return data
    except Exception as e:
        log.error(f"json_dumps suffer error: {e}")
        return None

def get_storage_size(s, encoding='utf-8'):
    pass
    return len(s.encode(encoding))

def truncate_string(s, max_size, encoding='utf-8'):
    pass
    encoded_str = s.encode(encoding)
    if len(encoded_str) <= max_size:
        return s


    truncated_str = s
    while len(truncated_str.encode(encoding)) > max_size:
        truncated_str = truncated_str[:-1]

    return truncated_str

def process_strings(strings, max_size, encoding='utf-8'):
    pass
    original_sizes = [get_storage_size(s, encoding) for s in strings]
    truncated_strings = [truncate_string(s, max_size, encoding) for s in strings]

    return truncated_strings, original_sizes


def all_subclasses(cls: Any) -> List[Any]:
    """Returns all known (imported) subclasses of a class."""

    return cls.__subclasses__() + [g for s in cls.__subclasses__()
                                   for g in all_subclasses(s)]
