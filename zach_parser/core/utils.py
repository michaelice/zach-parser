from datetime import datetime, timezone

from zach_parser.common import config as settings
from zach_parser.common.log_utils import get_logger
from zach_parser.common.callback_client import call_back_status

logger = get_logger(__name__)


def validate_pages(start_page, end_page):

    if start_page:
        if not start_page.isdigit():
            raise Exception("start_page must be a valid integer.")
        start_page = int(start_page)
        if start_page < 1:
            raise Exception("start_page must be greater than or equal to 1.")
    else:
         raise Exception("start_page must be greater than or equal to 1.")

    if end_page != "":

        end_page = int(end_page)
        if end_page < 1:
            raise Exception("end_page must be a positive integer or empty.")
        logger.info(f"start_page={start_page} end_page={end_page}")
        if end_page < start_page:
            raise Exception("end_page must be greater than or equal to start_page.")
    else:
        end_page = 1000000

    return start_page, end_page


def job_fail_wrap(jobs, task_id, ex):
    jobs[task_id]["status"] = "failed"
    jobs[task_id]["result"] = {"error": str(ex)}
    jobs[task_id]["timestamp"] = datetime.now(timezone.utc)
    doc_id = jobs[task_id]["doc_id"]
    call_back_url = jobs[task_id]["call_back_url"]
    logger.error(f"Task {task_id}, doc {doc_id}, {jobs[task_id]['filename']} failed: {ex}")
    if "no attribute" in str(ex) or "not iterable" in str(ex):
        ex = "Could not parse the document. Check its format and completeness."
    if call_back_url or settings.SERVICE["call_back_url"]:
        if call_back_url == "":
            call_back_url = settings.SERVICE["call_back_url"]
            res_status, res_msg = call_back_status(call_back_url,
                                                   "failed",
                                                   task_id,
                                                   doc_id,
                                                   oss_url="",
                                                   message=str(ex))
        elif call_back_url == "None":
            res_status = True
            res_msg = "no need to call back"
            logger.info(f"Task {task_id} call back url is None, no need to call back")
        else:
            res_status, res_msg = call_back_status(call_back_url,
                                                   "failed",
                                                   task_id,
                                                   doc_id,
                                                   oss_url="",
                                                   message=str(ex))

        logger.error(f"Task {task_id} call back status={res_status}, res_msg={res_msg}")
