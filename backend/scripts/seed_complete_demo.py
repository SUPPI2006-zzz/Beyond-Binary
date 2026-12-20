"""Complete demo data seed - assessments, evidence, and credentials"""
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta
import secrets
import uuid

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from backend.config import database_url
from backend.models import schema as db
from backend.services.crypto_keys import load_or_init_issuer_key, sign_payload, ALGORITHM_ID, ISSUER_ID
from sqlalchemy import create_engine, select, text

SCHEMA_VERSION = "bb-cred-v1.0"
EVALUATOR_VERSION = "gemini-3.5-flash-lite-v1"
RUBRIC_VERSION = "bb-rubric-v1.0"

def create_assessment_session(conn, learner_id, skill_id, language="en"):
    """Create a completed assessment session"""
    session_id = f"SESS-{secrets.token_hex(8)}"
    now = datetime.now(timezone.utc)
    
    conn.execute(
        db.sessions.insert().values(
            id=session_id,
            learner_id=learner_id,
            language=language,
            target_role_id=None,
            target_skill_id=skill_id,
            mode="skill_deep_dive",
            max_challenges=5,
            status="completed",
            expires_at=now + timedelta(hours=2),
            completed_at=now,
            state_json={"progress": "completed"},
            created_at=now,
        )
    )
    return session_id

def create_assessment_assignment(conn, session_id, skill_id, ordinal, difficulty=0.5):
    """Create an assessment assignment"""
    assignment_id = f"ASGN-{secrets.token_hex(8)}"
    challenge_id = f"CHAL-{secrets.token_hex(6)}"
    
    conn.execute(
        db.assignments.insert().values(
            id=assignment_id,
            session_id=session_id,
            ordinal=ordinal,
            challenge_id=challenge_id,
            source_kind="adaptive",
            skill_id=skill_id,
            challenge_type="coding",
            difficulty=difficulty,
            selection_reason="skill_assessment",
            status="completed",
            created_at=datetime.now(timezone.utc),
        )
    )
    return assignment_id, challenge_id

def create_attempt_with_evidence(conn, session_id, assignment_id, item_id, skill_id, level, language="en"):
    """Create an attempt with feedback and evidence"""
    attempt_id = f"ATT-{secrets.token_hex(8)}"
    now = datetime.now(timezone.utc)
    
    # Create attempt
    conn.execute(
        db.attempts.insert().values(
            id=attempt_id,
            session_id=session_id,
            item_id=item_id,
            assignment_id=assignment_id,
            client_attempt_id=None,
            language=language,
            response="# Demo solution\nprint('Hello, World!')",
            score=0.85,
            created_at=now,
        )
    )
    
    # Create feedback
    feedback_id = f"FB-{secrets.token_hex(8)}"
    rubric = {
        "evaluation_method": "ai_assisted",
        "review_status": "evaluated",
        "correctness": 0.85,
        "code_quality": 0.80,
    }
    conn.execute(
        db.feedback.insert().values(
            id=feedback_id,
            attempt_id=attempt_id,
            rubric=rubric,
            evaluator_version=EVALUATOR_VERSION,
            created_at=now,
        )
    )
    
    # Create demonstrated evidence
    evidence_id = f"EV-{secrets.token_hex(8)}"
    conn.execute(
        db.evidence.insert().values(
            id=evidence_id,
            attempt_id=attempt_id,
            skill_id=skill_id,
            level=level,
            confidence=0.85,
            evidence_count=1,
            explanation=f"Demonstrated {skill_id} at level {level}",
            created_at=now,
        )
    )
    
    return evidence_id

def update_learner_skill_profile(conn, learner_id, skill_id, level, confidence=0.85, evidence_count=3):
    """Update or create learner skill profile"""
    existing = conn.execute(
        select(db.learner_skills.c.id).where(
            db.learner_skills.c.learner_id == learner_id,
            db.learner_skills.c.skill_id == skill_id
        )
    ).scalar_one_or_none()
    
    if existing:
        conn.execute(
            db.learner_skills.update().where(
                db.learner_skills.c.learner_id == learner_id,
                db.learner_skills.c.skill_id == skill_id
            ).values(
                estimated_level=level,
                confidence=confidence,
                evidence_count=evidence_count,
                explanation=f"Confirmed through {evidence_count} assessment attempts"
            )
        )
    else:
        conn.execute(
            db.learner_skills.insert().values(
                id=f"LSP-{uuid.uuid4().hex[:12]}",
                learner_id=learner_id,
                skill_id=skill_id,
                estimated_level=level,
                confidence=confidence,
                evidence_count=evidence_count,
                explanation=f"Confirmed through {evidence_count} assessment attempts",
                created_at=datetime.now(timezone.utc),
            )
        )

