"""Create demo digital credentials for testing verification"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import database_url
from backend.models import schema as db
from backend.services.credential_service import issue_credential
from backend.services.crypto_keys import load_or_init_issuer_key
from sqlalchemy import create_engine, select

def main():
    url = database_url()
    engine = create_engine(url)
    
    signing_key = load_or_init_issuer_key()
    
    with engine.begin() as conn:
        # Check if learners exist
        learners = conn.execute(select(db.learners.c.id).where(db.learners.c.is_mock == True).limit(5)).fetchall()
        if not learners:
            print("ERROR: No mock learners found in database!")
            return 1
            
        # Check if skills exist
        skills = conn.execute(select(db.skills.c.id).limit(10)).fetchall()
        if not skills:
            print("ERROR: No skills found in database!")
            return 1
        
        print(f"Found {len(learners)} mock learners and {len(skills)} skills")
        
        # Create demo credentials for first 3 learners
        created_count = 0
        for learner_row in learners[:3]:
            learner_id = learner_row[0]
            # Create credentials for first 2-3 skills
            for skill_row in skills[:3]:
                skill_id = skill_row[0]
                try:
                    cred, created = issue_credential(
                        conn,
                        learner_id=learner_id,
                        skill_id=skill_id,
                        signing_key=signing_key,
                        expires_in_days=365,
                        public_share_enabled=True
                    )
                    if created:
                        print(f"✓ Created credential {cred['credential_id']} for {learner_id} / {skill_id}")
                        created_count += 1
                    else:
                        print(f"- Credential already exists for {learner_id} / {skill_id}")
                except ValueError as e:
                    print(f"✗ Failed to create credential for {learner_id} / {skill_id}: {e}")
        
        print(f"\nTotal created: {created_count} credentials")
        
        # List all credentials
        all_creds = conn.execute(select(db.credentials.c.id, db.credentials.c.learner_id, db.credentials.c.skill_id)).fetchall()
        print(f"\nAll credentials in database ({len(all_creds)}):")
        for cred in all_creds[:10]:
            print(f"  {cred[0]} | Learner: {cred[1]} | Skill: {cred[2]}")
    
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
