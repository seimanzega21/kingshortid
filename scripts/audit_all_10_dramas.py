import json
import requests
import boto3

with open('D:/temp_scraper/batch_metadata_10.json', 'r', encoding='utf-8') as f:
    dramas = json.load(f)

s3 = boto3.client('s3',
    endpoint_url='https://a142d3b29a5d64943cb251157e25eaf3.r2.cloudflarestorage.com',
    aws_access_key_id='07c99c897986ea52703c1285308d5e2c',
    aws_secret_access_key='44788d376ffb216e1e73784b6fe1ff1423607928898a87c50819b52cdfc12e44',
    region_name='auto'
)

hdr = {'x-admin-key': '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'}

# Fetch all dramas from DB
r = requests.get('https://api.shortlovers.id/api/dramas?limit=1000&includeInactive=true', headers=hdr)
db_all = {d.get('title', '').strip().lower(): d for d in r.json().get('dramas', [])}

report = []
for idx, d in enumerate(dramas, 1):
    title = d['title']
    slug = d['slug']
    total_eps = d['total_eps']
    prefix = d['prefix']
    expected = set(range(1, total_eps + 1))

    # 1. Check R2
    paginator = s3.get_paginator('list_objects_v2')
    pages = paginator.paginate(Bucket='shortlovers', Prefix=f"{prefix}/")
    r2_720 = set()
    r2_540 = set()
    has_cover = False
    for page in pages:
        for obj in page.get('Contents', []):
            k = obj['Key'].split('/')[-1]
            if k == 'cover.webp':
                has_cover = True
            elif k.startswith('ep') and k.endswith('_540p.mp4'):
                r2_540.add(int(k[2:-9]))
            elif k.startswith('ep') and k.endswith('.mp4'):
                r2_720.add(int(k[2:-4]))

    missing_r2_720 = sorted(list(expected - r2_720))
    missing_r2_540 = sorted(list(expected - r2_540))

    # 2. Check DB
    db_d = db_all.get(title.lower())
    db_eps_count = 0
    missing_db = list(expected)
    db_id = None
    views = None
    likes = None
    rating = None
    genres = []
    if db_d:
        db_id = db_d['id']
        views = db_d.get('views')
        likes = db_d.get('likes')
        rating = db_d.get('rating')
        genres = db_d.get('genres', [])
        r_eps = requests.get(f'https://api.shortlovers.id/api/dramas/{db_id}/episodes', headers=hdr)
        if r_eps.ok:
            eps_data = r_eps.json()
            db_nums = set(e['episodeNumber'] for e in eps_data)
            db_eps_count = len(db_nums)
            missing_db = sorted(list(expected - db_nums))

    report.append({
        'no': idx,
        'title': title,
        'slug': slug,
        'provider': d['provider'],
        'total_eps': total_eps,
        'has_cover': has_cover,
        'r2_720_count': len(r2_720),
        'missing_r2_720': missing_r2_720,
        'r2_540_count': len(r2_540),
        'missing_r2_540': missing_r2_540,
        'db_id': db_id,
        'db_count': db_eps_count,
        'missing_db': missing_db,
        'views': views,
        'likes': likes,
        'rating': rating,
        'genres': genres
    })

print(f"{'No':<3} | {'Judul':<35} | {'Prov':<4} | {'Exp':<3} | {'R2 720':<6} | {'R2 540':<6} | {'DB':<6} | {'Bolong?':<12}")
print("-" * 85)
for r in report:
    bolong = "AMAN" if not r['missing_r2_720'] and not r['missing_r2_540'] and not r['missing_db'] else f"BOLONG: {r['missing_db'] or r['missing_r2_720']}"
    print(f"{r['no']:<3} | {r['title'][:35]:<35} | {r['provider']:<4} | {r['total_eps']:<3} | {r['r2_720_count']:<6} | {r['r2_540_count']:<6} | {r['db_count']:<6} | {bolong:<12}")

with open('D:/temp_scraper/audit_report_10.json', 'w', encoding='utf-8') as f:
    json.dump(report, f, indent=2)
