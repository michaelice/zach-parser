import asyncio
import multiprocessing
from typing import Dict
from datetime import datetime, timedelta, timezone

from zach_parser.common.log_utils import get_logger
from zach_parser.common import config as settings
from zach_parser.core.utils import job_fail_wrap

logger = get_logger(__name__)


JOB_EXPIRATION_TIME = timedelta(minutes=10)
JOB_WAITING_TIME = timedelta(seconds=int(settings.SERVICE["time_out"]))


class JobManager:
    def __init__(self):
        self.jobs: Dict[str, dict] = {}
        self._lock = asyncio.Lock()
        self.slots = asyncio.Semaphore(int(settings.SERVICE["max_job_number"]))
        self._executor = None

    async def init_executor(self, max_workers: int):
        pass
        self._executor = multiprocessing.get_context("spawn").Pool(max_workers)

    async def create_job(self, request_id: str, ** meta):
        pass
        async with self._lock:
            if request_id in self.jobs:
                raise ValueError("Job identifier already in use.")
            self.jobs[request_id] = {
            ** meta,
            "status": "in_progress",
            "created_at": datetime.now(timezone.utc),
            "process": None,
            "result": None
            }
            logger.info(self.jobs)

    async def cleanup_jobs(self):
        pass
        while True:
            await asyncio.sleep(300)
            now = datetime.now(timezone.utc)
            async with self._lock:
                running_jobs = 0
                keys_to_delete = []
                for key, value in list(self.jobs.items()):
                    if value["status"] in ["complete", "failed", "killed"]:
                        if "timestamp" in value and now - value["timestamp"] > JOB_EXPIRATION_TIME:
                            keys_to_delete.append(key)
                    elif value["status"] == "in_progress":
                        if "timestamp" in value and now - value["timestamp"] > JOB_WAITING_TIME:
                            keys_to_delete.append(key)
                            logger.info(f"Job {key} timed out")
                            job_fail_wrap(job_manager.jobs, key, f"Job {key} timed out")
                        else:
                            running_jobs += 1

                for key in keys_to_delete:
                    del self.jobs[key]
                    logger.info(f"Expired job removed")

                logger.info("current time={}, total jobs count={}, running jobs count={}".format(datetime.now(),
                                                                                                 len(self.jobs),
                                                                                                 running_jobs))

job_manager = JobManager()
