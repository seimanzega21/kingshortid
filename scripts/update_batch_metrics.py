import json
import random
import requests

with open('D:/temp_scraper/batch_metadata_10.json', 'r', encoding='utf-8') as f:
    dramas = json.load(f)

hdr = {'x-admin-key': '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14', 'Content-Type': 'application/json'}
r = requests.get('https://api.shortlovers.id/api/dramas?limit=1000&includeInactive=true', headers=hdr)
db_all = {d.get('title', '').strip().lower(): d for d in r.json().get('dramas', [])}

for idx, meta in enumerate(dramas, 1):
    title = meta['title']
    d = db_all.get(title.lower())
    if not d:
        print(f"[{idx}] {title}: NOT IN DB!")
        continue

    d_id = d['id']
    genres = d.get('genres', [])

    # Check if title has dubbing keyword
    is_dub = any(tag in title.lower() for tag in ['(dub)', '(dubbing)', '[dubbing]', '[dub]', '(sulih suara)', '[sulih suara]', 'dubbing', 'sulih suara'])
    if is_dub:
        if 'Sulih Suara' not in genres:
            genres.insert(0, 'Sulih Suara')
        # Ensure it's at the front
        elif genres[0] != 'Sulih Suara':
            genres.remove('Sulih Suara')
            genres.insert(0, 'Sulih Suara')

    # Clean up generic list
    clean_g = []
    seen = set()
    for g in genres:
        if g.lower() not in seen:
            seen.add(g.lower())
            clean_g.append(g)
    clean_g = clean_g[:6]

    # Check views, likes, rating
    cur_views = d.get('views', 0)
    cur_likes = d.get('likes', 0)
    cur_rating = d.get('rating', 0.0)

    # If not in range or 0, generate fresh attractive realistic values
    # max view 5000, max like 3000, max rating 9.8
    if cur_views == 0 or cur_views > 5000:
        cur_views = random.randint(3100, 4880)
    if cur_likes == 0 or cur_likes > 3000:
        cur_likes = random.randint(int(cur_views * 0.45), min(2950, int(cur_views * 0.65)))
    if cur_rating == 0 or cur_rating > 9.8 or cur_rating < 9.0:
        cur_rating = round(random.uniform(9.4, 9.8), 1)

    patch_payload = {
        'views': cur_views,
        'likes': cur_likes,
        'rating': cur_rating,
        'genres': clean_g,
        'totalEpisodes': meta['total_eps'],
        'isActive': True
    }

    res = requests.patch(f"https://api.shortlovers.id/api/dramas/{d_id}", headers=hdr, json=patch_payload)
    print(f"[{idx:02d}] {title[:32]:<32} | Views: {cur_views:<4} | Likes: {cur_likes:<4} | Rate: {cur_rating} | Genres: {clean_g}")
