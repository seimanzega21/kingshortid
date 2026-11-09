import requests
import json
import re
from bs4 import BeautifulSoup

with open('D:/temp_scraper/top10_unique_plan.json', 'r', encoding='utf-8') as f:
    plan = json.load(f)

full_meta = []
for item in plan:
    slug = item['slug']
    r = requests.get(f'https://www.dracinema.com/movie/{slug}', headers={'User-Agent': 'Mozilla/5.0'})
    soup = BeautifulSoup(r.text, 'html.parser')

    # Title
    h1 = soup.find('h1')
    raw_title = h1.text.strip().replace(' Sub Indo', '') if h1 else item['title']
    clean_title = re.sub(r'\s+Sub Indo$', '', raw_title, flags=re.IGNORECASE).strip()

    # Description / Synopsis
    desc = ''
    meta_desc = soup.find('meta', {'name': 'description'})
    if meta_desc and meta_desc.get('content'):
        desc = meta_desc['content'].strip()
    if not desc or len(desc) < 30:
        syn_h2 = soup.find(lambda e: e.name == 'h2' and 'sinopsis' in e.text.lower())
        if syn_h2:
            p = syn_h2.find_next_sibling('p') or syn_h2.find_parent().find('p')
            if p:
                desc = p.text.strip()
    if not desc:
        desc = f"Nonton {clean_title} subtitle Indonesia kualitas HD gratis di KingShort."

    # Cover
    cover_url = ''
    og_img = soup.find('meta', {'property': 'og:image'})
    if og_img and og_img.get('content'):
        cover_url = og_img['content']
    if not cover_url:
        img = soup.find('img', {'alt': re.compile(re.escape(clean_title[:10]), re.IGNORECASE)})
        if img and img.get('src'):
            cover_url = img['src'].split('?')[0]

    # Genres
    genres = [a.text.strip() for a in soup.find_all('a', href=re.compile(r'/genre/'))]
    if not genres:
        genres = ['Drama', 'Romantis']

    # User rule: if title has (DUB), (Dubbing), (Sulih Suara), add 'Sulih Suara' genre
    is_dub = any(tag in clean_title.lower() for tag in ['(dub)', '(dubbing)', '[dubbing]', '[dub]', '(sulih suara)', '[sulih suara]', 'dubbing', 'sulih suara'])
    if is_dub and 'Sulih Suara' not in genres:
        genres.append('Sulih Suara')

    full_meta.append({
        'title': clean_title,
        'slug': slug,
        'provider': item['provider'],
        'total_eps': item['eps'],
        'desc': desc,
        'cover_url': cover_url,
        'genres': genres,
        'dump_file': f"D:/temp_scraper/batch_dumps/{slug}.json",
        'prefix': f"dracinema/{slug}"
    })

with open('D:/temp_scraper/batch_metadata_10.json', 'w', encoding='utf-8') as f:
    json.dump(full_meta, f, indent=2)

print(f"Extracted metadata for {len(full_meta)} dramas:")
for i, m in enumerate(full_meta, 1):
    print(f"{i:02d}. {m['title']} ({m['total_eps']} eps)")
    print(f"    Genres: {m['genres']}")
    print(f"    Cover: {m['cover_url']}")
