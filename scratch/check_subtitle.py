import subprocess
import requests
import json
import os

os.makedirs('temp_check', exist_ok=True)

test_url = 'https://goodshort.goodbos.online/hls/71165084?bookId=31001881714&q=720p'

# 1. ffprobe
probe_cmd = ['ffprobe', '-v', 'quiet', '-print_format', 'json', '-show_streams', test_url]
p = subprocess.run(probe_cmd, capture_output=True, text=True, errors='ignore')
print("Streams output:")
try:
    streams = json.loads(p.stdout).get('streams', [])
    print(f"Total streams: {len(streams)}")
    for s in streams:
        print(f" - codec_type: {s.get('codec_type')}, codec_name: {s.get('codec_name')}")
except Exception as e:
    print(f"Probe parse error: {e}, stdout: {p.stdout}")

# 2. Screenshot frame at 15s
frame_path = 'temp_check/check_frame.jpg'
shot_cmd = ['ffmpeg', '-y', '-ss', '15', '-i', test_url, '-frames:v', '1', '-update', '1', frame_path]
res = subprocess.run(shot_cmd, capture_output=True, text=True, errors='ignore')
print("Screenshot returncode:", res.returncode)
if os.path.exists(frame_path):
    print(f"Frame extracted! Size: {os.path.getsize(frame_path)} bytes")
