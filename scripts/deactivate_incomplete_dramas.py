import requests
import json

hdr = {
    'x-admin-key': '00ca04e3e2702be565d7bf44e783255247708289bce9b2fb6187a2e117f87fd14',
    'Content-Type': 'application/json'
}

r = requests.get('https://api.shortlovers.id/api/dramas?limit=1000&includeInactive=true', headers=hdr)
dramas = r.json().get('dramas', [])

with open('D:/temp_scraper/batch_50_stable_metadata.json', 'r', encoding='utf-8') as f:
    batch50 = json.load(f)

title_to_meta = {m['title'].lower(): m for m in batch50}

print("=== CHECKING AND DEACTIVATING INCOMPLETE DRAMAS IN DB ===")
deactivated = []
active_complete = []

for d in dramas:
    t = d.get('title', '').strip()
    m = title_to_meta.get(t.lower())
    if m:
        d_id = d['id']
        total_expected = m['total_eps']
        is_active = d.get('isActive', False)

        r_eps = requests.get(f'https://api.shortlovers.id/api/dramas/{d_id}/episodes', headers=hdr)
        eps_count = len(r_eps.json()) if r_eps.ok else 0

        is_complete = (eps_count == total_expected and total_expected > 0)

        if not is_complete:
            # Must be INACTIVE so mobile users do NOT see it
            if is_active:
                requests.patch(f'https://api.shortlovers.id/api/dramas/{d_id}', headers=hdr, json={'isActive': False})
                deactivated.append((t, eps_count, total_expected))
                print(f"[DEACTIVATED] {t} ({eps_count}/{total_expected} eps) -> Now HIDDEN (isActive: False)")
            else:
                print(f"[ALREADY HIDDEN] {t} ({eps_count}/{total_expected} eps) -> (isActive: False)")
        else:
            active_complete.append((t, eps_count))
            print(f"[PUBLISHED & COMPLETE] {t} ({eps_count}/{total_expected} eps) -> (isActive: True)")

print("\n--- Summary ---")
print(f"Total Published (100% Complete): {len(active_complete)}")
print(f"Total Hidden / Deactivated (Incomplete): {len(deactivated)}")
