from pathlib import Path

import boto3
from botocore.client import Config

from worker.config import settings


def get_s3_client():
    return boto3.client(
        "s3",
        endpoint_url=settings.s3_endpoint_url,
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
    client = get_s3_client()
    client.upload_file(file_path, settings.s3_bucket, object_key)


def delete_object(object_key: str) -> None:
    client = get_s3_client()
    client.delete_object(Bucket=settings.s3_bucket, Key=object_key)
