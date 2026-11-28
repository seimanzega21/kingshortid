import requests

API_BASE = 'https://api.shortlovers.id/api'
ADMIN_KEY = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR = {'x-admin-key': ADMIN_KEY}

r = requests.get(f'{API_BASE}/dramas?limit=2000&includeInactive=true', headers=ADMIN_HDR, timeout=20)
if r.ok:
    dramas = r.json().get('dramas', [])
    for d in dramas:
        title = d.get('title', '')
        if 'penakluk' in title.lower() or 'kelaparan' in title.lower():
            did = d.get('id')
            print(f"Found: id={did}, title={title}, totalEpisodes={d.get('totalEpisodes')}, isActive={d.get('isActive')}")
            r_ep = requests.get(f"{API_BASE}/admin/dramas/{did}/episodes", headers=ADMIN_HDR, timeout=15)
            if r_ep.ok:
                print('  Uploaded episodes in DB:', len(r_ep.json().get('episodes', [])))
