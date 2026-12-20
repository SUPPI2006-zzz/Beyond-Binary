"""Check credentials in database"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import database_url
from sqlalchemy import create_engine, text

url = database_url()
print(f"Using database URL: {url[:40]}...")
engine = create_engine(url)

with engine.connect() as conn:
    # Check digital_credentials table
    result = conn.execute(text('SELECT id, learner_id, skill_id, public_share_enabled FROM digital_credentials LIMIT 10'))
    print('\nDigital Credentials in database:')
    rows = list(result)
    if not rows:
        print('No credentials found! Database is empty.')
    else:
        for row in rows:
            print(f'{row.id} | Learner: {row.learner_id} | Skill: {row.skill_id} | Public: {row.public_share_enabled}')
