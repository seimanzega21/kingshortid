import requests

for url in ['https://api.shortlovers.id/api/dramas?limit=3', 'https://api.shortlovers.id/dramas?limit=3']:
    try:
        r = requests.get(url, timeout=10)
        print(url, "->", r.status_code)
        if r.ok:
            data = r.json()
            dramas = data if isinstance(data, list) else data.get('dramas', [])
            print(f"Total returned: {len(dramas)}")
            if dramas:
                print("First drama title:", dramas[0].get('title'))
    except Exception as e:
        print(url, "error:", e)
