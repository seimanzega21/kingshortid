import http.server
import json
import os
import re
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

def clean_vtt(text):
    text = text.replace('\r\n', '\n').replace('\r', '\n').strip()
    if not text.startswith('WEBVTT'):
        text = 'WEBVTT\n\n' + text
    return text + '\n'

class SubtitleHandler(http.server.BaseHTTPRequestHandler):
    def do_OPTIONS(self):
        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.end_headers()

    def do_POST(self):
        content_len = int(self.headers.get('Content-Length', 0))
        post_body = self.rfile.read(content_len)
        data = json.loads(post_body.decode('utf-8'))

        drama_id = data.get('drama_id')
        slug = data.get('slug')
        title = data.get('title')
        subs_list = data.get('subtitles', [])

        print(f"\n[RECEIVED] {title} ({slug}): {len(subs_list)} subtitle files")

        # 1. Get episode mapping from DB
        r = requests.get(f"{API_BASE}/dramas/{drama_id}/episodes", headers=ADMIN_HDR, timeout=15)
        if not r.ok:
            print(f"[ERROR] Failed to fetch episodes for {drama_id}: {r.status_code}")
            self.send_error(500, "DB error")
            return

        episodes_map = {e['episodeNumber']: e['id'] for e in r.json()}

        success_count = 0
        for item in subs_list:
            ep_num = item['ep']
            raw_vtt = item.get('vtt', '')
            if not raw_vtt or len(raw_vtt) < 15:
                print(f"  -> Ep {ep_num:03d}: [WARN] Empty VTT content")
                continue

            clean_content = clean_vtt(raw_vtt)

            # 2. Upload to Cloudflare R2
            r2_key = f"dracinema/{slug}/subtitles/ep{ep_num:03d}.vtt"
            try:
                s3.put_object(
                    Bucket=R2_BUCKET,
                    Key=r2_key,
                    Body=clean_content.encode('utf-8'),
                    ContentType='text/vtt'
                )
                r2_url = f"{R2_PUBLIC}/{r2_key}"
            except Exception as e:
                print(f"  -> Ep {ep_num:03d}: [R2 ERROR] {e}")
                continue

            # 3. Register to KingShort DB
            ep_id = episodes_map.get(ep_num)
            if not ep_id:
                print(f"  -> Ep {ep_num:03d}: [WARN] Episode ID not found in DB")
                continue

            sub_payload = {
                'language': 'indonesia',
                'label': 'Indonesia',
                'url': r2_url,
                'isDefault': True
            }
            try:
                r_sub = requests.post(f"{API_BASE}/episodes/{ep_id}/subtitles", headers=ADMIN_HDR, json=sub_payload, timeout=10)
                if r_sub.status_code in [200, 201]:
                    success_count += 1
                else:
                    print(f"  -> Ep {ep_num:03d}: [DB ERROR] {r_sub.status_code} {r_sub.text}")
            except Exception as e:
                print(f"  -> Ep {ep_num:03d}: [DB EXCEPTION] {e}")

        print(f"[SUCCESS] {title}: {success_count}/{len(subs_list)} Subtitles linked to R2 & DB!")

        self.send_response(200)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Content-Type', 'application/json')
        self.end_headers()
        self.wfile.write(json.dumps({'status': 'ok', 'success_count': success_count}).encode('utf-8'))

    def log_message(self, format, *args):
        pass

if __name__ == '__main__':
    server = http.server.HTTPServer(('127.0.0.1', 28889), SubtitleHandler)
    print("Subtitle Receiver running on http://127.0.0.1:28889/save_subtitles")
    server.serve_forever()
