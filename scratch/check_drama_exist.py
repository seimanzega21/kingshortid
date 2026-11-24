import requests

API_BASE = 'https://api.shortlovers.id/api'
title = 'Salah Buang Anak Dewa Laut'

r = requests.get(f"{API_BASE}/dramas", params={"search": title}, timeout=15)
print("Search status:", r.status_code)
if r.ok:
    data = r.json()
    dramas = data if isinstance(data, list) else data.get('dramas', [])
    print("Dramas found:", len(dramas))
    for d in dramas:
        print("ID:", d.get('id'), "Title:", d.get('title'))
