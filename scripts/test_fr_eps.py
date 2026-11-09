import requests
import json
import base64

headers = {
    'Content-Type': 'application/json',
    'X-API-Key': 'xb3MdwdLrZrpaDXvrLLwfP=='
}

for ep in [1, 15, 30, 45, 62]:
    r = requests.post('https://www.dracinema.com/api/playback', json={'movieKey': 'cinta-di-usia-lima-puluh-dubbing-fr_16435', 'episode': ep}, headers=headers)
    tok = r.json().get('token')
    if tok:
        s = tok.split('.')[1]
        pad = '=' * ((4 - len(s) % 4) % 4)
        dec = json.loads(base64.urlsafe_b64decode(s + pad))
        vurl = dec.get('data', {}).get('detail', {}).get('videoUrls', [{}])[0]
        print(f"Ep {ep}: kind={dec.get('kind')}, has_url={bool(vurl.get('url'))}")
    else:
        print(f"Ep {ep}: status={r.status_code}")
