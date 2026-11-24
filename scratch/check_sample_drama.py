import requests

r = requests.get('http://141.11.160.187:3000/api/dramas?limit=5', timeout=10)
print('Dramas response status:', r.status_code)
if r.ok:
    dramas = r.json()
    if isinstance(dramas, dict):
        dramas = dramas.get('dramas', [])
    for d in dramas[:3]:
        print('Title:', d.get('title'))
        print('Cover:', d.get('cover'))
        d_id = d.get('id')
        ep_r = requests.get(f'http://141.11.160.187:3000/api/dramas/{d_id}/episodes?limit=1', timeout=10)
        if ep_r.ok:
            eps = ep_r.json()
            if eps:
                print('Sample Ep 1 videoUrl:', eps[0].get('videoUrl'))
                print('Sample Ep 1 videoUrl540p:', eps[0].get('videoUrl540p'))
        print('-'*40)
