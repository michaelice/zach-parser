# Portions adapted from RAGFlow. Changes for zach-parser include parser integration and local execution.
# Upstream portions are licensed under Apache-2.0. See THIRD_PARTY.md.
import readability
import chardet
from bs4 import BeautifulSoup

from zach_parser.rag.nlp import find_codec
from zach_parser.common.types_utils import get_random_uuid
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)

def get_encoding(file):
    with open(file,'rb') as f:
        tmp = chardet.detect(f.read())
        return tmp['encoding']

def remove_extra_newlines(text):

    lines = text.splitlines()
    non_empty_lines = [line for line in lines if line.strip() != '']


    cleaned_text = '\n'.join(non_empty_lines)
    return cleaned_text

class RAGHtmlParser:
    def __call__(self, binary):
        encoding = find_codec(binary)
        txt = binary.decode(encoding, errors="ignore")
        return self.parser_txt(txt)

    @classmethod
    def parser_txt(cls, txt):
        if not isinstance(txt, str):
            raise TypeError("txt type should be str!")
        html_doc = readability.Document(txt)
        title = html_doc.title()
        soup = BeautifulSoup(txt, 'html.parser')
        content = soup.get_text()
        content = remove_extra_newlines(content)
        txt = f"{title}\n{content}"
        sections = [{"id": get_random_uuid(),
                        "content": txt,
                        "content_type": "TEXT",
                        "page_idx": [1],
                        "extra_data": {}
                        }]
        return sections
