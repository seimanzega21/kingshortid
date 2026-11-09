import requests
import re
from bs4 import BeautifulSoup

r = requests.get('https://www.dracinema.com', headers={'User-Agent': 'Mozilla/5.0'})
soup = BeautifulSoup(r.text, 'html.parser')
links = soup.find_all('a', href=re.compile(r'/movie/([a-zA-Z0-9_\-]+)'))

movies = []
seen = set()
for a in links:
    m = re.search(r'/movie/([a-zA-Z0-9_\-]+)', a['href'])
    if m:
        slug = m.group(1)
        if slug in seen:
            continue
        seen.add(slug)
        img = a.find('img')
        title = a.get_text(strip=True) or (img.get('alt') if img else '')
        movies.append({'slug': slug, 'title': title})

print(f"Total unique movies found on homepage: {len(movies)}")
for i, m in enumerate(movies[:35], 1):
    print(f"{i:02d}. {m['slug']} | Title: {m['title']}")
