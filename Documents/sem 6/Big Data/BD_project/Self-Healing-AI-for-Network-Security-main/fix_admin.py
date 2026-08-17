"""
fix_admin.py
============
Resets the admin password hash and ensures login works by email OR username.
Run once: py fix_admin.py
"""
import sys
sys.path.insert(0, '.')

from backend.core.security import hash_password, verify_password
from pymongo import MongoClient

client = MongoClient('mongodb://localhost:27017')
db = client['cyberdefense']

# Generate correct hash
new_hash = hash_password('Admin@123')
print(f"New hash generated: {new_hash[:30]}...")
print(f"Verify test: {verify_password('Admin@123', new_hash)}")

# Update admin user
db['users'].update_one(
    {'username': 'admin'},
    {'$set': {'hashed_password': new_hash, 'email': 'admin@cyberdefense.local'}},
    upsert=False
)

# Also insert a user with the email as username for convenience
existing = db['users'].find_one({'username': 'glcharan04@gmail.com'})
if not existing:
    db['users'].insert_one({
        'username':        'glcharan04@gmail.com',
        'email':           'glcharan04@gmail.com',
        'hashed_password': new_hash,
        'role':            'admin',
        'is_active':       True,
    })
    print("Created alias user: glcharan04@gmail.com / Admin@123")

# Verify
user = db['users'].find_one({'username': 'admin'})
print(f"\nAdmin user in DB:")
print(f"  username: {user['username']}")
print(f"  role:     {user['role']}")
print(f"  verify:   {verify_password('Admin@123', user['hashed_password'])}")

client.close()
print("\nDone! Login with: admin / Admin@123")
