import requests, json, base64

url = 'https://www.dracinema.com/api/playback'
headers = {
    'accept': 'application/json, text/plain, */*',
    'content-type': 'application/json',
    'origin': 'https://www.dracinema.com',
    'referer': 'https://www.dracinema.com/play/menaklukkan-dunia-bermodal-satu-dolar-dubbing-fr_17076',
    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/157.0.0.0 Safari/537.36',
    'x-api-key': 'xb3MdwdLrZrpaDXvrLLwfP=='
}

cookies = {
    '_ga': 'GA1.1.715947032.1790505981',
    'dracinema_device_id': '70435ec4-c57d-4d9b-93ed-dac9710b7d7b',
    '__Secure-next-auth.session-token': 'eyJhbGciOiJkaXIiLCJlbmMiOiJBMjU2R0NNIn0..3GKAABXRuSAU-5Jp.J5YR3cziP_ZqMdlUg1IqRArcjmy2eaFVSSN5k1IwZrdyHdy_U1FZsR2oNM_yTfH_ADpIhyLUpfJU5v88ylAapFTMGJBb4YYxFZKMh36T6Mo6uEzwHfT3U1nP2ULCr9lHhcjeWKGiRt2nWgZRJhvtBv6lIgEmUXf-u7epfDxI9Li8WxA39R0c0001upq7zp8vUE2BsjgLbdNzFDemkIWSUn3Fs60n1pshysFukjDp3M-1nSaDkPmYYUisH5qmsL-mKAUUouzqfJ1fWBAJuHMmUaGmSEaGm5nvMy-NphOV_aercJJsXlqqAWTKDJM50YGZo-MI3Yk4AVd1q5E.p1AR_NJKhiIE5fVrDm6lEQ',
    'cf_clearance': 'CrPBBsl84jWBEKE_UH9S5ae4CLvINhiDZNVvrP6XwoWSo2eadQSQd78xi9yTjmDuzGICKai-v3uulLHoKeTJHKujQ6g4GoINEw4sg8HLJh4NKwWORAW1C4VY_DeJUJMG_658R4pGPiJvCjvjRKu8MN5U2NZWW7d8a2H7cg9ePZjLxe81Bb5QWvUy_rr8etf_TPBtQtr-RCYltypAuayPdBEKf2xQnPd3ZHAjkHa-DKUooTbb6T_LticsuQSBLXoJtbqNGsTimVMrDfWvX__PUv8-amlw_P1pZhtxZefwQsSDF7s32WeJfI_J5jbwSuMbrSjcZSr9uEUwLEq_'
}

def decode_jwt(t):
    p = t.split('.')[1].replace('-','+').replace('_','/')
    pad = 4 - len(p) % 4
    if pad != 4: p += '=' * pad
    return json.loads(base64.b64decode(p).decode('utf-8', errors='replace'))

for ep in [1, 6, 25, 70]:
    payload = {'movieKey': 'menaklukkan-dunia-bermodal-satu-dolar-dubbing-fr_17076', 'episode': ep}
    r = requests.post(url, headers=headers, cookies=cookies, json=payload, timeout=10)
    print(f'EP {ep}: status={r.status_code}', end=' ')
    if r.ok:
        data = r.json()
        if 'token' in data:
            jwt_data = decode_jwt(data['token'])
            kind = jwt_data.get('kind')
            print(f'kind={kind} ', end='')
            vids = jwt_data.get('data', {}).get('detail', {}).get('videoUrls', [])
            if vids:
                print(f'url={vids[0]["url"][:65]}...')
            else:
                print('no videos')
        else:
            print(data)
    else:
        print(r.text[:100])
