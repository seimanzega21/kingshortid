import requests
import json
import re
from bs4 import BeautifulSoup

with open('D:/temp_scraper/candidates_50.json', 'r', encoding='utf-8') as f:
    candidates = json.load(f)

headers_web = {'User-Agent': 'Mozilla/5.0'}
headers_api = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP=='
}

verified_50 = []
print("Inspecting candidates to build top 50 verified dramas...")

for item in candidates:
    if len(verified_50) >= 50:
        break

    slug = item['slug']
    try:
        r = requests.get(f"https://www.dracinema.com/movie/{slug}", headers=headers_web, timeout=15)
        if r.status_code != 200:
            continue
        soup = BeautifulSoup(r.text, 'html.parser')

        # Title
        h1 = soup.find('h1')
        raw_title = h1.text.strip().replace(' Sub Indo', '') if h1 else item['title']
        clean_title = re.sub(r'\s+Sub Indo$', '', raw_title, flags=re.IGNORECASE).strip()

        # Episode count
        m = re.search(r'(\d+)\s+episode', r.text, re.IGNORECASE)
        eps = int(m.group(1)) if m else len(soup.find_all('a', href=re.compile(r'/play/' + re.escape(slug) + r'/\d+')))
        if eps <= 0 or eps > 200: # keep reasonable episode range
            continue

        # Description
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
            cover_url = item.get('cover_url', '')

        # Genres
        genres = [a.text.strip() for a in soup.find_all('a', href=re.compile(r'/genre/'))]
        if not genres:
            genres = ['Drama', 'Romantis']

        # Provider
        prov = item['provider']

        verified_50.append({
            'no': len(verified_50) + 1,
            'title': clean_title,
            'slug': slug,
            'provider': prov,
            'total_eps': eps,
            'desc': desc,
            'cover_url': cover_url,
            'genres': genres,
            'prefix': f"dracinema/{slug}"
        })
        print(f"[{len(verified_50):02d}/50] [{prov}] {clean_title} ({eps} eps)")
    except Exception as e:
        print(f"Error inspecting {slug}: {e}")

with open('D:/temp_scraper/batch_50_metadata.json', 'w', encoding='utf-8') as f:
    json.dump(verified_50, f, indent=2)

print(f"\nSuccessfully verified {len(verified_50)} dramas! Saved to D:/temp_scraper/batch_50_metadata.json")
