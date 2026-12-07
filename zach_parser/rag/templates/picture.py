# Portions adapted from RAGFlow. Changes for zach-parser include parser integration and local execution.
# Upstream portions are licensed under Apache-2.0. See THIRD_PARTY.md.
import io
import numpy as np
from PIL import Image

from zach_parser.rag.nlp import tokenize
from zach_parser.parserground.vision import OCR, LayoutRecognizer
from zach_parser.parserground.vision.seeit import draw_box
from zach_parser.common.types_utils import get_random_uuid
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)

from functools import lru_cache

get_ocr = lru_cache(maxsize=1)(OCR)


def chunk(filename, real_filename, binary, **kwargs):
    img = Image.open(io.BytesIO(binary)).convert('RGB')
    doc = {
        "docnm_kwd": filename,
        "image": img
    }
    bxs = get_ocr()(np.array(img))
    txt = "\n".join([t[0] for _, t in bxs if t[0]])
    logger.info(f"0.4, Finish OCR: ({txt[:12]} ...)")

    tokenize(doc, txt)

    layout_image = None
    lyt_image = None
    images = [img]
    detr = LayoutRecognizer("layout")
    layouts = detr.call_recognizer(images, thr=0.05)
    for i, lyt in enumerate(layouts):
        lyt_image = lyt
        layout_image = draw_box(images[i], lyt, detr.labels, 0.05)
        logger.info("0.9, layout image done")

    cks_by_page = []
    element_text_image = {"id": get_random_uuid(),
                          "content": doc["content_with_weight"],
                          "content_type": "TEXT",
                          "page_idx": [1],
                          "extra_data": {}
                          }


    cks_by_page.append(element_text_image)


    element_image = {"id": get_random_uuid(),
                     "content_type": "IMAGE",
                     "page_idx": [1],
                     "image_name": filename,
                     "extra_data": {"image": layout_image}
                     }

    cks_by_page.append(element_image)

    return cks_by_page
