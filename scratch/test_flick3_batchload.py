import requests, json, urllib3

urllib3.disable_warnings()

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': 'https://vidrama.asia/movie/pengantin-pengganti-taklukkan-bos-mafia--15491?provider=flick3&lang=6'
}

url = 'https://vidrama.asia/api/flick3/batchload/15491?lang=6'
print('Fetching:', url)
r = requests.get(url, headers=headers, verify=False, timeout=15)
print('Status:', r.status_code)
if r.ok:
    data = r.json()
    print('status_code:', data.get('status_code'))
    d = data.get('data', {})
    print('playlet_id:', d.get('playlet_id'))
    print('title:', d.get('title'))
    print('introduce:', d.get('introduce'))
    print('cover:', d.get('cover'))
    print('upload_num:', d.get('upload_num'))
    chapters = d.get('list', [])
    print('Total chapters:', len(chapters))
    if chapters:
        print('Chapter 1:', json.dumps(chapters[0], indent=2))
        print('Last Chapter:', json.dumps(chapters[-1], indent=2))
else:
    print('Error:', r.text)
