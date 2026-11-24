import re
import json

with open('debug_watch_goodshort.html', 'r', encoding='utf-8') as f:
    html = f.read()

m3u8s = re.findall(r'https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*', html)
print('M3U8 found in HTML:', m3u8s)

mp4s = re.findall(r'https?://[^\s"\'<>]+\.mp4[^\s"\'<>]*', html)
print('MP4 found in HTML:', mp4s)

actions = re.findall(r'"([a-f0-9]{40,})"', html)
print(f'Possible action hashes in HTML: {len(actions)}')
if actions:
    print(actions[:10])

chunks = re.findall(r'/_next/static/chunks/[^\s"\'<>]+\.js', html)
print(f'Chunks count: {len(chunks)}')
print('Some chunks:', chunks[:5])
