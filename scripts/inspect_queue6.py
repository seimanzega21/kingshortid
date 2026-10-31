import requests
import json
import base64
import re
from bs4 import BeautifulSoup

dramas = [
    {
        'key': 'aku-bisa-memanggil-arwah-ml_7649690860719721477',
        'url': 'https://www.dracinema.com/movie/aku-bisa-memanggil-arwah-ml_7649690860719721477'
    },
    {
        'key': 'cinta-tersembunyi-dewa-laut-rs_6ad1ede5e9b5e18da500e0bb',
        'url': 'https://www.dracinema.com/movie/cinta-tersembunyi-dewa-laut-rs_6ad1ede5e9b5e18da500e0bb'
    },
    {
        'key': 'ratu-es-turun-timbangan-ns_2109185327282671617',
        'url': 'https://www.dracinema.com/movie/ratu-es-turun-timbangan-ns_2109185327282671617'
    },
    {
        'key': 'manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara-dw_fhU2HzaYUX',
        'url': 'https://www.dracinema.com/movie/manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara-dw_fhU2HzaYUX'
    },
    {
        'key': 'suami-jenius-tahun-1995-ns_2111270990117056513',
        'url': 'https://www.dracinema.com/movie/suami-jenius-tahun-1995-ns_2111270990117056513'
    },
    {
        'key': 'sulih-suara-jaket-lusuh-isinya-miliarder-ns_2115333133600698369',
        'url': 'https://www.dracinema.com/movie/sulih-suara-jaket-lusuh-isinya-miliarder-ns_2115333133600698369'
    }
]

headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==',
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'
}

results = []

def parse_jwt(token):
    s = token.split('.')[1]
    s += '=' * ((4 - len(s) % 4) % 4)
    return json.loads(base64.b64decode(s.replace('-', '+').replace('_', '/')).decode('utf-8'))

for d in dramas:
    key = d['key']
    print(f"\n--- Checking: {key} ---")
    r_page = requests.get(d['url'], headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
    title = ''
    desc = ''
    cover = ''
    genres = []
    total_eps = 0
    if r_page.ok:
        soup = BeautifulSoup(r_page.text, 'html.parser')
        p_desc = soup.find('p', {'itemprop': 'description'})
        desc = p_desc.get_text().strip() if p_desc else ''
        for s in soup.find_all('script', type='application/ld+json'):
            if s.string and 'TVSeries' in s.string:
                try:
                    js = json.loads(s.string)
                    title = js.get('name', '')
                    cover = js.get('image', '')
                    genres = js.get('genre', [])
                    total_eps = js.get('numberOfEpisodes', 0)
                except Exception:
                    pass

    # check playback
    r_pb = requests.post('https://www.dracinema.com/api/playback', headers=headers, json={'movieKey': key, 'episode': 1}, timeout=10)
    pb_data = {}
    if r_pb.ok:
        pb_data = parse_jwt(r_pb.json()['token'])
        meta = pb_data.get('data', {}).get('meta', {})
        if not title: title = meta.get('movieName', '')
        if not cover: cover = meta.get('cover', '')
        if not total_eps: total_eps = meta.get('totalEps', 0)

    detail = pb_data.get('data', {}).get('detail', {})
    v_urls = detail.get('videoUrls', [])
    has_sub = bool(pb_data.get('subtitle')) or bool(detail.get('sub')) or bool(v_urls and v_urls[0].get('cdn'))
    first_url = v_urls[0].get('url', '') if v_urls else ''
    first_key = v_urls[0].get('key', None) if v_urls else None

    info = {
        'key': key,
        'title': title,
        'total_eps': total_eps,
        'cover': cover,
        'genres': genres,
        'desc': desc,
        'has_sub': has_sub,
        'first_url': first_url[:80],
        'first_key': first_key
    }
    results.append(info)
    print(f"Title: {title} | Eps: {total_eps}")
    print(f"URL: {first_url[:70]} | Key: {first_key}")
    print(f"Has sub: {has_sub} | Genres: {genres}")

with open('D:/temp_scraper/queue_meta.json', 'w', encoding='utf-8') as out:
    json.dump(results, out, indent=2)

print("\nSaved all 6 drama metadata to D:/temp_scraper/queue_meta.json!")
