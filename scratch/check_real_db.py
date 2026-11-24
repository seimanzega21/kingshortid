import paramiko

ssh = paramiko.SSHClient()
ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
ssh.connect('141.11.160.187', username='root', password='Surya123!', timeout=10)

def query(q):
    _, stdout, stderr = ssh.exec_command(f'docker exec supabase-db-og8gwooogk480gcws0o84ssc psql -U supabase_admin -d postgres -t -c "{q}"')
    return stdout.read().decode().strip()

print("Drama in postgres:")
print(query("SELECT id, title, total_episodes, is_active, status, cover FROM dramas WHERE title ILIKE '%Salah Buang%';"))

print("\nEpisodes in postgres:")
print(query("SELECT episode_number, title, is_active, is_vip, video_url, video_url_540p FROM episodes WHERE drama_id IN (SELECT id FROM dramas WHERE title ILIKE '%Salah Buang%') ORDER BY episode_number;"))

ssh.close()
