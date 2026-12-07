import os
from pathlib import Path
import asyncio
import json
from contextlib import asynccontextmanager
from concurrent.futures.process import ProcessPoolExecutor
from datetime import datetime, timezone
from fastapi.openapi.docs import get_swagger_ui_html
from fastapi import FastAPI, Form, BackgroundTasks, File, UploadFile
from fastapi.staticfiles import StaticFiles

from zach_parser.core.job_manager import job_manager
from zach_parser.core.utils import validate_pages
from zach_parser.core.process_executor import start_deep_parse_task
from zach_parser.core.schemas import (exception2callback, success2callback, running2callback, fail2callback,
                                  null2callback, terminate2callback, notask2callback, success2resp, fail2resp)
from zach_parser.common import config as settings
from zach_parser.common.upload_oss import upload_oss_api
from zach_parser.common.log_utils import get_logger
from zach_parser.parserground.parser import ppt_doc_to_pdf


logger = get_logger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    pass


    app.state.executor = ProcessPoolExecutor(
        max_workers=settings.SERVICE["max_job_number"]
    )
    logger.info(">>>>> ProcessPoolExecutor initialized <<<<<<")


    cleanup_task = asyncio.create_task(job_manager.cleanup_jobs())

    yield


    app.state.executor.shutdown(wait=True)
    logger.info(">>>>> ProcessPoolExecutor shutdown <<<<<<")


    cleanup_task.cancel()
    try:
        await cleanup_task
    except asyncio.CancelledError:
        pass


    for key, value in job_manager.jobs.items():
        logger.info(f"Final status: {key} - {value['status']}")


app = FastAPI(
    title="zach-parser",
    version="0.3.0",
    description="Parse documents with OCR, layout analysis and table recognition.",
    docs_url=None, redoc_url=None,
    lifespan=lifespan
)
from fastapi import HTTPException
from fastapi.responses import FileResponse
from zach_parser.rag.storage.storage_factory import STORAGE_IMPL


@app.get("/objects/{bucket}/{key}", include_in_schema=False)
def object_download(bucket: str, key: str):
    if settings.SERVICE["use_storage"] != "LOCAL":
        raise HTTPException(404)
    path = STORAGE_IMPL.path(bucket, key)
    if not path.is_file():
        raise HTTPException(404)
    return FileResponse(path, headers={"Content-Disposition": "attachment", "X-Content-Type-Options": "nosniff"})


app.mount("/static", StaticFiles(directory=Path(os.environ.get("ZACH_PARSER_RESOURCE_ROOT", ".runtime")) / "static", check_dir=False), name="static")

@app.get("/docs", include_in_schema=False)
@app.get("/local_docs", include_in_schema=False)
async def custom_swagger_ui_html():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title=app.title + " - Swagger UI",
        swagger_js_url="/static/swagger-ui-bundle.js",
        swagger_css_url="/static/swagger-ui.css",
        swagger_favicon_url="data:,",

    )


@app.post("/loader/upload", tags=["oss-io"], summary='Upload a document')
def upload_to_oss(
    file: UploadFile = File(
        description='Document bytes and original filename.'
    )
):
    try:
        url = upload_oss_api(file)
        return success2callback(message="upload file to oss successfully",
                                data=url)
    except Exception as e:
        logger.error(f"upload file job raise error: {e}")
        return fail2callback(message=f"upload file to oss failed, error: {e}")


