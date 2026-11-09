import requests
import json
import re
from bs4 import BeautifulSoup

with open('D:/temp_scraper/all_kingshort_db.json', 'r', encoding='utf-8') as f:
    ks_db = json.load(f)

def norm(s):
    if not s:
        return ''
    s = s.lower()
    s = re.sub(r'\[.*?\]|\(.*?\)', '', s)
    s = re.sub(r'[^a-z0-9]', '', s)
    return s

ks_titles = set(norm(d.get('title', '')) for d in ks_db)
ks_exact = set(d.get('title', '').strip().lower() for d in ks_db)

seen_titles = set()
unique_new = []

for page in range(1, 6):
    url = f'https://www.dracinema.com/collections' if page == 1 else f'https://www.dracinema.com/collections/page/{page}'
    r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'})
    if r.status_code != 200:
        continue
    soup = BeautifulSoup(r.text, 'html.parser')
    for a in soup.find_all('a', href=re.compile(r'/movie/([a-zA-Z0-9_\-]+)')):
        slug = re.search(r'/movie/([a-zA-Z0-9_\-]+)', a['href']).group(1)
        img = a.find('img')
        raw_title = a.get_text(strip=True) or (img.get('alt') if img else '')
        clean_title = re.sub(r'\s+Sub Indo$', '', raw_title, flags=re.IGNORECASE).strip()
        nt = norm(clean_title)
        if not nt or nt in ks_titles or clean_title.lower() in ks_exact or nt in seen_titles:
            continue
        seen_titles.add(nt)
        prov = slug.split('_')[0].split('-')[-1] if '_' in slug else 'other'
        unique_new.append({'slug': slug, 'title': clean_title, 'provider': prov})

print(f"Total strictly unique new titles: {len(unique_new)}")

top10 = []
for item in unique_new:
    slug = item['slug']
    r = requests.get(f'https://www.dracinema.com/movie/{slug}', headers={'User-Agent': 'Mozilla/5.0'})
    if r.status_code != 200:
        continue
    soup = BeautifulSoup(r.text, 'html.parser')
    h1 = soup.find('h1')
    title = h1.text.strip().replace(' Sub Indo', '') if h1 else item['title']

    # Provider
    prov = item['provider']

    # Episodes
    m = re.search(r'(\d+)\s+episode', r.text, re.IGNORECASE)
    eps = int(m.group(1)) if m else len(soup.find_all('a', href=re.compile(r'/play/' + re.escape(slug) + r'/\d+')))

    # Genres
    genres = [a.text.strip() for a in soup.find_all('a', href=re.compile(r'/genre/'))]
    if not genres:
        genres = ['Drama']

    top10.append({
        'title': title,
        'slug': slug,
        'provider': prov.upper(),
        'eps': eps,
        'genres': genres
    })
    if len(top10) == 10:
        break

with open('D:/temp_scraper/top10_unique_plan.json', 'w', encoding='utf-8') as f:
    json.dump(top10, f, indent=2)

print("\n=== TOP 10 RENCANA SEDOT DRAMA TERBARU (STRICTLY UNIQUE & NO DUPLICATE) ===")
for i, d in enumerate(top10, 1):
    g_str = ", ".join(d['genres'][:3])
    print(f"{i:02d}. [{d['provider']}] {d['title']} ({d['eps']} eps)")
    print(f"    Genres: {g_str}")
    print(f"    Slug: {d['slug']}")
