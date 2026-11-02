import requests
import json
import base64
import subprocess

def parse_jwt(token):
    s = token.split('.')[1]
    s += '=' * ((4 - len(s) % 4) % 4)
    return json.loads(base64.b64decode(s.replace('-', '+').replace('_', '/')).decode('utf-8'))

headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==',
    'User-Agent': 'Mozilla/5.0'
}

keys = [
    ('ratu', 'ratu-es-turun-timbangan-ns_2109185327282671617'),
    ('manusia', 'manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara-dw_fhU2HzaYUX'),
    ('suami_jenius', 'suami-jenius-tahun-1995-ns_2111270990117056513')
]

for tag, k in keys:
    r = requests.post('https://www.dracinema.com/api/playback', headers=headers, json={'movieKey': k, 'episode': 1})
    d = parse_jwt(r.json()['token'])
    v_urls = d['data']['detail']['videoUrls']
    u = v_urls[0]['url']
    cmd = ['ffmpeg', '-y']
    if 'dw_' in k:
        cmd.extend(['-headers', 'Referer: https://mydramawave.com/\r\n'])
    cmd.extend(['-i', u, '-ss', '25', '-vframes', '1', f'D:/temp_scraper/test_{tag}_f.jpg'])
    subprocess.run(cmd, capture_output=True)
    print(f'Done frame for {tag}')
