import urllib.request, urllib.parse, json, sys
sys.path.insert(0, '.')

# Login
data  = urllib.parse.urlencode({'username':'admin','password':'Admin@123'}).encode()
req   = urllib.request.Request('http://localhost:8000/api/auth/login', data=data)
token = json.loads(urllib.request.urlopen(req).read())['access_token']
hdrs  = {'Authorization': f'Bearer {token}'}

# Stats
req2  = urllib.request.Request('http://localhost:8000/api/dashboard/stats', headers=hdrs)
stats = json.loads(urllib.request.urlopen(req2).read())

print("=== LIVE DASHBOARD DATA ===")
print(f"  Total Packets   : {stats['total_packets']:,}")
print(f"  Attacks Detected: {stats['total_attacks']:,}")
print(f"  Active Alerts   : {stats['total_alerts']:,}")
print(f"  Blocked IPs     : {stats['blocked_ips']:,}")
print(f"  Healing Actions : {stats['healing_actions']:,}")
print(f"  Zero-Day Anomaly: {stats['anomalies']:,}")
print(f"  Attack Rate     : {stats['attack_rate']}%")
print()
print("  Attack Types:")
for a in stats.get('attack_types', []):
    bar = '#' * min(a['count'] // 200, 25)
    print(f"    {a['label']:<20} {a['count']:>7,}  {bar}")