def issue_credential_direct(conn, learner_id, skill_id, skill_name, evidence_ids, evidence_digest, 
                           proficiency_level, signing_key, public_share=True):
    """Issue a credential directly"""
    credential_id = f"CRED-{secrets.token_hex(8)}"
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(days=365)
    
    payload = {
        "credential_id": credential_id,
        "schema_version": SCHEMA_VERSION,
        "issuer_id": signing_key.issuer_id,
        "public_key_id": signing_key.key_id,
        "learner_id": learner_id,
        "skill_id": skill_id,
        "skill_name": skill_name,
        "proficiency_level": proficiency_level,
        "evidence_count": len(evidence_ids),
        "evidence_digest": evidence_digest,
        "evidence_ids": evidence_ids,
        "assessment_version": EVALUATOR_VERSION,
        "rubric_version": RUBRIC_VERSION,
        "issued_at": now.isoformat(),
        "expires_at": expires_at.isoformat(),
        "algorithm": ALGORITHM_ID,
    }
    
    signature = sign_payload(payload, signing_key)
    
    conn.execute(
        db.credentials.insert().values(
            id=credential_id,
            learner_id=learner_id,
            skill_id=skill_id,
            evidence_id=evidence_ids[0],
            evidence_digest=evidence_digest,
            proficiency_level=proficiency_level,
            schema_version=SCHEMA_VERSION,
            public_key_id=signing_key.key_id,
            signed_payload=payload,
            signature=signature,
            issued_at=now,
            expires_at=expires_at,
            public_share_enabled=public_share,
            created_at=now,
        )
    )
    
    # Register verification record
    conn.execute(
        db.verification.insert().values(
            id=f"CV-{uuid.uuid4().hex[:12]}",
            credential_id=credential_id,
            public_key_id=signing_key.key_id,
            revoked=False,
            revoked_at=None,
            revocation_reason=None,
            created_at=now,
        )
    )
    
    return credential_id

def main():
    url = database_url()
    engine = create_engine(url)
    signing_key = load_or_init_issuer_key()
    
    # Ensure issuer key is registered
    with engine.begin() as conn:
        existing = conn.execute(
            select(db.issuer_keys.c.id).where(db.issuer_keys.c.id == signing_key.key_id)
        ).scalar_one_or_none()
        if existing is None:
            conn.execute(
                db.issuer_keys.insert().values(
                    id=signing_key.key_id,
                    issuer_id=signing_key.issuer_id,
                    algorithm=ALGORITHM_ID,
                    public_key_pem=signing_key.public_key_pem,
                    status="active",
                    created_at=datetime.now(timezone.utc),
                )
            )
            print(f"✓ Registered issuer key {signing_key.key_id}")
    
    with engine.begin() as conn:
        # Get mock learners and skills
        learners = list(conn.execute(
            select(db.learners.c.id).where(db.learners.c.is_mock == True).limit(5)
        ).scalars())
        
        skills_data = list(conn.execute(
            select(db.skills.c.id, db.skills.c.name).limit(10)
        ).mappings())
        
        if not learners:
            print("ERROR: No mock learners found!")
            return 1
        if not skills_data:
            print("ERROR: No skills found!")
            return 1
        
        print(f"\nFound {len(learners)} learners and {len(skills_data)} skills")
        
        # Create demo data for first 3 learners
        created_credentials = []
        for i, learner_id in enumerate(learners[:3]):
            print(f"\n=== Creating demo data for {learner_id} ===")
            
            # Create assessments and credentials for 2-3 skills per learner
            for j, skill_data in enumerate(skills_data[:3]):
                skill_id = skill_data['id']
                skill_name = skill_data['name']
                proficiency_level = min(2 + j, 4)  # Levels 2, 3, 4
                
                print(f"  Creating assessment session for {skill_id} ({skill_name})...")
                
                # Create assessment session
                session_id = create_assessment_session(conn, learner_id, skill_id)
                
                # Create 3 attempts with evidence
                evidence_ids = []
                for k in range(3):
                    assignment_id, item_id = create_assessment_assignment(
                        conn, session_id, skill_id, ordinal=k+1, difficulty=0.5 + k*0.15
                    )
                    evidence_id = create_attempt_with_evidence(
                        conn, session_id, assignment_id, item_id, skill_id, 
                        level=min(proficiency_level, 2 + k)
                    )
                    evidence_ids.append(evidence_id)
                
                # Update learner skill profile
                update_learner_skill_profile(conn, learner_id, skill_id, proficiency_level, evidence_count=3)
                
                # Create evidence digest
                evidence_digest = secrets.token_hex(32)
                
                # Issue credential
                credential_id = issue_credential_direct(
                    conn, learner_id, skill_id, skill_name, evidence_ids, 
                    evidence_digest, proficiency_level, signing_key, public_share=True
                )
                
                created_credentials.append({
                    'credential_id': credential_id,
                    'learner_id': learner_id,
                    'skill_id': skill_id,
                    'skill_name': skill_name,
                    'level': proficiency_level
                })
                
                print(f"  ✓ Created credential {credential_id}")
        
        print(f"\n{'='*60}")
        print(f"Successfully created {len(created_credentials)} credentials:")
        print(f"{'='*60}")
        for cred in created_credentials:
            print(f"  {cred['credential_id']} | {cred['learner_id']} | {cred['skill_name']} (L{cred['level']})")
        
        # Show first credential for demo
        if created_credentials:
            first_cred = created_credentials[0]
            print(f"\n{'='*60}")
            print(f"Demo verification URL:")
            print(f"  http://localhost:5173/verify/{first_cred['credential_id']}")
            print(f"{'='*60}")
        
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
