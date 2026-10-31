import requests
import json
import base64

headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP==',
    'User-Agent': 'Mozilla/5.0'
}

def parse_jwt(token):
    s = token.split('.')[1]
    s += '=' * ((4 - len(s) % 4) % 4)
    return json.loads(base64.b64decode(s.replace('-', '+').replace('_', '/')).decode('utf-8'))

keys = [
    'cinta-tersembunyi-dewa-laut-rs_6ad1ede5e9b5e18da500e0bb',
    'ratu-es-turun-timbangan-ns_2109185327282671617',
    'manusia-yang-kunikahi-buat-surga-tunduk-sulih-suara-dw_fhU2HzaYUX',
    'suami-jenius-tahun-1995-ns_2111270990117056513',
    'sulih-suara-jaket-lusuh-isinya-miliarder-ns_2115333133600698369'
]

for k in keys:
    r = requests.post('https://www.dracinema.com/api/playback', headers=headers, json={'movieKey': k, 'episode': 1})
    if r.ok:
        d = parse_jwt(r.json()['token'])
        sub = d.get('subtitle')
        detail_sub = d.get('data', {}).get('detail', {}).get('sub')
        cdn = d.get('data', {}).get('detail', {}).get('videoUrls', [{}])[0].get('cdn')
        print(f"\nDrama: {k.split('-')[0]} ({d.get('providerCode')})")
        print(f"  inlineSub: {bool(sub)} | detail_sub: {detail_sub} | cdn: {cdn}")
        if sub:
            print("  inlineSub snippet:", sub[:100].replace('\n', ' '))
