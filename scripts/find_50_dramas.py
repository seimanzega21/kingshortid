import requests
import json
import re
from bs4 import BeautifulSoup

with open('D:/temp_scraper/all_kingshort_db_updated.json', 'r', encoding='utf-8') as f:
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

# Scan pages 1 to 20 of Dracinema collections
for page in range(1, 25):
    url = f'https://www.dracinema.com/collections' if page == 1 else f'https://www.dracinema.com/collections/page/{page}'
    try:
        r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
        if r.status_code != 200:
            continue
        soup = BeautifulSoup(r.text, 'html.parser')
        links = soup.find_all('a', href=re.compile(r'/movie/([a-zA-Z0-9_\-]+)'))
        for a in links:
            slug = re.search(r'/movie/([a-zA-Z0-9_\-]+)', a['href']).group(1)
            img = a.find('img')
            raw_title = a.get_text(strip=True) or (img.get('alt') if img else '')
            clean_title = re.sub(r'\s+Sub Indo$', '', raw_title, flags=re.IGNORECASE).strip()
            nt = norm(clean_title)
            if not nt or nt in ks_titles or clean_title.lower() in ks_exact or nt in seen_titles:
                continue
            seen_titles.add(nt)
            prov = slug.split('_')[0].split('-')[-1] if '_' in slug else 'other'
            unique_new.append({
                'slug': slug,
                'title': clean_title,
                'provider': prov.upper(),
                'cover_url': img.get('src').split('?')[0] if img and img.get('src') else ''
            })
    except Exception as e:
        print(f"Error fetching page {page}: {e}")

print(f"Total fresh unique candidate dramas found: {len(unique_new)}")

with open('D:/temp_scraper/candidates_50.json', 'w', encoding='utf-8') as f:
    json.dump(unique_new, f, indent=2)

for i, m in enumerate(unique_new[:50], 1):
    print(f"{i:02d}. [{m['provider']}] {m['title']} | slug: {m['slug']}")
