import requests

API_BASE = 'https://api.shortlovers.id/api'
r = requests.get(f"{API_BASE}/dramas?limit=1000", timeout=15)
if r.ok:
    dramas = r.json()
    if isinstance(dramas, dict):
        dramas = dramas.get('dramas', [])
    found = [d for d in dramas if 'salah buang anak dewa laut' in d.get('title', '').lower()]
    print("Exact search matches:", found)
