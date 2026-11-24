import subprocess
import os

test_url = 'https://goodshort.goodbos.online/hls/71165084?bookId=31001881714&q=720p'

for sec in [10, 20, 30]:
    frame_path = f'temp_check/frame_{sec}s.jpg'
    cmd = ['ffmpeg', '-y', '-ss', str(sec), '-i', test_url, '-frames:v', '1', '-update', '1', frame_path]
    subprocess.run(cmd, capture_output=True)
    if os.path.exists(frame_path):
        print(f"Extracted {frame_path}: {os.path.getsize(frame_path)} bytes")
