import os
import shutil
import subprocess
import requests
import boto3
from pathlib import Path
from botocore.config import Config

API_BASE    = 'https://api.shortlovers.id/api'
ADMIN_KEY   = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR   = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

s3 = boto3.client('s3', endpoint_url=R2_ENDPOINT,
                  aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
                  config=Config(signature_version='s3v4', retries={'max_attempts': 3}),
                  region_name='auto')

def r2_upload(local_path, key, content_type='video/mp4'):
    s3.upload_file(str(local_path), R2_BUCKET, key, ExtraArgs={'ContentType': content_type})
    return f"{R2_PUBLIC}/{key}"

def transcode_dual(input_path, out_720, out_540):
    cmd = [
        'ffmpeg', '-y', '-loglevel', 'error',
        '-i', str(input_path),
        '-c:v', 'libx264', '-crf', '24', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '128k',
        '-movflags', '+faststart',
        str(out_720),
        '-vf', 'scale=-2:540',
        '-c:v', 'libx264', '-crf', '28', '-preset', 'veryfast',
        '-c:a', 'aac', '-b:a', '96k',
        '-movflags', '+faststart',
        str(out_540)
    ]
    res = subprocess.run(cmd, timeout=300)
    return res.returncode == 0 and out_720.exists() and out_540.exists()

def upsert_ep(d_id, ep, u720, u540):
    payload = {
        'episodeNumber': ep,
        'title': f'Episode {ep}',
        'videoUrl': u720,
        'videoUrl540p': u540,
        'isActive': True
    }
    r = requests.post(f"{API_BASE}/admin/dramas/{d_id}/episodes", headers=ADMIN_HDR, json=payload, timeout=20)
    print(f"DB upsert ep {ep}: status={r.status_code}")

scratch = Path("D:/temp_scraper/heal_scratch")
scratch.mkdir(parents=True, exist_ok=True)

# 1. Kecanduan Malam Ep 70
print("--- Processing Kecanduan Malam Ep 70 ---")
url_70 = "https://tobrutmelolo.inicdn.net/api/v1/video/stream?id=7704986295587572789&auth_key=1794441600-0-0-01dda58eaa111deca7f3f059c0a0bb54"
raw_70 = scratch / "raw_70.mp4"
r = requests.get(url_70, headers={'User-Agent': 'Mozilla/5.0'}, stream=True, timeout=40)
with open(raw_70, 'wb') as f:
    for chunk in r.iter_content(chunk_size=128*1024):
        if chunk: f.write(chunk)

out_720_70 = scratch / "ep070_720p.mp4"
out_540_70 = scratch / "ep070_540p.mp4"
if transcode_dual(raw_70, out_720_70, out_540_70):
    u720 = r2_upload(out_720_70, "dracinema/dub-kecanduan-malam-1-ml_7704874780473707525/ep070.mp4")
    u540 = r2_upload(out_540_70, "dracinema/dub-kecanduan-malam-1-ml_7704874780473707525/ep070_540p.mp4")
    out_720_70.unlink(missing_ok=True)
    out_540_70.unlink(missing_ok=True)
    raw_70.unlink(missing_ok=True)
    upsert_ep("uvdqg2tmff340yyxdjtrepcs", 70, u720, u540)
    print("Ep 70 Kecanduan Malam Done!")

# 2. Jodohkan Ayah Ep 38
print("--- Processing Jodohkan Ayah Ep 38 ---")
url_38 = "https://tobrutmelolo.inicdn.net/api/v1/video/stream?id=7704960355507637253&auth_key=1794441600-0-0-e5f7f4bb79e1db96894b3e197bb1adfd"
raw_38 = scratch / "raw_38.mp4"
r = requests.get(url_38, headers={'User-Agent': 'Mozilla/5.0'}, stream=True, timeout=40)
with open(raw_38, 'wb') as f:
    for chunk in r.iter_content(chunk_size=128*1024):
        if chunk: f.write(chunk)

out_720_38 = scratch / "ep038_720p.mp4"
out_540_38 = scratch / "ep038_540p.mp4"
if transcode_dual(raw_38, out_720_38, out_540_38):
    u720 = r2_upload(out_720_38, "dracinema/jodohkan-ayah-dan-ibu-ml_7704959162450447413/ep038.mp4")
    u540 = r2_upload(out_540_38, "dracinema/jodohkan-ayah-dan-ibu-ml_7704959162450447413/ep038_540p.mp4")
    out_720_38.unlink(missing_ok=True)
    out_540_38.unlink(missing_ok=True)
    raw_38.unlink(missing_ok=True)
    upsert_ep("sz3wrrdbif1q0ky7y22dsrwe", 38, u720, u540)
    print("Ep 38 Jodohkan Ayah Done!")

shutil.rmtree(scratch, ignore_errors=True)
print("Finished healing missing episodes 70 & 38!")
