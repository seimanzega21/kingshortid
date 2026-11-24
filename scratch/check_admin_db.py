import requests

ADMIN_KEY = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR = {'x-admin-key': ADMIN_KEY}

r = requests.get('https://api.shortlovers.id/api/admin/dramas?limit=100', headers=ADMIN_HDR, timeout=15)
print("Admin dramas status:", r.status_code)
if r.ok:
    dramas = r.json()
    if isinstance(dramas, dict):
        dramas = dramas.get('dramas', [])
    for d in dramas:
        if 'salah buang' in d.get('title', '').lower():
            print("FOUND IN ADMIN DB!")
            print("ID:", d.get('id'), "Title:", d.get('title'))
            break
