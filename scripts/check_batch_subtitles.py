import requests
import json
import base64

with open('D:/temp_scraper/batch_metadata_10.json', 'r', encoding='utf-8') as f:
    dramas = json.load(f)

headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP=='
}

results = []
for d in dramas:
    slug = d['slug']
    title = d['title']
    prov = d['provider']

    # Check ep 1
    r = requests.post('https://www.dracinema.com/api/playback', json={'movieKey': slug, 'episode': 1}, headers=headers)
    tok = r.json().get('token')
    sub_text = None
    has_sub = False
    sub_len = 0
    sub_cdn = None
    if tok:
        s = tok.split('.')[1]
        pad = '=' * ((4 - len(s) % 4) % 4)
        dec = json.loads(base64.urlsafe_b64decode(s + pad))
        sub_text = dec.get('subtitle')
        has_sub = bool(sub_text and len(sub_text.strip()) > 10)
        sub_len = len(sub_text) if sub_text else 0
        vurls = dec.get('data', {}).get('detail', {}).get('videoUrls', [{}])[0]
        sub_cdn = vurls.get('cdn')

    results.append({
        'title': title,
        'slug': slug,
        'prov': prov,
        'has_softsub_in_api': has_sub,
        'sub_len': sub_len,
        'sub_cdn': sub_cdn
    })

print(f"{'No':<3} | {'Judul':<35} | {'Prov':<4} | {'Softsub in API?':<16} | {'Sub len':<8}")
print("-" * 75)
for i, res in enumerate(results, 1):
    print(f"{i:<3} | {res['title'][:35]:<35} | {res['prov']:<4} | {str(res['has_softsub_in_api']):<16} | {res['sub_len']:<8}")
