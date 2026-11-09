import requests
import json
import base64
import re
from bs4 import BeautifulSoup

with open('D:/temp_scraper/all_kingshort_db_updated.json', 'r', encoding='utf-8') as f:
    ks_db = json.load(f)

def norm(s):
    if not s: return ''
    s = s.lower()
    s = re.sub(r'\[.*?\]|\(.*?\)', '', s)
    s = re.sub(r'[^a-z0-9]', '', s)
    return s

ks_titles = set(norm(d.get('title', '')) for d in ks_db)
ks_exact = set(d.get('title', '').strip().lower() for d in ks_db)

with open('D:/temp_scraper/candidates_50.json', 'r', encoding='utf-8') as f:
    candidates = json.load(f)

stable_candidates = [c for c in candidates if c['provider'] in ['ML', 'DW', 'SM', 'RS', 'FR', 'PD']]

headers_web = {'User-Agent': 'Mozilla/5.0'}
headers_api = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP=='
}

selected = []
seen_titles = set()

print(f"Scanning {len(stable_candidates)} candidates for 50 rock-solid dramas...")

for item in stable_candidates:
    if len(selected) >= 50:
        break

    slug = item['slug']
    prov = item['provider']

    # 1. Quick ep 1 test
    try:
        r = requests.post('https://www.dracinema.com/api/playback',
                          json={'movieKey': slug, 'episode': 1},
                          headers=headers_api, timeout=8)
        if not r.ok:
            continue
        tok = r.json().get('token')
        if not tok:
            continue
        s = tok.split('.')[1]
        pad = '=' * ((4 - len(s) % 4) % 4)
        dec = json.loads(base64.urlsafe_b64decode(s + pad))
        if dec.get('kind') not in ['ok', 'login_required']:
            continue
    except Exception:
        continue

    # 2. Get web page info
    try:
        r_web = requests.get(f"https://www.dracinema.com/movie/{slug}", headers=headers_web, timeout=10)
        if r_web.status_code != 200:
            continue
        soup = BeautifulSoup(r_web.text, 'html.parser')

        # Title
        h1 = soup.find('h1')
        raw_title = h1.text.strip().replace(' Sub Indo', '') if h1 else item['title']
        clean_title = re.sub(r'\s+Sub Indo$', '', raw_title, flags=re.IGNORECASE).strip()

        nt = norm(clean_title)
        if not nt or nt in ks_titles or clean_title.lower() in ks_exact or nt in seen_titles:
            continue

        # Episode count
        m = re.search(r'(\d+)\s+episode', r_web.text, re.IGNORECASE)
        eps = int(m.group(1)) if m else len(soup.find_all('a', href=re.compile(r'/play/' + re.escape(slug) + r'/\d+')))
        if eps <= 0 or eps > 200:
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

        # Determine softsub: DW provides WebVTT softsubs; others have hardsub
        has_softsub = (prov == 'DW') or bool(dec.get('subtitle') and len(dec.get('subtitle', '').strip()) > 20)

        seen_titles.add(nt)
        selected.append({
            'no': len(selected) + 1,
            'title': clean_title,
            'slug': slug,
            'provider': prov,
            'total_eps': eps,
            'desc': desc,
            'cover_url': cover_url,
            'genres': genres,
            'has_softsub': has_softsub,
            'prefix': f"dracinema/{slug}"
        })
        print(f"[{len(selected):02d}/50] [{prov}] {clean_title} ({eps} eps) | Softsub: {has_softsub}")
    except Exception as e:
        print(f"Error web info {slug}: {e}")

with open('D:/temp_scraper/batch_50_stable_metadata.json', 'w', encoding='utf-8') as f:
    json.dump(selected, f, indent=2)

print(f"\nFinalized {len(selected)} stable verified dramas in D:/temp_scraper/batch_50_stable_metadata.json!")
