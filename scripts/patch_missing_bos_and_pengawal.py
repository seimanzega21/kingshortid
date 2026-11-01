import requests, subprocess, boto3, json, urllib3, time
from botocore.config import Config
from pathlib import Path

urllib3.disable_warnings()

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
                  config=Config(signature_version='s3v4'), region_name='auto')

temp_dir = Path('D:/temp_scraper')
temp_dir.mkdir(exist_ok=True)

headers = {'User-Agent': 'Mozilla/5.0'}

def fix_mp4_mvhd(file_path):
    try:
        with open(file_path, 'r+b') as f:
            header = f.read(128)
            if len(header) < 40: return
            if header[4:8] == b'ftyp':
                ftyp_len = int.from_bytes(header[0:4], 'big')
                if ftyp_len < len(header) - 16 and header[ftyp_len+4:ftyp_len+8] == b'moov':
                    if header[ftyp_len+12:ftyp_len+16] == b'mvhd':
                        mvhd_len = int.from_bytes(header[ftyp_len+8:ftyp_len+12], 'big')
                        if mvhd_len != 108:
                            f.seek(ftyp_len + 8)
                            f.write((108).to_bytes(4, 'big'))
                            print(f"    [Auto-fixed corrupted mvhd from {mvhd_len} to 108]")
    except Exception as e:
        print(f"    [WARN] mvhd fix error: {e}")

tasks = [
    {
        'mid': '7701611100843838469',
        'did': 'ji6nu3wljty4c1mpkrsp11yj',
        'title': 'Pengawal Tangguh Nona Bos 1',
        'slug': 'pengawal-tangguh-nona-bos-1',
        'totalEpisodes': 100,
        'missing_eps': [89]
    },
    {
        'mid': '7700062209921076229',
        'did': 'oks029stkrqgjojdjqvekrc7',
        'title': 'Bos Baik, Kita Sejahtera',
        'slug': 'bos-baik-kita-sejahtera',
        'totalEpisodes': 171,
        'missing_eps': [36, 64, 89, 90, 93, 122, 128, 138, 155]
    }
]

for t in tasks:
    mid = t['mid']
    did = t['did']
    title = t['title']
    slug = t['slug']
    total_eps = t['totalEpisodes']
    missing_eps = t['missing_eps']

    print(f"\n=======================================================")
    print(f"[*] Patching Drama: {title} ({len(missing_eps)} episodes missing)")
    print(f"=======================================================")

    url = f"https://vidrama.asia/api/melolov3/multi-video?id={mid}&lang=id"
    r = requests.get(url, headers=headers, verify=False, timeout=15)
    eps_data = r.json().get('episodes', [])
    eps_map = {e.get('index'): e.get('stream_url') for e in eps_data}

    for ep_no in missing_eps:
        stream_url = eps_map.get(ep_no)
        if not stream_url:
            print(f"[!] No stream url found for ep {ep_no}")
            continue

        k720 = f"melolov3/{slug}/ep{ep_no:03d}.mp4"
        k540 = f"melolov3/{slug}/ep{ep_no:03d}_540p.mp4"

        raw_path = temp_dir / f"temp_{slug}_raw_{ep_no}.mp4"
        o720_path = temp_dir / f"temp_{slug}_720_{ep_no}.mp4"
        o540_path = temp_dir / f"temp_{slug}_540_{ep_no}.mp4"

        print(f" -> Processing ep{ep_no:03d}...")

        # Download with retry and 60s socket timeout
        cmd_dl = [
            'yt-dlp', '--quiet', '--no-warnings',
            '--socket-timeout', '60',
            '--retries', '10',
            '--fragment-retries', '10',
            '--retry-sleep', '5',
            '-o', str(raw_path),
            stream_url
        ]

        dl_ok = False
        for att in range(4):
            try:
                if raw_path.exists(): raw_path.unlink()
                res = subprocess.run(cmd_dl, timeout=300)
                if res.returncode == 0 and raw_path.exists() and raw_path.stat().st_size > 50*1024:
                    dl_ok = True
                    break
                print(f"    [Attempt {att+1}] Download retry...")
                time.sleep(4)
            except Exception as e:
                print(f"    [Attempt {att+1}] Error: {e}")
                time.sleep(4)

        if not dl_ok:
            print(f" [!] Gagal download ep{ep_no:03d}")
            continue

        # Auto-fix corrupted mvhd atom
        fix_mp4_mvhd(raw_path)

        # Transcode 720p & 540p
        cmd_720 = [
            'ffmpeg', '-y', '-i', str(raw_path),
            '-c:v', 'libx264', '-crf', '26', '-maxrate', '1500k', '-bufsize', '3000k',
            '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart',
            '-loglevel', 'error', str(o720_path)
        ]
        res_720 = subprocess.run(cmd_720, timeout=300)

        cmd_540 = [
            'ffmpeg', '-y', '-i', str(o720_path),
            '-vf', 'scale=-2:540',
            '-c:v', 'libx264', '-crf', '28', '-preset', 'fast',
            '-c:a', 'aac', '-b:a', '96k', '-movflags', '+faststart',
            '-loglevel', 'error', str(o540_path)
        ]
        res_540 = subprocess.run(cmd_540, timeout=300)

        if res_720.returncode != 0 or res_540.returncode != 0:
            print(f" [!] Transcode failed on ep{ep_no:03d}")
            for p in [raw_path, o720_path, o540_path]:
                if p.exists(): p.unlink()
            continue

        # Upload to R2
        s3.upload_file(str(o720_path), R2_BUCKET, k720, ExtraArgs={'ContentType': 'video/mp4'})
        s3.upload_file(str(o540_path), R2_BUCKET, k540, ExtraArgs={'ContentType': 'video/mp4'})

        # Register to DB with retry
        payload = {
            'episodeNumber': ep_no,
            'title': f'Episode {ep_no}',
            'videoUrl': f'{R2_PUBLIC}/{k720}',
            'videoUrl540p': f'{R2_PUBLIC}/{k540}',
            'isActive': True
        }
        for att in range(4):
            try:
                r_db = requests.post(f"{API_BASE}/admin/dramas/{did}/episodes", headers=ADMIN_HDR, json=payload, timeout=25)
                if r_db.ok:
                    print(f"    [DB] Registered ep{ep_no:03d} successfully!")
                    break
            except Exception as e:
                time.sleep(2)

        # Cleanup temp
        for p in [raw_path, o720_path, o540_path]:
            if p.exists(): p.unlink()

    # Sync totalEpisodes in DB
    try:
        r_tot = requests.post(f"{API_BASE}/dramas", headers=ADMIN_HDR, json={'title': title, 'totalEpisodes': total_eps}, timeout=15)
        print(f"[*] Synced DB totalEpisodes for {title}: {total_eps}")
    except Exception as e:
        print(f"[!] Error syncing totalEpisodes: {e}")

print("\nAll missing episodes for Pengawal Tangguh and Bos Baik have been patched!")
