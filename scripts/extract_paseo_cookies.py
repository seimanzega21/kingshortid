import sqlite3
import json
import base64
import os
import shutil
import ctypes
from ctypes import wintypes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

class DATA_BLOB(ctypes.Structure):
    _fields_ = [('cbData', wintypes.DWORD), ('pbData', ctypes.POINTER(ctypes.c_byte))]

def decrypt_dpapi(data):
    blob_in = DATA_BLOB(len(data), ctypes.cast(ctypes.create_string_buffer(data), ctypes.POINTER(ctypes.c_byte)))
    blob_out = DATA_BLOB()
    if ctypes.windll.crypt32.CryptUnprotectData(ctypes.byref(blob_in), None, None, None, None, 0, ctypes.byref(blob_out)):
        dec = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        ctypes.windll.kernel32.LocalFree(blob_out.pbData)
        return dec
    return None

# Load Paseo local state
local_state_path = r'C:\Users\Seiman\AppData\Roaming\Paseo\Local State'
with open(local_state_path, 'r', encoding='utf-8') as f:
    local_state = json.load(f)

encrypted_key = base64.b64decode(local_state['os_crypt']['encrypted_key'])[5:]
master_key = decrypt_dpapi(encrypted_key)
aesgcm = AESGCM(master_key)

def decrypt_val(val):
    if not val:
        return ''
    if val.startswith(b'v10') or val.startswith(b'v11'):
        nonce = val[3:15]
        ciphertext = val[15:]
        return aesgcm.decrypt(nonce, ciphertext, None).decode('utf-8', errors='ignore')
    else:
        d = decrypt_dpapi(val)
        return d.decode('utf-8', errors='ignore') if d else ''

# Test cookies database
src = r'C:\Users\Seiman\AppData\Roaming\Paseo\Partitions\paseo-browser\Network\Cookies'
dst = 'D:/temp_scraper/paseo_cookies_test.db'
shutil.copy2(src, dst)

conn = sqlite3.connect(dst)
c = conn.cursor()
c.execute("SELECT name, encrypted_value FROM cookies WHERE host_key LIKE '%dracinema%'")
cookies = {}
for name, enc_val in c.fetchall():
    try:
        cookies[name] = decrypt_val(enc_val)
    except Exception as e:
        cookies[name] = f"error: {e}"
conn.close()
os.remove(dst)

print(f"Decrypted {len(cookies)} cookies:")
for k, v in cookies.items():
    print(f"  {k}: {v[:40]}... (len: {len(v)})")

with open('D:/temp_scraper/dracinema_cookies.json', 'w', encoding='utf-8') as f:
    json.dump(cookies, f, indent=2)
print("Saved cookies to D:/temp_scraper/dracinema_cookies.json")
