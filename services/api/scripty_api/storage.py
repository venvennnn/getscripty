"""Object storage. Production uses S3-compatible storage. Tests use the filesystem."""

from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path
from typing import Any, Protocol

from scripty_api.settings import get_settings


class StorageError(Exception):
    pass


class Storage(Protocol):
    def ensure_ready(self) -> None: ...

    def ping(self) -> None: ...

    def write_bytes(self, key: str, data: bytes) -> None: ...

    def exists(self, key: str) -> bool: ...

    def size(self, key: str) -> int: ...

    def sha256(self, key: str) -> str: ...

    def presign_put(self, key: str, content_type: str, ttl_seconds: int) -> str: ...


class FilesystemStorage:
    def __init__(self, root: Path) -> None:
        self.root = root

    def ensure_ready(self) -> None:
        self.root.mkdir(parents=True, exist_ok=True)

    def ping(self) -> None:
        self.ensure_ready()
        if not self.root.is_dir():
            raise StorageError("storage directory is not available")

    def write_bytes(self, key: str, data: bytes) -> None:
        path = self.path_for(key)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def exists(self, key: str) -> bool:
        return self.path_for(key).is_file()

    def size(self, key: str) -> int:
        path = self.path_for(key)
        if not path.is_file():
            raise StorageError("object not found")
        return path.stat().st_size

    def sha256(self, key: str) -> str:
        path = self.path_for(key)
        if not path.is_file():
            raise StorageError("object not found")
        digest = hashlib.sha256()
        with path.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        return digest.hexdigest()

    def presign_put(self, key: str, content_type: str, ttl_seconds: int) -> str:
        raise StorageError("filesystem storage does not sign S3 URLs")

    def path_for(self, key: str) -> Path:
        parts = Path(key).parts
        if not parts or any(part in {"", ".", ".."} for part in parts):
            raise StorageError("invalid storage key")
        if Path(key).is_absolute():
            raise StorageError("invalid storage key")
        root = self.root.resolve()
        path = root.joinpath(*parts).resolve()
        if path != root and root not in path.parents:
            raise StorageError("invalid storage key")
        return path


class S3Storage:
    def __init__(
        self,
        *,
        endpoint: str,
        public_endpoint: str | None,
        bucket: str,
        access_key: str,
        secret_key: str,
        region: str,
    ) -> None:
        self._endpoint = endpoint
        self._public_endpoint = public_endpoint or endpoint
        self._bucket = bucket
        self._access_key = access_key
        self._secret_key = secret_key
        self._region = region

    def ensure_ready(self) -> None:
        client = self._client(self._endpoint)
        from botocore.exceptions import ClientError

        try:
            client.head_bucket(Bucket=self._bucket)
            return
        except ClientError as exc:
            code = _client_error_code(exc)
            if code not in {"404", "NoSuchBucket", "NotFound"}:
                raise
        client.create_bucket(Bucket=self._bucket)

    def ping(self) -> None:
        self._client(self._endpoint).head_bucket(Bucket=self._bucket)

    def write_bytes(self, key: str, data: bytes) -> None:
        self._client(self._endpoint).put_object(Bucket=self._bucket, Key=key, Body=data)

    def exists(self, key: str) -> bool:
        from botocore.exceptions import ClientError

        try:
            self._client(self._endpoint).head_object(Bucket=self._bucket, Key=key)
            return True
        except ClientError as exc:
            if _client_error_code(exc) in {"404", "NoSuchKey", "NotFound"}:
                return False
            raise

    def size(self, key: str) -> int:
        response = self._client(self._endpoint).head_object(Bucket=self._bucket, Key=key)
        length = response.get("ContentLength")
        if not isinstance(length, int):
            raise StorageError("storage did not report an object size")
        return length

    def sha256(self, key: str) -> str:
        raise StorageError(
            "Checksum verification for S3 objects is not implemented yet. "
            "The browser-supplied checksum is stored unverified."
        )

    def presign_put(self, key: str, content_type: str, ttl_seconds: int) -> str:
        url = self._client(self._public_endpoint).generate_presigned_url(
            "put_object",
            Params={"Bucket": self._bucket, "Key": key, "ContentType": content_type},
            ExpiresIn=ttl_seconds,
        )
        if not isinstance(url, str):
            raise StorageError("storage did not return a signed URL")
        return url

    def _client(self, endpoint: str) -> Any:
        import boto3
        from botocore.config import Config

        return boto3.client(
            "s3",
            endpoint_url=endpoint,
            aws_access_key_id=self._access_key,
            aws_secret_access_key=self._secret_key,
            region_name=self._region,
            config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
        )


def _client_error_code(exc: Exception) -> str:
    response = getattr(exc, "response", None)
    if not isinstance(response, dict):
        return ""
    error = response.get("Error")
    if not isinstance(error, dict):
        return ""
    code = error.get("Code")
    if isinstance(code, str):
        return code
    return ""


@lru_cache
def get_storage() -> Storage:
    settings = get_settings()
    if settings.storage_backend == "filesystem":
        storage: Storage = FilesystemStorage(settings.resolved_storage_dir())
        storage.ensure_ready()
        return storage
    return S3Storage(
        endpoint=settings.s3_endpoint,
        public_endpoint=settings.s3_public_endpoint,
        bucket=settings.s3_bucket,
        access_key=settings.s3_access_key,
        secret_key=settings.s3_secret_key,
        region=settings.s3_region,
    )


def reset_storage() -> None:
    get_storage.cache_clear()
