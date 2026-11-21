import requests, random, time

API_BASE  = 'https://api.shortlovers.id'
ADMIN_KEY = '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14'
ADMIN_HDR = {'x-admin-key': ADMIN_KEY, 'Content-Type': 'application/json'}

target_slugs = [
    "pacar-sewaan-ternyata-bos",
    "rongsokan-bisa-bicara",
    "istri-raksasa-pelindungku",
    "terjebak-di-pulau-asing-1",
    "mata-emas-pengubah-takdir-1"
]

print("[*] Background Auto-Patcher Started...")

while True:
    try:
        r = requests.get(f'{API_BASE}/api/dramas?limit=50&includeInactive=true', timeout=15).json()
        dramas = r if isinstance(r, list) else r.get('dramas', [])
        
        patched_count = 0
        found_slugs = set()
        
        for d in dramas:
            for slug in target_slugs:
                if slug in d.get('slug', '').lower() or slug.replace('-', ' ') in d.get('title', '').lower():
                    found_slugs.add(slug)
                    curr_v = d.get('views', 0)
                    curr_l = d.get('likes', 0)
                    curr_r = d.get('rating', 0)
                    
                    if curr_v == 0 or curr_l == 0 or curr_r == 0:
                        v = random.randint(2000, 5000)
                        l = random.randint(1000, 2500)
                        rat = round(random.uniform(9.1, 9.8), 1)
                        
                        payload = {'views': v, 'likes': l, 'rating': rat}
                        up = requests.patch(f'{API_BASE}/api/dramas/{d["id"]}', headers=ADMIN_HDR, json=payload, timeout=10)
                        if up.ok:
                            print(f"[+] [AUTO-PATCHED] {d['title']} -> Views: {v}, Likes: {l}, Rating: {rat}", flush=True)
                        else:
                            print(f"[-] Gagal patch {d['title']}: {up.status_code}", flush=True)
                    else:
                        patched_count += 1
                        
        if len(found_slugs) == len(target_slugs) and patched_count == len(target_slugs):
            print("[*] Semua 5 drama sudah memiliki View, Like, dan Rating! Patcher selesai.")
            break
            
    except Exception as e:
        print(f"[!] Error in patcher loop: {e}", flush=True)
        
    time.sleep(15)
