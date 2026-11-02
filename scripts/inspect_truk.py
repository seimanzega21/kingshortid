import requests
import json
import base64
import re
from bs4 import BeautifulSoup

movie_key = 'truk-penembus-zaman-1-ml_7700063703198157829'
url = f'https://www.dracinema.com/movie/{movie_key}'

print(f"Fetching page: {url}")
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}, timeout=15)
print('Page status:', r.status_code)

title = ''
desc = ''
cover = ''
genres = []
total_eps = 0

if r.ok:
    soup = BeautifulSoup(r.text, 'html.parser')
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

pb_url = 'https://www.dracinema.com/api/playback'
headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==',
    'User-Agent': 'Mozilla/5.0'
}
r_pb = requests.post(pb_url, headers=headers, json={'movieKey': movie_key, 'episode': 1}, timeout=10)
print('Playback status:', r_pb.status_code)
if r_pb.ok:
    s = r_pb.json().get('token').split('.')[1]
    s += '=' * ((4 - len(s) % 4) % 4)
    data = json.loads(base64.b64decode(s.replace('-', '+').replace('_', '/')).decode('utf-8'))
    print('Playback kind:', data.get('kind'))
    meta = data.get('data', {}).get('meta', {})
    if not title: title = meta.get('movieName', '')
    if not cover: cover = meta.get('cover', '')
    if not total_eps: total_eps = meta.get('totalEps', 0)

    detail = data.get('data', {}).get('detail', {})
    v_urls = detail.get('videoUrls', [])
    print(f"Title: {title}")
    print(f"Total Eps: {total_eps}")
    print(f"Cover: {cover}")
    print(f"Genres: {genres}")
    print(f"Desc: {desc}")
    print(f"Video URLs count: {len(v_urls)}")
    if v_urls:
        print(f"First URL: {v_urls[0].get('url')[:80]}")
        print(f"First Key: {v_urls[0].get('key')}")
        print(f"First Quality: {v_urls[0].get('quality')}")
    print(f"Sub: {detail.get('sub')}")
    print(f"Inline sub: {bool(data.get('subtitle'))}")
