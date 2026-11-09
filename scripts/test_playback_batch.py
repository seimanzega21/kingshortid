import requests
import json
import base64

candidates = [
    "dub-kecanduan-malam-1-ml_7704874780473707525",
    "benci-jadi-cinta-terlarang-ml_7701582311187287093",
    "jodohkan-ayah-dan-ibu-ml_7704959162450447413",
    "demi-hidup-bahagia-mandiri-ml_7701709905035578373",
    "menarik-kembali-hak-paten-ml_7700062507104275461",
    "cinta-di-usia-lima-puluh-dubbing-fr_16435",
    "pria-di-mimpiku-adalah-ayah-pacarku-rs_6aea8d2b0105f8798f02bbf5",
    "pewaris-wanita-memalsukan-kematiannya-dan-berkahwin-dengan-saingannya-dw_leiEXsBiO2",
    "aku-melihat-hitung-mundur-kematianmu-dw_WeOEvQIb4H"
]

for c in candidates:
    payload = {"movieKey": c, "episode": 1}
    headers = {
        "Content-Type": "application/json",
        "X-API-Key": "xb3MdwdLrZrpaDXvrLLwfP==",
        "Origin": "https://www.dracinema.com",
        "Referer": f"https://www.dracinema.com/play/{c}/1"
    }
    r = requests.post("https://www.dracinema.com/api/playback", json=payload, headers=headers)
    if r.ok and "token" in r.json():
        tok = r.json()["token"]
        payload_b64 = tok.split(".")[1]
        pad = "=" * ((4 - len(payload_b64) % 4) % 4)
        dec = json.loads(base64.urlsafe_b64decode(payload_b64 + pad))
        vurl = dec.get("data", {}).get("detail", {}).get("videoUrls", [{}])[0]
        m3u8 = dec.get("data", {}).get("m3u8", {})
        print(f"[OK] {c[:38]}: kind={dec.get('kind')}, has_key={bool(vurl.get('key'))}, has_m3u8={bool(m3u8.get('url'))}")
    else:
        print(f"[FAIL] {c[:38]}: {r.status_code}")
