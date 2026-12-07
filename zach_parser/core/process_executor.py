import asyncio
import multiprocessing
from datetime import datetime, timezone

from zach_parser.common import config as settings
from zach_parser.core.job_manager import job_manager
from zach_parser.core.utils import job_fail_wrap
from zach_parser.core import loader_dispatch as loader_api
from zach_parser.common.log_utils import get_logger

logger = get_logger(__name__)


def process_wrapper(fn, queue, *args, **kwargs):
    pass
    try:
        result = fn(*args, **kwargs)
        queue.put(result)
    except Exception as e:
        queue.put(e)


async def run_in_process(fn, *args, **kwargs):
    pass
    timeout = int(settings.SERVICE["time_out"])
    ctx = multiprocessing.get_context("spawn")
    queue = ctx.Queue(maxsize=1)
    process = ctx.Process(target=process_wrapper, args=(fn, queue, *args), kwargs=kwargs)
    process.start()
    request_id = kwargs["request_id"]
    job = job_manager.jobs[request_id]
    job["process"] = process
    deadline = asyncio.get_running_loop().time() + timeout
    from queue import Empty
    try:
        while True:
            try:
                return queue.get_nowait()
            except Empty:
                if not process.is_alive():
                    raise RuntimeError("Worker exited without a result.")
                if asyncio.get_running_loop().time() >= deadline:
                    raise TimeoutError("Worker exceeded the configured timeout.")
            await asyncio.sleep(0.1)
    finally:
        if process.is_alive():
            process.terminate()
        process.join(2)
        if process.is_alive():
            process.kill()
            process.join()
        queue.close()
        job["process"] = None


async def start_deep_parse_task(task_id: str, **kwargs):
    pass
    try:
        logger.info("Parser worker started.")

        async with job_manager.slots:
            if job_manager.jobs[task_id]["status"] != "in_progress":
                return
            result = await run_in_process(loader_api.parse_file_deepdoc, **kwargs)
        if job_manager.jobs[task_id]["status"] == "killed":
            return
        if isinstance(result, str) and result.endswith(".json"):
            job_manager.jobs[task_id]["result"] = result
            job_manager.jobs[task_id]["status"] = "complete"
            job_manager.jobs[task_id]["timestamp"] = datetime.now(timezone.utc)
            logger.debug("job_manager success={}".format(job_manager.jobs))
            doc_id = job_manager.jobs[task_id]["doc_id"]
            logger.info(f"Task {task_id}, doc {doc_id}, {job_manager.jobs[task_id]['filename']} completed successfully.")
        else:
            job_fail_wrap(job_manager.jobs, task_id, result)
    except Exception as ex:
        if job_manager.jobs[task_id]["status"] == "killed":
            return
        job_fail_wrap(job_manager.jobs, task_id, ex)
