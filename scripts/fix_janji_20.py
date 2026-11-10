import requests, subprocess, boto3, shutil
from pathlib import Path

s3 = boto3.client('s3',
    endpoint_url='https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com',
    aws_access_key_id='07c99c897986ea52703c1285308d5e2c',
    aws_secret_access_key='44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44',
    region_name='auto'
)

scratch = Path("D:/temp_scraper/janji_ep20")
scratch.mkdir(parents=True, exist_ok=True)

url = "https://tobrutmelolo.inicdn.net/api/v1/video/stream?id=7704622202641026101&auth_key=1794441600-0-0-83b0fec6e98fdc291cad32d6c6b5ab80"
raw = scratch / "raw_20.mp4"
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, stream=True, timeout=40)
with open(raw, 'wb') as f:
    for chunk in r.iter_content(chunk_size=128*1024):
        if chunk: f.write(chunk)

out_720 = scratch / "ep020_720p.mp4"
out_540 = scratch / "ep020_540p.mp4"

cmd = [
    'ffmpeg', '-y', '-loglevel', 'error',
    '-i', str(raw),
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
subprocess.run(cmd, timeout=300)

prefix = 'dracinema/demi-janji-nikah-ml_7704621191582993413'
k720 = f"{prefix}/ep020.mp4"
k540 = f"{prefix}/ep020_540p.mp4"

s3.upload_file(str(out_720), 'shortlovers', k720, ExtraArgs={'ContentType': 'video/mp4'})
s3.upload_file(str(out_540), 'shortlovers', k540, ExtraArgs={'ContentType': 'video/mp4'})

shutil.rmtree(scratch, ignore_errors=True)

hdr = {'x-admin-key': '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14', 'Content-Type': 'application/json'}
d_id = 'q5a7kir08jk8su7ri5fgadb1'
payload = {
    'episodeNumber': 20,
    'title': 'Episode 20',
    'videoUrl': f'https://stream.shortlovers.id/{k720}',
    'videoUrl540p': f'https://stream.shortlovers.id/{k540}',
    'isActive': True
}
requests.post(f"https://api.shortlovers.id/api/admin/dramas/{d_id}/episodes", headers=hdr, json=payload)
# Now publish drama since 66/66 complete!
requests.patch(f"https://api.shortlovers.id/api/dramas/{d_id}", headers=hdr, json={'isActive': True, 'status': 'completed'})
print("Successfully processed ep 20 and published Demi Janji Nikah (66/66)!")
