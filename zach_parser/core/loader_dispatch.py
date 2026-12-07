import re
import json
import base64
from io import BytesIO
from timeit import default_timer as timer
from functools import lru_cache

from zach_parser.rag.templates import presentation, general, picture
from zach_parser.rag.storage.storage_factory import STORAGE_IMPL
from zach_parser.parserground.parser import doc2docx, ppt2pptx, ppt_doc_to_pdf
from zach_parser.common.types_utils import ParserType, GENERAL_TYPE, PRESENTATION_TYPE, PICTURE_TYPE, get_random_uuid
from zach_parser.common.file_utils import read_file_from_original_url, upload2cdn
from zach_parser.common.log_utils import get_logger, get_trace
from zach_parser.common.config import SERVICE, PROMPTS, MINIO, S3
from zach_parser.model.model_api import get_vision_model
from zach_parser.common.callback_client import call_back_status

PROMPT = PROMPTS["vision_prompt"]

logger = get_logger(__name__)
tracer = get_trace(__name__)

pass

@lru_cache(maxsize=1)
def image_engine():
    from rapidocr import RapidOCR
    import os
    from pathlib import Path
    from zach_parser.common.config import get_project_base_directory
    keys = Path(os.getenv("ZACH_PARSER_RESOURCE_ROOT", get_project_base_directory())) / "rag/res/models/ocr.res"
    return RapidOCR(params={"Rec.rec_keys_path": str(keys), "Global.lang_det": "ch_mobile", "Global.lang_rec": "ch_mobile"})


FACTORY = {
    ParserType.GENERAL.value: general,
    ParserType.PRESENTATION.value: presentation,
    ParserType.PICTURE.value: picture
}

def get_parser_id_by_filename(filename):
    suffix = filename.split(".")[-1].lower()
    if suffix in GENERAL_TYPE:
        return "general"
    elif suffix in PRESENTATION_TYPE:
        return "presentation"
    elif suffix in PICTURE_TYPE:
        return "picture"
    else:
        logger.exception(f"Unsupported document extension")
        return -1

def get_bucket_name(original_url: str):
    oss_info = original_url.split("/")
    bucket = oss_info[0]
    name = oss_info[1]
    return bucket, name

def get_storage_binary(bucket, name):
    return STORAGE_IMPL.get(bucket, name)

def get_parser_config(parser_id, layout, ocr_content, rule_config):
    if parser_id == "general":
        parser_config = {"layout": layout,
                         "ocr_content": ocr_content,
                         "rules": rule_config}
    else:
        key_mapping = {
            "presentation": None,
            "picture": None}
        parser_config = key_mapping[parser_id]

    return parser_config

def file_to_pdf(to_pdf, original_url, filename):

    if original_url.endswith(".doc"):
        if to_pdf:
            logger.debug("Checking office conversion.")
            original_url = ppt_doc_to_pdf(original_url)
        else:
            logger.debug("Checking office conversion.")
            original_url = doc2docx(original_url, filename)
    elif original_url.endswith(".ppt"):
        if to_pdf:
            logger.debug("Checking office conversion.")
            original_url = ppt_doc_to_pdf(original_url)
        else:
            logger.debug("Checking office conversion.")
            original_url = ppt2pptx(original_url, filename)
    elif original_url.endswith(".docx"):
        if to_pdf:
            logger.debug("Checking office conversion.")
            original_url = ppt_doc_to_pdf(original_url)
    elif original_url.endswith(".pptx"):
        if to_pdf:
            logger.debug("Checking office conversion.")
            original_url = ppt_doc_to_pdf(original_url)
    else:
        logger.debug("Checking office conversion.")

    return original_url


