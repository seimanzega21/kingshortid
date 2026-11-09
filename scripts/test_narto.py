import requests
import subprocess
from pathlib import Path

m3u8_url = 'https://stream-e1.narto-drama.com/e/m/eyJ2IjoxLCJ0IjoicHJvdiIsInNyYyI6Imh0dHBzOi8vdi1hLmlkcmFtYS52aWRlby82MjViYjgxMjE1ZmUwMzNjZTEzNWM0OWJjMzk3MGNiNy9hYmYyNDY3MTZiZjUzYmRlMzUwYmViMDM0ZTM4OGU2ZC5tM3U4P3RzPTE3OTQyNDY2MzImc2VjcmV0PWY5YThjYWUzNTQyODMwOWNiNDY4NGZmZmE2MTAwY2IxJnVzcj12MDAyNzQzMTY0NCIsInByb3YiOiJpZHJhbWEiLCJleHAiOjE3OTQyODY4MDB9.WtRhJEBGOOB6VBY6ok6IL1D1pKiRSVzeuoNytnKlWpQ?mh=1'
r = requests.get(m3u8_url, headers={'Referer': 'https://www.dracinema.com/'})
full_m3u8 = r.text.replace('URI="/e/s/', 'URI="https://stream-e1.narto-drama.com/e/s/').replace('\n/e/s/', '\nhttps://stream-e1.narto-drama.com/e/s/')

fixed_path = Path('D:/temp_scraper/narto_fixed.m3u8')
fixed_path.write_text(full_m3u8, encoding='utf-8')

cmd = [
    'ffmpeg', '-y',
    '-headers', 'Referer: https://www.dracinema.com/\r\n',
    '-allowed_extensions', 'ALL',
    '-protocol_whitelist', 'file,http,https,tcp,tls,crypto',
    '-i', str(fixed_path),
    '-t', '5',
    '-c', 'copy',
    'D:/temp_scraper/test_narto.mp4'
]
res = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
print('code:', res.returncode)
print('stderr tail:', res.stderr[-300:])
