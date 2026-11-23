import requests, subprocess, boto3
from PIL import Image
from botocore.config import Config

R2_ENDPOINT  = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID    = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET    = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET    = 'shortlovers'
R2_PUBLIC    = 'https://stream.shortlovers.id'

API_BASE     = 'https://api.shortlovers.id/api'
ADMIN_KEY    = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR    = {'X-Admin-Key': ADMIN_KEY, 'Content-Type': 'application/json'}

drama_id = 'phyl7440ivvmdwnwixj8spkm'
cover_url = 'https://zshipubcf.farsunpteltd.com/playlet/1793701648_zDai7WCWCt.jpg'
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

r = requests.get(cover_url, headers=headers, timeout=15)
print('Cover status:', r.status_code, 'bytes:', len(r.content))

with open('scratch/raw_cover.jpg', 'wb') as f:
    f.write(r.content)

img = Image.open('scratch/raw_cover.jpg')
print('Image format:', img.format, 'size:', img.size)
img.convert('RGB').save('scratch/cover_hq.jpg', 'JPEG', quality=95, progressive=True)
print('Converted to progressive JPEG!')

r2 = boto3.client(
    's3', endpoint_url=R2_ENDPOINT,
    aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
    config=Config(signature_version='s3v4'), region_name='auto'
)

r2_key = 'dramas/covers/pengantin-pengganti-taklukkan-bos-mafia_cover_hq.jpg'
with open('scratch/cover_hq.jpg', 'rb') as f:
    r2.upload_fileobj(
        f, R2_BUCKET, r2_key,
        ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'}
    )
new_cover_url = f'{R2_PUBLIC}/{r2_key}'
print("Uploaded to R2:", new_cover_url)

r_patch = requests.patch(f'{API_BASE}/admin/dramas/{drama_id}', headers=ADMIN_HDR, json={'cover': new_cover_url})
print("Patch DB status:", r_patch.status_code, r_patch.text)
