"""Check for specific credential"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import database_url
from sqlalchemy import create_engine, text

url = database_url()
engine = create_engine(url)

with engine.connect() as conn:
    result = conn.execute(text("SELECT id, learner_id, skill_id, public_share_enabled FROM digital_credentials WHERE id = 'CRED-2c8eca0a6f0de8a4'"))
    row = result.fetchone()
    if row:
        print(f'Found: {row.id} | Learner: {row.learner_id} | Skill: {row.skill_id} | Public: {row.public_share_enabled}')
    else:
        print('NOT FOUND - Credential does not exist in database')
        print('\nChecking all credentials:')
        all_creds = conn.execute(text("SELECT id FROM digital_credentials LIMIT 5"))
        rows = list(all_creds)
        if rows:
            for r in rows:
                print(f'  - {r.id}')
        else:
            print('  No credentials in database at all!')
