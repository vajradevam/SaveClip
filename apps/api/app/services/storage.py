from pathlib import Path

import boto3
from botocore.client import Config

from app.core.config import settings


def get_s3_client(*, public: bool = False):
    endpoint = settings.s3_public_endpoint_url if public and settings.s3_public_endpoint_url else settings.s3_endpoint_url
    return boto3.client(
        "s3",
        endpoint_url=endpoint,
        aws_access_key_id=settings.s3_access_key,
        aws_secret_access_key=settings.s3_secret_key,
        region_name=settings.s3_region,
        use_ssl=settings.s3_use_ssl,
        config=Config(signature_version="s3v4"),
    )


def build_object_key(job_id: str, filename: str) -> str:
    safe_name = Path(filename).name
    return f"jobs/{job_id}/{safe_name}"


def upload_file(file_path: str, object_key: str) -> None:
    client = get_s3_client(public=False)
    client.upload_file(file_path, settings.s3_bucket, object_key)


def create_download_url(object_key: str, *, expires_in: int | None = None) -> str:
    client = get_s3_client(public=True)
    return client.generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.s3_bucket, "Key": object_key},
        ExpiresIn=expires_in or settings.signed_url_ttl_seconds,
    )


def delete_object(object_key: str) -> None:
    client = get_s3_client(public=False)
    client.delete_object(Bucket=settings.s3_bucket, Key=object_key)
