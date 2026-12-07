from zach_parser.rag.storage.minio_conn import RAGMinio
from zach_parser.rag.storage.s3_conn import RAGS3
from .local_conn import LocalStorage
from zach_parser.common.config import SERVICE


class StorageFactory:
    storage_mapping = {
        "MINIO": RAGMinio,
        "S3": RAGS3,
        "LOCAL": LocalStorage,
    }

    @classmethod
    def create(cls, storage):
        return cls.storage_mapping[storage]()


STORAGE_IMPL_TYPE = SERVICE['use_storage']
STORAGE_IMPL = StorageFactory.create(STORAGE_IMPL_TYPE)
