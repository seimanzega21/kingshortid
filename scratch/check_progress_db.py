import requests

r = requests.get('https://api.shortlovers.id/api/dramas?limit=1000', timeout=15)
if r.ok:
    dramas = r.json()
    if isinstance(dramas, dict):
        dramas = dramas.get('dramas', [])
    for d in dramas:
        if 'salah buang anak dewa laut' in d.get('title', '').lower():
            print("FOUND IN DB!")
            print("ID:", d.get('id'))
            print("Title:", d.get('title'))
            print("Cover:", d.get('cover'))
            print("Status:", d.get('status'))
            print("isActive:", d.get('isActive'))
            
            # check episodes
            ep_r = requests.get(f'https://api.shortlovers.id/api/dramas/{d.get("id")}/episodes?limit=100', timeout=10)
            if ep_r.ok:
                eps = ep_r.json()
                if isinstance(eps, dict):
                    eps = eps.get('episodes', [])
                print(f"Total episodes registered so far: {len(eps)}")
