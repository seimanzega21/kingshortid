import json
import requests

hdr = {
    'x-admin-key': '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14',
    'Content-Type': 'application/json'
}

with open('D:/temp_scraper/batch_50_stable_metadata.json', 'r', encoding='utf-8') as f:
    batch50 = json.load(f)

r = requests.get('https://api.shortlovers.id/api/dramas?limit=1000&includeInactive=true', headers=hdr)
db_dramas = {d.get('title', '').strip().lower(): d for d in r.json().get('dramas', [])}

completed = []
pending = []

for m in batch50:
    t = m['title']
    exp = m['total_eps']
    d = db_dramas.get(t.lower())
    if d:
        d_id = d['id']
        r_eps = requests.get(f"https://api.shortlovers.id/api/dramas/{d_id}/episodes", headers=hdr)
        cnt = len(r_eps.json()) if r_eps.ok else 0
        is_active = d.get('isActive', False)
        if cnt == exp and exp > 0:
            completed.append((m['no'], t, m['provider'], cnt, exp, is_active, d_id))
        else:
            pending.append((m['no'], t, m['provider'], cnt, exp, is_active, d_id, m['slug']))
    else:
        pending.append((m['no'], t, m['provider'], 0, exp, False, None, m['slug']))

print(f"=== COMPLETED & TAYANG (100% LENGKAP) ({len(completed)}/50) ===")
for no, t, prov, cnt, exp, active, did in completed:
    print(f"  [{no:02d}] {t} [{prov}] -> {cnt}/{exp} eps (isActive: {active})")

print(f"\n=== PENDING / BELUM SELESAI ({len(pending)}/50) ===")
for no, t, prov, cnt, exp, active, did, slug in pending[:15]:
    print(f"  [{no:02d}] {t} [{prov}] -> {cnt}/{exp} eps (isActive: {active}) | slug: {slug}")

with open('D:/temp_scraper/pending_batch_50.json', 'w', encoding='utf-8') as fp:
    json.dump([{'no': p[0], 'title': p[1], 'provider': p[2], 'current_eps': p[3], 'total_eps': p[4], 'slug': p[7]} for p in pending], fp, indent=2)
