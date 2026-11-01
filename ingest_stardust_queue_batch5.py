# -*- coding: utf-8 -*-
"""
BATCH QUEUE #5:
1. Kakakku Bos Mafia (ID: 21435)
2. Narapidana Hukuman Mati Itu Ternyata Agen Terhebat (ID: 24426)
3. Yang Kau Rebut Akan Kurebut Kembali (ID: 22483)
4. Sang Naga Tak Terkalahkan (ID: 22944)
5. Pengantin Takdir Sang Naga (ID: 19138)
6. Suami Bodoh Ternyata Arkamagus Terkuat (ID: 24423)
7. Suamiku Pengemis Ternyata Superstar (ID: 20715)
8. Kaburnya Pengantin Hamil Godfather Barat (ID: 24055)
9. Terlahir Kembali Demi Menikahi Pangeran Elf (ID: 24527)
"""
import requests
import boto3
import time
import os
import subprocess
import urllib3
import tempfile
from botocore.config import Config

urllib3.disable_warnings()

API_BASE  = 'https://api.shortlovers.id'
ADMIN_KEY = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

R2_ENDPOINT = 'https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com'
R2_KEY_ID   = '07c99c897986ea52703c1285308d5e2c'
R2_SECRET   = '44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44'
R2_BUCKET   = 'shortlovers'
R2_PUBLIC   = 'https://stream.shortlovers.id'

TEMP_DIR = tempfile.mkdtemp(prefix='stardust_batch5_')

FFMPEG_HEADERS = (
    "User-Agent: Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36\r\n"
    "Referer: https://vidrama.asia/\r\n"
)

QUEUE = [
    {'id': '21435', 'slug': 'kakakku-bos-mafia', 'genres': ['Action', 'Drama', 'Thriller']},
    {'id': '24426', 'slug': 'narapidana-hukuman-mati-itu-ternyata-agen-terhebat', 'genres': ['Action', 'Drama']},
    {'id': '22483', 'slug': 'yang-kau-rebut-akan-kurebut-kembali', 'genres': ['Romance', 'Drama', 'Revenge']},
    {'id': '22944', 'slug': 'sang-naga-tak-terkalahkan', 'genres': ['Action', 'Fantasy']},
    {'id': '19138', 'slug': 'pengantin-takdir-sang-naga', 'genres': ['Romance', 'Fantasy']},
    {'id': '24423', 'slug': 'suami-bodoh-ternyata-arkamagus-terkuat', 'genres': ['Action', 'Fantasy', 'Comedy']},
    {'id': '20715', 'slug': 'suamiku-pengemis-ternyata-superstar', 'genres': ['Romance', 'Drama']},
    {'id': '24055', 'slug': 'kaburnya-pengantin-hamil-godfather-barat', 'genres': ['Romance', 'Drama', 'Mafia']},
    {'id': '24527', 'slug': 'terlahir-kembali-demi-menikahi-pangeran-elf', 'genres': ['Romance', 'Fantasy', 'Reborn']},
]

def get_r2():
    return boto3.client(
        's3', endpoint_url=R2_ENDPOINT,
        aws_access_key_id=R2_KEY_ID, aws_secret_access_key=R2_SECRET,
        config=Config(signature_version='s3v4'), region_name='auto'
    )

def fetch_drama_details(drama_id):
    url = f'https://vidrama.asia/api/stardusttv?action=detail&id={drama_id}&lang=id'
    hdrs = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}
    for attempt in range(1, 4):
        try:
            r = requests.get(url, headers=hdrs, timeout=25)
            if r.ok:
                data = r.json()
                if data.get('success') and data.get('data'):
                    return data['data']
            print(f'  ! HTTP {r.status_code} (attempt {attempt}/3)')
        except Exception as e:
            print(f'  ! Error: {e}')
        time.sleep(3)
    return None