def parse_file_deepdoc(request_id: str,
                       doc_id: int,
                       filename: str,
                       original_url: str,
                       from_page: int,
                       to_page: int,
                       upload_image: bool=True,
                       table_image: bool=True,
                       rule: bool=False,
                       rule_config:dict=None,
                       to_pdf: bool=False,
                       layout: bool=True,
                       ocr_content: bool = True,
                       vision: bool = False,
                       table_vision: bool = False,
                       vision_config:dict=None,
                       call_back_url: str = ""
                       ):

    def dummy(prog=None, msg=""):
        pass


    logger.info("Starting document parsing.")

    try:

        if to_page is None or to_page <= 0:
            to_page = 1000000

        logger.info("original file url={}".format(original_url))
        original_url = file_to_pdf(to_pdf, original_url, filename)
        logger.info("converted file url={}".format(original_url))

        real_filename = original_url.split("/")[-1]

        parser_id = get_parser_id_by_filename(original_url)
        logger.info("parser_id={}".format(parser_id))
        if parser_id == -1:
            raise Exception("Unsupported document type")

        chunker = FACTORY[parser_id.lower()]

        parser_config = get_parser_config(parser_id, layout, ocr_content, rule_config)

        vision_agent=None
        if vision or table_vision:
            vision_agent = get_vision_model(vision_config)
    except Exception as ex:
        logger.exception("request_id={}, Get bucket name or parser id failed: {}".format(request_id, ex))

        raise Exception("Get bucket name or parser id failed: {}".format(ex))


    try:
        st = timer()

        binary = read_file_from_original_url(original_url)
        logger.info("request_id={} From minio({}) {}, {}".format(request_id, timer() - st, original_url, filename))
    except TimeoutError:
        logger.exception("request_id={}, Minio {}, {} got timeout: Fetch file from minio timeout.".format(request_id, original_url, filename))
        raise
    except Exception as ex:
        if re.search("(No such file|not found)", str(ex)):
            logger.error(-1, "request_id={}, Can not find file {} from minio. Could you try it again?".format(request_id, filename))
        else:
            logger.error(-1, "request_id={}, Get file from minio: {}".format(request_id, ex))

        raise Exception("request_id={}, {}/{} got minio exception".format(request_id, original_url, filename))

    try:

        logger.info("filename={}, real_filename={}".format(filename, real_filename))
        cks = chunker.chunk(filename,
                            real_filename,
                            binary=binary,
                            from_page=from_page,
                            to_page=to_page,
                            callback=dummy,
                            parser_config=parser_config)
        logger.info("request_id={}, Parsing({}) {}, {} done".format(request_id, timer() - st, original_url, filename))
    except Exception as ex:
        logger.exception("request_id={}, Parsing {}, {} got exception".format(request_id, original_url, filename))

        raise Exception("request_id={}, Parsing {}/{} got exception".format(request_id, original_url, filename))


    if SERVICE["environment"] == "OBJECT_STORAGE":
        default_bucket = SERVICE["default_bucket"]


    parse_content_list = []
    for ck in cks:
        if ck["content_type"] == "IMAGE":
            try:

                logger.info("image processing")
                image_content = ck["extra_data"]["image"]
                output_buffer = BytesIO()
                if isinstance(image_content, bytes):
                    output_buffer = BytesIO(image_content)
                else:
                    image_content.save(output_buffer, format='PNG')


                logger.info("upload image")
                if upload_image:
                    if SERVICE["environment"] == "OBJECT_STORAGE":
                        STORAGE_IMPL.put(default_bucket, ck["id"] + ".png", output_buffer.getvalue())
                        url = (S3 if SERVICE['use_storage'] == 'S3' else MINIO)['prefix'].rstrip('/') + '/' + default_bucket + "/" + ck["id"] + ".png"
                    else:
                        url = upload2cdn(ck["id"] + ".png", output_buffer.getvalue())
                    ck["image_name"] = url
                    ck["url"] = url


                ck["extra_data"].pop("image", None)


                if vision:
                    logger.info("multimodal processing")
                    try:
                        output_buffer.seek(0)
                        base64_image = base64.b64encode(output_buffer.getvalue()).decode("utf-8")
                        image_vlm_prompt = PROMPTS["vision_prompt"]
                        vision_content = vision_agent.generate(base64_image, image_vlm_prompt)

                        ck["content"] = vision_content
                    except Exception as ex:
                        logger.error("request_id={}, multimodal processing of chunk {} got exception {}".format(request_id, ck["id"], ex))
                        ck["content"] = ""
                else:

                    if not ocr_content:
                        ck["content"] = ""
                    else:
                        if ck.get("content", "__no_ocr__") == "__no_ocr__":
                            logger.info("ocr processing...")
                            text = image_engine()(output_buffer.getvalue())
                            logger.info("text.txts={}".format(text.txts))
                            if text.txts is not None:
                                ck["content"] = ",".join(text.txts)
                            else:
                                ck["content"] = ""


                parse_content_list.append(ck)
            except Exception as ex:
                logger.error("processing image of chunk {}, {} got exception {}".format(default_bucket, ck["id"], ex))

                raise Exception("Saving image of chunk got exception={}".format(ex))

        elif ck["content_type"] == "TABLE" and "image" in ck["extra_data"]:
            try:
                logger.info("image of table processing")
                image_content = ck["extra_data"]["image"]
                output_buffer = BytesIO()
                if isinstance(image_content, bytes):
                    output_buffer = BytesIO(image_content)
                else:
                    image_content.save(output_buffer, format='PNG')


                if table_image:
                    if SERVICE["environment"] == "OBJECT_STORAGE":
                        STORAGE_IMPL.put(default_bucket, ck["id"] + ".png", output_buffer.getvalue())
                        url = (S3 if SERVICE['use_storage'] == 'S3' else MINIO)['prefix'].rstrip('/') + '/' + default_bucket + "/" + ck["id"] + ".png"
                    else:
                        url = upload2cdn(ck["id"] + ".png", output_buffer.getvalue())
                    ck["extra_data"]["image_name"] = url

                ck["extra_data"].pop("image", None)

                if table_vision:
                    try:
                        output_buffer.seek(0)
                        base64_image = base64.b64encode(output_buffer.getvalue()).decode("utf-8")
                        table_vlm_prompt = PROMPTS["table_prompt"]

                        table_vision_content = vision_agent.generate(base64_image, table_vlm_prompt)

                        ck["vlm_content"] = table_vision_content
                    except Exception as ex:
                        logger.error("request_id={}, multimodal processing of table {} got exception {}".format(request_id, ck["id"], ex))

                parse_content_list.append(ck)
            except Exception as ex:
                logger.error(
                    "Saving image of chunk {}, {} got exception".format(default_bucket, ck["id"]))

                raise Exception("Saving table image of chunk got exception={}".format(ex))
        else:
            parse_content_list.append(ck)


    try:
        from zach_parser.core.table_continuation import merge_continuations
        json_bytes = json.dumps(merge_continuations(parse_content_list)).encode("utf-8")
        output_buffer = BytesIO(json_bytes)
        parse_content_id = get_random_uuid()

        if SERVICE["environment"] == "OBJECT_STORAGE":
            STORAGE_IMPL.put(default_bucket, parse_content_id + ".json", output_buffer.getvalue())
            oss_url = (S3 if SERVICE['use_storage'] == 'S3' else MINIO)['prefix'].rstrip('/') + '/' + default_bucket + "/" + parse_content_id + ".json"
        else:
            oss_url = upload2cdn(parse_content_id + ".json", output_buffer.getvalue())
        logger.info("@@@Successfully finished: filename={}, request_id={}, oss_url={}".format(filename, request_id, oss_url))

    except Exception as ex:
        logger.exception("request_id={}, Saving parse content of chunk {}, {}, {} got exception".format(request_id,
                                                                                                      original_url,
                                                                                                      filename,
                                                                                                      doc_id))

        raise Exception("Could not store result: {}".format(ex))

    if oss_url is not None and "json" in oss_url and oss_url.endswith("json"):

        job_success_wrap(request_id, doc_id, call_back_url, oss_url)
    else:
        raise ValueError("Missing result location.")

    logger.debug("oss_url={}".format(oss_url))
    return oss_url

def job_success_wrap(task_id, doc_id, call_back_url, result):
    logger.info(f"Task {task_id} completed successfully, call_back_url={call_back_url}")
    if call_back_url or SERVICE["call_back_url"]:
        if call_back_url == "":
            call_back_url = SERVICE["call_back_url"]
            res_status, res_msg = call_back_status(call_back_url, "complete", task_id, doc_id, oss_url=result,
                                                   message="")
        elif call_back_url == "None":
            res_status = True
            res_msg = "no need to call back"
            logger.info(f"Task {task_id} call back url is None, no need to call back")
        else:
            res_status, res_msg = call_back_status(call_back_url, "complete", task_id, doc_id, oss_url=result,
                                                   message="")
        logger.info(f"Task {task_id} call back status={res_status}, res_msg={res_msg}")
