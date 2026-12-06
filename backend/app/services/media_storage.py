"""Bounded S3 operations. Bucket must remain private; API serves sanitized images."""
import boto3
from botocore.config import Config
from app.core.config import get_settings
from app.core.errors import ApiError

def client():
    s=get_settings()
    if s.storage_backend!='s3' or not s.storage_bucket:
        raise ApiError(503,'storage_unavailable','Image storage is not configured.')
    if s.storage_endpoint_url and not s.storage_endpoint_url.startswith('https://') and s.environment=='production':
        raise ApiError(503,'storage_unavailable','Production storage must use HTTPS.')
    return boto3.client('s3',endpoint_url=s.storage_endpoint_url or None,aws_access_key_id=s.storage_access_key or None,aws_secret_access_key=s.storage_secret_key or None,region_name=s.storage_region or None,config=Config(connect_timeout=4,read_timeout=10,retries={'max_attempts':2}))

def put(key,data,content_type):
    c=client();c.put_object(Bucket=get_settings().storage_bucket,Key=key,Body=data,ContentType=content_type)
def get(key):
    c=client();body=c.get_object(Bucket=get_settings().storage_bucket,Key=key)['Body']
    try:return body.read(6*1024*1024+1)
    finally:body.close()
def remove(key):
    c=client();c.delete_object(Bucket=get_settings().storage_bucket,Key=key)
