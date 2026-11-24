import boto3
from botocore.config import Config

R2_ENDPOINT  = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID    = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET    = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET    = 'shortlovers'

r2 = boto3.client(
    's3', endpoint_url=R2_ENDPOINT,
    aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
    config=Config(signature_version='s3v4'), region_name='auto'
)

slug = 'salah-buang-anak-dewa-laut'
res = r2.list_objects_v2(Bucket=R2_BUCKET, Prefix=f'dramas/{slug}')
print('R2 objects found for slug:', res.get('KeyCount', 0))
if res.get('Contents'):
    for obj in res['Contents'][:5]:
        print(' -', obj['Key'], obj['Size'])
