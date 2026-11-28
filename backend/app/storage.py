"""Private photo storage.

Two backends, chosen by STORAGE_BACKEND:
- "s3":    MinIO (or any S3-compatible server). URIs look like  s3://grievance-images/2026/11/IMG-AB12CD34EF.jpg
- "local": files under IMAGES_DIR.                URIs look like  images/2026/11/IMG-AB12CD34EF.jpg

Photos are never public. They are read back only through API endpoints that check who is asking.
"""
import io
import logging
import time
from pathlib import Path

from .config import settings

log = logging.getLogger("nagarseva.storage")
_client = None


def _s3():
    global _client
    if _client is None:
        from minio import Minio
        _client = Minio(settings.s3_endpoint, access_key=settings.s3_access_key,
                        secret_key=settings.s3_secret_key, secure=settings.s3_secure,
                        region=settings.s3_region)
    return _client


def init_storage(retries: int = 30) -> None:
    """Make sure the bucket (or folder) exists. Waits for MinIO to start."""
    if settings.storage_backend != "s3":
        settings.images_dir.mkdir(parents=True, exist_ok=True)
        return
    last = None
    for _ in range(retries):
        try:
            if not _s3().bucket_exists(settings.s3_bucket):
                _s3().make_bucket(settings.s3_bucket)
            log.info("photo storage ready: s3://%s", settings.s3_bucket)
            return
        except Exception as e:  # MinIO still starting
            last = e
            time.sleep(1)
    raise RuntimeError(f"photo storage not reachable: {last}")


def put(key: str, data: bytes, content_type: str = "image/jpeg") -> str:
    """Store bytes under key (e.g. '2026/11/IMG-x.jpg'); return the URI saved in the database."""
    if settings.storage_backend == "s3":
        _s3().put_object(settings.s3_bucket, key, io.BytesIO(data), len(data), content_type=content_type)
        return f"s3://{settings.s3_bucket}/{key}"
    p = settings.images_dir / key
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return str(Path("images") / key)


def _split_s3(uri: str) -> tuple[str, str]:
    bucket, _, key = uri.removeprefix("s3://").partition("/")
    return bucket, key


def _local_path(uri: str) -> Path:
    p = (settings.images_dir / Path(uri).relative_to("images")).resolve()
    if settings.images_dir.resolve() not in p.parents:
        raise ValueError("bad image path")
    return p


def get(uri: str) -> bytes:
    if uri.startswith("s3://"):
        bucket, key = _split_s3(uri)
        r = _s3().get_object(bucket, key)
        try:
            return r.read()
        finally:
            r.close()
            r.release_conn()
    return _local_path(uri).read_bytes()


def delete(uri: str) -> None:
    try:
        if uri.startswith("s3://"):
            bucket, key = _split_s3(uri)
            _s3().remove_object(bucket, key)
        else:
            _local_path(uri).unlink(missing_ok=True)
    except Exception as e:
        log.warning("could not delete %s: %s", uri, e)


def exists(uri: str) -> bool:
    try:
        if uri.startswith("s3://"):
            bucket, key = _split_s3(uri)
            _s3().stat_object(bucket, key)
            return True
        return _local_path(uri).exists()
    except Exception:
        return False