def upload_cover(r2, slug, cover_url):
    r2_key = f'dramas/{slug}/cover_hq.jpg'
    try:
        r2.head_object(Bucket=R2_BUCKET, Key=r2_key)
        print('  [cover] Already in R2')
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception:
        pass
    raw_path   = os.path.join(TEMP_DIR, f'{slug}_cover_raw')
    clean_path = os.path.join(TEMP_DIR, f'{slug}_cover.jpg')
    try:
        r = requests.get(cover_url, timeout=30, verify=False)
        r.raise_for_status()
        with open(raw_path, 'wb') as f:
            f.write(r.content)
        result = subprocess.run(
            ['ffmpeg', '-y', '-i', raw_path, '-update', '1', '-q:v', '2', clean_path],
            capture_output=True, timeout=60
        )
        up_path = clean_path if (result.returncode == 0 and os.path.exists(clean_path)) else raw_path
        with open(up_path, 'rb') as f:
            r2.upload_fileobj(f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': 'image/jpeg', 'CacheControl': 'public, max-age=31536000'})
        print(f'  [cover] Uploaded: {R2_PUBLIC}/{r2_key}')
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception as e:
        print(f'  [cover] Failed: {e}')
        return cover_url

def register_drama(metadata, slug, genres, cover_r2_url):
    title = metadata.get('title', '').strip()
    r = requests.get(f'{API_BASE}/api/dramas', params={'search': title}, timeout=15)
    if r.ok:
        for d in r.json().get('dramas', []):
            if title.lower() in d.get('title', '').lower():
                print(f'  [drama] Already in DB: {d["id"]}')
                return d['id']
    payload = {
        'title': title,
        'description': metadata.get('description') or metadata.get('introduction') or '',
        'cover': cover_r2_url,
        'genres': genres,
        'totalEpisodes': len(metadata.get('list', [])),
        'status': 'completed',
        'country': 'China',
        'language': 'Indonesia',
        'isActive': False,
        'isVip': False,
    }
    r = requests.post(f'{API_BASE}/api/admin/dramas', headers=ADMIN_HDR, json=payload, timeout=30)
    if r.ok:
        resp = r.json()
        drama_id = resp.get('id') or resp.get('drama', {}).get('id')
        print(f'  [drama] Registered! ID: {drama_id}')
        return drama_id
    print(f'  [drama] FAIL: {r.status_code} {r.text[:200]}')
    return None

def download_and_transcode(m3u8_url, slug, ep_no):
    local_720 = os.path.join(TEMP_DIR, f'{slug}_ep{str(ep_no).zfill(3)}_720p.mp4')
    local_540 = os.path.join(TEMP_DIR, f'{slug}_ep{str(ep_no).zfill(3)}_540p.mp4')
    for f in [local_720, local_540]:
        if os.path.exists(f): os.remove(f)

    success_720 = False
    for attempt in range(1, 4):
        cmd = ['ffmpeg', '-y', '-headers', FFMPEG_HEADERS, '-i', m3u8_url,
               '-c', 'copy', '-movflags', '+faststart', '-loglevel', 'warning', local_720]
        res = subprocess.run(cmd, capture_output=True, text=True, errors='ignore', timeout=600)
        if res.returncode == 0 and os.path.exists(local_720) and os.path.getsize(local_720) > 50000:
            print(f'    [720p] OK ({round(os.path.getsize(local_720)/(1024*1024), 1)} MB)')
            success_720 = True
            break
        print(f'    [720p] Attempt {attempt}/3 failed')
        time.sleep(5)
    if not success_720:
        return None, None

    success_540 = False
    for attempt in range(1, 4):
        cmd = ['ffmpeg', '-y', '-i', local_720, '-vf', 'scale=-2:540',
               '-c:v', 'libx264', '-crf', '26', '-preset', 'fast',
               '-maxrate', '1000k', '-bufsize', '2000k',
               '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart',
               '-loglevel', 'warning', local_540]
        res = subprocess.run(cmd, capture_output=True, text=True, errors='ignore', timeout=300)
        if res.returncode == 0 and os.path.exists(local_540) and os.path.getsize(local_540) > 50000:
            print(f'    [540p] OK ({round(os.path.getsize(local_540)/(1024*1024), 1)} MB)')
            success_540 = True
            break
        print(f'    [540p] Attempt {attempt}/3 failed')
        time.sleep(5)
    return local_720, (local_540 if success_540 else None)

def upload_to_r2(r2, local_path, r2_key):
    try:
        size_mb = os.path.getsize(local_path) / (1024 * 1024)
        with open(local_path, 'rb') as f:
            r2.upload_fileobj(f, R2_BUCKET, r2_key,
                ExtraArgs={'ContentType': 'video/mp4', 'CacheControl': 'public, max-age=31536000'})
        print(f'    [r2] {os.path.basename(r2_key)} ({round(size_mb, 1)} MB)')
        return f'{R2_PUBLIC}/{r2_key}'
    except Exception as e:
        print(f'    [r2] FAIL: {e}')
        return None

def register_episode(drama_id, ep_no, url_720, url_540):
    payload = {
        'episodeNumber': ep_no,
        'title': f'Episode {ep_no}',
        'videoUrl': url_720 or url_540 or '',
        'videoUrl540p': url_540 or '',
        'isVip': False, 'coinPrice': 0, 'isActive': True,
    }
    r = requests.post(f'{API_BASE}/api/admin/dramas/{drama_id}/episodes',
                      headers=ADMIN_HDR, json=payload, timeout=20)
    if r.ok:
        return r.json().get('id')
    r2 = requests.patch(f'{API_BASE}/api/admin/dramas/{drama_id}/episodes/{ep_no}',
                        headers=ADMIN_HDR, json=payload, timeout=20)
    if r2.ok:
        return r2.json().get('id') or 'updated'
    return None

def process_drama(item, r2, idx, total):
    slug   = item['slug']
    genres = item['genres']

    print('')
    print('=' * 65)
    print(f'[{idx}/{total}] {slug} (ID: {item["id"]})')
    print('=' * 65)

    metadata = fetch_drama_details(item['id'])
    if not metadata:
        print('FAIL: metadata. Skipping.')
        return False

    episodes = metadata.get('list', [])
    print(f'  Title   : {metadata.get("title", "")}')
    print(f'  Episodes: {len(episodes)}')

    cover_url    = metadata.get('cover') or metadata.get('image', '')
    cover_r2_url = upload_cover(r2, slug, cover_url)
    db_drama_id  = register_drama(metadata, slug, genres, cover_r2_url)
    if not db_drama_id:
        print('FAIL: drama registration.')
        return False

    done_eps = set()
    er = requests.get(f'{API_BASE}/api/dramas/{db_drama_id}/episodes', timeout=15)
    if er.ok:
        ep_data = er.json()
        for ep in (ep_data if isinstance(ep_data, list) else ep_data.get('episodes', [])):
            done_eps.add(int(ep.get('episodeNumber', 0)))
    print(f'  Already in DB: {len(done_eps)} eps')

    success_count = fail_count = 0
    ep_start = time.time()

    for ep in episodes:
        ep_no    = int(ep.get('episodeNumber') or ep.get('episodeNo', 0))
        m3u8_url = ep.get('h264') or ep.get('videoUrl') or ep.get('videoPath', '')
        if not ep_no or not m3u8_url:
            continue

        print(f'  EP {ep_no}/{len(episodes)}')

        if ep_no in done_eps:
            print('    [skip] Already registered in DB')
            success_count += 1
            continue

        r2_key_720 = f'dramas/{slug}/ep{str(ep_no).zfill(3)}_720p.mp4'
        r2_key_540 = f'dramas/{slug}/ep{str(ep_no).zfill(3)}_540p.mp4'
        url_720 = url_540 = None

        try:
            r2.head_object(Bucket=R2_BUCKET, Key=r2_key_720)
            url_720 = f'{R2_PUBLIC}/{r2_key_720}'
            print('    [r2] 720p exists in R2')
        except Exception:
            pass

        try:
            r2.head_object(Bucket=R2_BUCKET, Key=r2_key_540)
            url_540 = f'{R2_PUBLIC}/{r2_key_540}'
            print('    [r2] 540p exists in R2')
        except Exception:
            pass

        if not url_720:
            local_720, local_540 = download_and_transcode(m3u8_url, slug, ep_no)
            if not local_720:
                fail_count += 1
                continue
            url_720 = upload_to_r2(r2, local_720, r2_key_720)
            if local_540:
                url_540 = upload_to_r2(r2, local_540, r2_key_540)
            for f in [local_720, local_540]:
                if f and os.path.exists(f):
                    try: os.remove(f)
                    except: pass
            if not url_720:
                fail_count += 1
                continue

        ep_id = register_episode(db_drama_id, ep_no, url_720, url_540)
        if ep_id:
            done_so_far = success_count + 1
            eta = ((time.time() - ep_start) / done_so_far) * (len(episodes) - done_so_far)
            print(f'    [db] OK | ETA: {round(eta / 60, 1)} min')
            success_count += 1
            done_eps.add(ep_no)
        else:
            print(f'    FAIL: DB register EP {ep_no}')
            fail_count += 1
        time.sleep(0.2)

    r = requests.patch(f'{API_BASE}/api/admin/dramas/{db_drama_id}',
                       headers=ADMIN_HDR, json={'isActive': True}, timeout=20)
    print('')
    print(f'Activated: {"OK" if r.ok else "WARN " + str(r.status_code)}')
    print(f'Result: {success_count}/{len(episodes)} | failed: {fail_count}')
    return True

def main():
    print('=' * 65)
    print(f'STARDUSTTV BATCH QUEUE #5 -- {len(QUEUE)} dramas')
    print('Temp: ' + TEMP_DIR)
    print('=' * 65)
    r2 = get_r2()
    t0 = time.time()
    for idx, item in enumerate(QUEUE, 1):
        try:
            process_drama(item, r2, idx, len(QUEUE))
        except Exception as e:
            print(f'UNCAUGHT ERROR: {e}')
            import traceback; traceback.print_exc()
    print('')
    print('=' * 65)
    print(f'ALL DONE! Total: {round((time.time()-t0)/60, 1)} min')
    print('=' * 65)

if __name__ == '__main__':
    main()
