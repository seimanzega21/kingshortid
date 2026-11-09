import glob, sqlite3, os, shutil

partitions = glob.glob(os.path.expanduser('~') + '/AppData/Roaming/Paseo/**/Cookies', recursive=True)
print(f'Found {len(partitions)} cookies files')

for cf in partitions:
    tmp = 'D:/temp_scraper/tmp_chk.db'
    try:
        shutil.copy2(cf, tmp)
        conn = sqlite3.connect(tmp)
        c = conn.cursor()
        c.execute("SELECT host_key, name FROM cookies WHERE host_key LIKE '%dracinema%'")
        rows = c.fetchall()
        if rows:
            print(f'Match in {cf}: {rows}')
        conn.close()
    except Exception as e:
        pass
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