@app.post("/loader/deep_parse/async", tags=["loader"], summary='Submit a parsing job')
async def deep_parse_async(
        background_tasks: BackgroundTasks,
        request_id: str = Form(default="sample-request", description='Unique job identifier.'),
        doc_id: int = Form(default=123456, description='Document identifier for callbacks.'),
        filename: str = Form(default="image_table.pdf", description='Original filename and extension.'),
        original_url: str = Form(
            default="",
            description='Input document URL.'
        ),
        start_page: str = Form(default="1", description='First page, starting at one.'),
        end_page: str = Form(default="", description='Last page, or empty for the final page.'),
        upload_image: bool = Form(default=True, description='Upload extracted images.'),
        table_image: bool = Form(default=True, description='Upload images of tables.'),
        parser_rule: str = Form(default="", description='JSON array of parsing rules.'),
        to_pdf: bool = Form(default=False, description='Convert office input to PDF first.'),
        layout: bool = Form(default=True, description='Enable layout analysis.'),
        ocr_content: bool = Form(default=True, description='Extract text from images.'),
        vision: bool = Form(default=False, description='Enable image descriptions.'),
        table_vision: bool = Form(default=False, description='Enable visual table descriptions.'),
        vision_config: str = Form(description='Vision provider configuration in JSON format.', default='{}'),
        call_back_url: str = Form(default="", description='Optional callback URL.')
        ):

    try:

        from zach_parser.common.outbound import require_origin
        if call_back_url and call_back_url != "None":
            require_origin(call_back_url, "ZACH_PARSER_CALLBACK_HOSTS")
        start_page, end_page = validate_pages(start_page, end_page)


        logger.info(f"Request {request_id} async job created")
        vision_config_dict = json.loads(vision_config)
        parser_rule = '[{"rule_method":"3","feature_value":["ROW_HEADER"]}]' if parser_rule == "" else parser_rule
        rule_config_dict = json.loads(parser_rule)
        await job_manager.create_job(
            request_id,
            filename=filename,
            doc_id=doc_id,
            call_back_url=call_back_url
        )

        background_tasks.add_task(
            start_deep_parse_task,
            request_id,
            request_id=request_id,
            doc_id=doc_id,
            filename=filename,
            original_url=original_url,
            from_page=start_page - 1,
            to_page=end_page,
            upload_image=upload_image,
            table_image=table_image,
            rule_config=rule_config_dict,
            to_pdf=to_pdf,
            layout=layout,
            ocr_content=ocr_content,
            vision=vision,
            table_vision=table_vision,
            vision_config=vision_config_dict,
            call_back_url=call_back_url
        )

        logger.info(f"Request {request_id} async job return status")
        return success2resp("parser job created")
    except Exception as e:
        logger.error(f"request_id {request_id} async job raise error: {e}")
        return fail2resp(e)


@app.post("/loader/status", tags=["loader"], summary='Get job status')
async def file_parse_status(
    request_id: str = Form(description='Job identifier.', examples=["sample-request"]),
):
    logger.debug("status job_manager.jobs={}".format(job_manager.jobs))
    if request_id not in job_manager.jobs:
        return null2callback(message=f"Unknown job {request_id}")

    else:
        task_info = job_manager.jobs[request_id]
        if task_info["status"] == "in_progress":
            return running2callback(message=f"Job {request_id} is running")

        elif task_info["status"] == "complete":
            return success2callback(message=f"Job {request_id} completed",
                             data=task_info['result'])

        else:
            return exception2callback(message=f"Job {request_id} did not complete")


@app.post("/loader/kill_task", tags=["loader"], summary='Cancel a parsing job')
async def kill_parser_task(
        request_id: str = Form(description='Job identifier to cancel.', examples=["sample-request"])
):
    try:

        if request_id not in job_manager.jobs:
            return null2callback(message="Unknown job")

        task_info = job_manager.jobs[request_id]


        if task_info["status"] != "in_progress":
            return notask2callback(message="Job is not running")


        task_info["status"] = "killed"


        process = task_info.get("process")
        if process and process.is_alive():
            process.terminate()
            await asyncio.sleep(2)
            if process.is_alive():
                process.kill()

        logger.info(f"request_id={request_id} process killed")


        task_info["status"] = "killed"
        task_info["result"] = {"result": "Cancelled by caller"}
        task_info["timestamp"] = datetime.now(timezone.utc)

        return success2callback(message="Job cancelled")

    except ProcessLookupError:
        logger.error(f"Worker not found")
        return null2callback(message="Worker not found")

    except Exception as e:
        logger.error(f"Cancellation failed")
        return terminate2callback(message=f"Cancellation failed")


@app.post("/document/conversion", tags=["convert"], summary='Convert an office document to PDF')
async def convert_to_pdf(
        original_url: str = Form(
            default="",
            description='Input office document URL.'
        ),
):
    try:
        pdf_original_url = ppt_doc_to_pdf(original_url)
        return success2callback(message="PDF conversion completed",
                                data=pdf_original_url)

    except Exception as e:
        return fail2callback(message=f"PDF conversion failed")
