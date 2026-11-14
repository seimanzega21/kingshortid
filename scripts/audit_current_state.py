import os
import json
import requests

with open('D:/temp_scraper/batch_50_stable_metadata.json', 'r', encoding='utf-8') as f:
    dramas = json.load(f)

dumps_dir = 'D:/temp_scraper/batch_50_dumps'
valid_dumps = set()
for fn in os.listdir(dumps_dir):
    if fn.endswith('.json'):
        try:
            with open(os.path.join(dumps_dir, fn), 'r', encoding='utf-8') as fp:
                data = json.load(fp)
                if data and all(x.get('kind') == 'ok' and x.get('url') for x in data):
                    valid_dumps.add(fn[:-5])
        except:
            pass

print(f'Total valid complete dumps ready on disk: {len(valid_dumps)}')

hdr = {'x-admin-key': '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'}
r = requests.get('https://api.shortlovers.id/api/dramas?limit=1000&includeInactive=true', headers=hdr)
db_map = {d.get('title', '').strip().lower(): d for d in r.json().get('dramas', [])}

db_completed = []
ready_to_process = []
need_browser_dump = []

for m in dramas:
    t = m['title']
    exp = m['total_eps']
    slug = m['slug']
    db_d = db_map.get(t.lower())
    is_done = False
    if db_d and db_d.get('isActive'):
        r_eps = requests.get('https://api.shortlovers.id/api/dramas/' + db_d['id'] + '/episodes', headers=hdr)
        if r_eps.ok and len(r_eps.json()) == exp:
            is_done = True

    if is_done:
        db_completed.append(m)
    elif slug in valid_dumps:
        ready_to_process.append(m)
    else:
        need_browser_dump.append(m)

print(f"100% Selesai & Tayang di DB: {len(db_completed)} / 50")
print(f"Dump lengkap & Siap di-ingest saat ini: {len(ready_to_process)} / 50")
for m in ready_to_process:
    print(f"  -> Ready to Ingest: [{m['no']:02d}] {m['title']} [{m['provider']}] ({m['total_eps']} eps)")

print(f"Perlu di-dump via browser: {len(need_browser_dump)} / 50")
for m in need_browser_dump[:10]:
    print(f"  -> Need dump: [{m['no']:02d}] {m['title']} [{m['provider']}] ({m['total_eps']} eps)")

with open('D:/temp_scraper/need_browser_dump.json', 'w', encoding='utf-8') as fp:
    json.dump([{'no': m['no'], 'title': m['title'], 'slug': m['slug'], 'eps': m['total_eps']} for m in need_browser_dump], fp, indent=2)
