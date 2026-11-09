import requests
import re
import json
from bs4 import BeautifulSoup

# Load KingShort DB titles
with open('D:/temp_scraper/all_kingshort_db.json', 'r', encoding='utf-8') as f:
    kingshort_dramas = json.load(f)

def normalize(s):
    if not s:
        return ''
    s = s.lower()
    # remove punctuation, [dubbing], (dub), etc
    s = re.sub(r'\[.*?\]|\(.*?\)', '', s)
    s = re.sub(r'[^a-z0-9]', '', s)
    return s

ks_titles = set()
ks_exact = set()
for d in kingshort_dramas:
    t = d.get('title', '').strip()
    if t:
        ks_exact.add(t.lower())
        ks_titles.add(normalize(t))

print(f"Total KingShort dramas loaded: {len(kingshort_dramas)} (Normalized: {len(ks_titles)})")

# Fetch Dracinema collections
dracinema_candidates = []
seen_slugs = set()

for page_idx in range(1, 4):
    url = f'https://www.dracinema.com/collections' if page_idx == 1 else f'https://www.dracinema.com/collections/page/{page_idx}'
    r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
    if r.status_code != 200:
        break
    soup = BeautifulSoup(r.text, 'html.parser')
    links = soup.find_all('a', href=re.compile(r'/movie/([a-zA-Z0-9_\-]+)'))
    for a in links:
        m = re.search(r'/movie/([a-zA-Z0-9_\-]+)', a['href'])
        if not m:
            continue
        slug = m.group(1)
        if slug in seen_slugs:
            continue
        seen_slugs.add(slug)
        img = a.find('img')
        title = a.get_text(strip=True) or (img.get('alt') if img else '')
        provider = slug.split('_')[0].split('-')[-1] if '_' in slug else ''
        dracinema_candidates.append({
            'slug': slug,
            'title': title,
            'provider': provider,
            'url': f'https://www.dracinema.com/movie/{slug}'
        })

print(f"Total candidate movies fetched from Dracinema: {len(dracinema_candidates)}")

# Check duplicate status
new_movies = []
existing_movies = []

for c in dracinema_candidates:
    norm = normalize(c['title'])
    if norm in ks_titles or c['title'].lower() in ks_exact:
        existing_movies.append(c)
    else:
        new_movies.append(c)

print(f"\nAlready in KingShort DB: {len(existing_movies)}")
print(f"Brand New (NOT in KingShort DB): {len(new_movies)}")

print("\n=== TOP 20 BRAND NEW DRAMAS FROM DRACINEMA ===")
for i, m in enumerate(new_movies[:20], 1):
    print(f"{i:02d}. [{m['provider']}] {m['title']} | slug: {m['slug']}")
