import requests, json, urllib3

urllib3.disable_warnings()

action_id = "700507208c80c1cec20417f181cf9375e57541baaa"
mid = "890117"
ep_no = 1
lang = "id"

url = f"https://vidrama.asia/watch/dubbingraja-ring-yang-bertopeng-jadi-si-lemah--{mid}/{ep_no}?provider=shortmax&lang={lang}"
hdrs = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36',
    'Referer': url,
    'Accept': 'text/x-component',
    'Content-Type': 'text/plain;charset=UTF-8',
    'next-action': action_id
}

payload = json.dumps([mid, ep_no, lang])
print("Sending request to:", url)
print("Payload:", payload)
print("Next-Action:", action_id)

r = requests.post(url, headers=hdrs, data=payload, verify=False, timeout=15)
print("Status:", r.status_code)
print("Headers:", r.headers)
print("Response text:")
print(r.text)
