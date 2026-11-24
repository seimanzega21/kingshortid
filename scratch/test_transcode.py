import subprocess
import os
import time

os.makedirs('temp_test_ep1', exist_ok=True)
ep1_url = 'https://goodshort.goodbos.online/hls/71165084?bookId=31001881714&q=720p'
local_720 = 'temp_test_ep1/ep001_720p.mp4'
local_540 = 'temp_test_ep1/ep001_540p.mp4'

t0 = time.time()
cmd_720 = [
    'ffmpeg', '-y',
    '-headers', 'Referer: https://vidrama.asia/\r\n',
    '-i', ep1_url,
    '-vf', 'scale=720:-2',
    '-c:v', 'libx264',
    '-crf', '23',
    '-preset', 'fast',
    '-maxrate', '1500k',
    '-bufsize', '3000k',
    '-c:a', 'aac',
    '-b:a', '128k',
    '-movflags', '+faststart',
    '-loglevel', 'warning',
    local_720
]

print("Starting 720p transcode...")
res720 = subprocess.run(cmd_720, capture_output=True, text=True, errors='ignore')
print(f"720p exit: {res720.returncode}, took {time.time()-t0:.1f}s")
if res720.returncode == 0 and os.path.exists(local_720):
    print(f"720p size: {os.path.getsize(local_720)/(1024*1024):.2f} MB")
else:
    print("720p stderr:", res720.stderr)

t1 = time.time()
cmd_540 = [
    'ffmpeg', '-y',
    '-i', local_720,
    '-vf', 'scale=540:-2',
    '-c:v', 'libx264',
    '-crf', '26',
    '-preset', 'fast',
    '-maxrate', '1000k',
    '-bufsize', '2000k',
    '-c:a', 'aac',
    '-b:a', '96k',
    '-movflags', '+faststart',
    '-loglevel', 'warning',
    local_540
]
print("Starting 540p transcode...")
res540 = subprocess.run(cmd_540, capture_output=True, text=True, errors='ignore')
print(f"540p exit: {res540.returncode}, took {time.time()-t1:.1f}s")
if res540.returncode == 0 and os.path.exists(local_540):
    print(f"540p size: {os.path.getsize(local_540)/(1024*1024):.2f} MB")
else:
    print("540p stderr:", res540.stderr)
