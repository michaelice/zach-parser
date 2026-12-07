# Portions adapted from RAGFlow. Changes for zach-parser include parser integration and local execution.
# Upstream portions are licensed under Apache-2.0. See THIRD_PARTY.md.
import re
import uuid

from zach_parser.rag.nlp import find_codec
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)


def get_rule_config(parser_rules):
    delimiter = "=="
    for item in parser_rules:
        if item["rule_method"] == "2":
            delimiter = item["feature_value"][0]
    return delimiter


class RAGTxtParser:
    def __call__(self, binary, parser_config):
        encoding = find_codec(binary)
        txt = binary.decode(encoding, errors="ignore")
        delimiter = get_rule_config(parser_config["rules"])
        logger.info(f"delimiter={delimiter}")
        return self.parse_txt(txt, delimiter)

    @staticmethod
    def parse_txt(txt, delimiter="=="):
        if not isinstance(txt, str):
            raise TypeError("txt type should be str!")


        delimiters = delimiter.split("|")


        sections = [txt]
        for delim in delimiters:
            new_sections = []
            for section in sections:
                new_sections.extend(filter(None, map(str.strip, section.split(delim))))
            sections = new_sections


        parsed_data = [
            {
                "id": str(uuid.uuid4()),
                "content": section + "\n",
                "content_type": "TEXT",
                "page_idx": [1],
                "extra_data": {}
            }
            for section in sections if section
        ]

        return parsed_data
