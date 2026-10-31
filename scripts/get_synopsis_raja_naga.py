import requests
from bs4 import BeautifulSoup
import re

url = 'https://www.dracinema.com/movie/terlahir-kembali-memilih-raja-naga-fr_14341'
r = requests.get(url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=15)
soup = BeautifulSoup(r.text, 'html.parser')
p_desc = soup.find('p', {'itemprop': 'description'})
if p_desc:
    print('Sinopsis itemprop:', p_desc.get_text().strip())
else:
    for m in re.finditer(r'Alur Terlahir Kembali[^\"]+', r.text):
        print('Alur:', m.group(0))
