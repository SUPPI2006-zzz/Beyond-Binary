"""Idempotent seed script for 6 fictional organizations, 6 recruiters, and 12 job postings."""
from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.engine import Engine

from backend.models import schema as db

ORGANIZATIONS = (
    ("ORG01", "Kaveri Cloud Labs", "Software", "Hubballi", "Fictional demo cloud & Python engineering studio."),
    ("ORG02", "Hubballi Retail Analytics", "Analytics", "Hubballi", "Fictional demo retail data analytics firm."),
    ("ORG03", "Sahyadri QA Works", "Quality Engineering", "Bengaluru", "Fictional demo software testing consultancy."),
    ("ORG04", "Deccan NetSupport", "IT Services", "Dharwad", "Fictional demo enterprise IT support provider."),
    ("ORG05", "Tungabhadra Web Studio", "Web Development", "Remote", "Fictional demo web development agency."),
    ("ORG06", "Malnad FinTech Services", "FinTech", "Bengaluru", "Fictional demo digital payments support company."),
)

RECRUITERS = (
    ("REC01", "USR-REC01", "ORG01", "Kaveri Cloud Labs", "Priya (Demo Recruiter)"),
    ("REC02", "USR-REC02", "ORG02", "Hubballi Retail Analytics", "Arjun (Demo Recruiter)"),
    ("REC03", "USR-REC03", "ORG03", "Sahyadri QA Works", "Meera (Demo Recruiter)"),
    ("REC04", "USR-REC04", "ORG04", "Deccan NetSupport", "Vikram (Demo Recruiter)"),
    ("REC05", "USR-REC05", "ORG05", "Tungabhadra Web Studio", "Ananya (Demo Recruiter)"),
    ("REC06", "USR-REC06", "ORG06", "Malnad FinTech Services", "Karthik (Demo Recruiter)"),
)

# 12 fictional job postings spanning all 8 organizer job roles (J01..J08)
JOB_POSTINGS = (
    (
        "JOB01", "REC01", "ORG01", "J01", "Junior Software Developer (Python)",
        "Fictional demo role: write clean Python, use Git, query SQL databases, and debug issues.",
        "full_time", "hybrid", "Hubballi", "Fresher welcome (0-1 years)", 320000, 480000, "INR", "year", "active",
        [("S01", 2, "required"), ("S04", 2, "required"), ("S05", 2, "required"), ("S07", 2, "preferred"), ("S09", 1, "preferred")],
    ),
    (
        "JOB02", "REC01", "ORG01", "J08", "Backend Trainee (APIs & SQL)",
        "Fictional demo role: build REST APIs with Python and SQL databases.",
        "full_time", "remote", "Remote", "Fresher / Trainee", 300000, 450000, "INR", "year", "active",
        [("S01", 2, "required"), ("S05", 2, "required"), ("S08", 2, "required"), ("S28", 2, "required"), ("S09", 1, "preferred")],
    ),
    (
        "JOB03", "REC02", "ORG02", "J03", "Junior Data Analyst",
        "Fictional demo role: prepare weekly sales reports with Excel, SQL, and statistics.",
        "full_time", "hybrid", "Hubballi", "0-1 years", 280000, 420000, "INR", "year", "active",
        [("S05", 2, "required"), ("S10", 2, "required"), ("S11", 2, "required"), ("S17", 2, "preferred"), ("S14", 1, "preferred")],
    ),
    (
        "JOB04", "REC02", "ORG02", "J07", "Business Analyst (Trainee)",
        "Fictional demo role: gather client requirements and map workflows clearly.",
        "full_time", "onsite", "Hubballi", "Fresher welcome", 260000, 400000, "INR", "year", "active",
        [("S26", 2, "required"), ("S27", 2, "required"), ("S16", 2, "required"), ("S10", 1, "preferred")],
    ),
    (
        "JOB05", "REC03", "ORG03", "J04", "QA Tester (Manual & API)",
        "Fictional demo role: design test cases, spot regressions, and write clear bug reports.",
        "full_time", "hybrid", "Bengaluru", "0-2 years", 300000, 460000, "INR", "year", "active",
        [("S09", 2, "required"), ("S30", 2, "required"), ("S31", 2, "required"), ("S16", 2, "preferred"), ("S08", 1, "preferred")],
    ),
    (
        "JOB06", "REC03", "ORG03", "J04", "Junior Automation QA",
        "Fictional demo role: automate Python test checks and validate API responses.",
        "full_time", "remote", "Remote", "0-2 years", 360000, 520000, "INR", "year", "active",
        [("S01", 2, "required"), ("S09", 2, "required"), ("S30", 2, "required"), ("S04", 1, "preferred")],
    ),
    (
        "JOB07", "REC04", "ORG04", "J05", "IT Support Executive",
        "Fictional demo role: troubleshoot laptops, networks, and Linux basics for a 100-person office.",
        "full_time", "onsite", "Dharwad", "0-2 years", 240000, 360000, "INR", "year", "active",
        [("S20", 2, "required"), ("S21", 2, "required"), ("S23", 2, "required"), ("S24", 2, "preferred")],
    ),
    (
        "JOB08", "REC04", "ORG04", "J06", "Technical Customer Support Associate",
        "Fictional demo role: support software customers in English and Kannada via chat/email.",
        "full_time", "hybrid", "Hubballi", "Fresher welcome", 240000, 380000, "INR", "year", "active",
        [("S16", 2, "required"), ("S24", 2, "required"), ("S25", 1, "required"), ("S23", 1, "preferred")],
    ),
    (
        "JOB09", "REC05", "ORG05", "J02", "Web Developer (Trainee)",
        "Fictional demo role: build responsive websites with HTML, CSS, and JavaScript.",
        "internship", "remote", "Remote", "Portfolio of 2 small sites preferred", 180000, 300000, "INR", "year", "active",
        [("S02", 2, "required"), ("S03", 2, "required"), ("S29", 2, "required"), ("S04", 1, "preferred")],
    ),
    (
        "JOB10", "REC05", "ORG05", "J02", "Frontend Developer Trainee",
        "Fictional demo role: craft accessible UI components for mobile-first sites.",
        "full_time", "remote", "Remote", "0-1 years", 280000, 420000, "INR", "year", "active",
        [("S02", 2, "required"), ("S03", 2, "required"), ("S29", 2, "required"), ("S08", 1, "preferred")],
    ),
    (
        "JOB11", "REC06", "ORG06", "J08", "Junior Backend Engineer",
        "Fictional demo role: build reliable JSON APIs and SQL queries for fintech tools.",
        "full_time", "hybrid", "Bengaluru", "0-2 years", 400000, 600000, "INR", "year", "active",
        [("S01", 2, "required"), ("S05", 2, "required"), ("S08", 2, "required"), ("S04", 2, "preferred"), ("S09", 1, "preferred")],
    ),
    (
        "JOB12", "REC06", "ORG06", "J03", "Payments Data Analyst (Junior)",
        "Fictional demo role: track daily settlement reports using SQL, Excel, and Python.",
        "full_time", "hybrid", "Bengaluru", "0-1 years", 350000, 500000, "INR", "year", "active",
        [("S05", 2, "required"), ("S10", 2, "required"), ("S01", 1, "preferred"), ("S13", 1, "preferred")],
    ),
)


def seed_recruitment(engine: Engine) -> dict[str, int]:
    """Idempotently seed fictional organizations, recruiters, and job postings."""
    inserted = {"organizations": 0, "recruiters": 0, "job_postings": 0}
    with engine.begin() as conn:
        for oid, name, ind, loc, desc in ORGANIZATIONS:
            if conn.execute(select(db.organizations.c.id).where(db.organizations.c.id == oid)).scalar_one_or_none() is None:
                conn.execute(
                    db.organizations.insert().values(
                        id=oid, name=name, industry=ind, location=loc, description=desc, is_fictional_demo=True
                    )
                )
                inserted["organizations"] += 1

        for rid, uid, oid, org_name, disp in RECRUITERS:
            if conn.execute(select(db.users.c.id).where(db.users.c.id == uid)).scalar_one_or_none() is None:
                conn.execute(
                    db.users.insert().values(id=uid, login=f"{rid.lower()}@demo.invalid", password_hash="mock-no-login")
                )
            if conn.execute(select(db.recruiters.c.id).where(db.recruiters.c.id == rid)).scalar_one_or_none() is None:
                conn.execute(
                    db.recruiters.insert().values(
                        id=rid, user_id=uid, org_id=oid, organization=org_name, display_name=disp, is_mock=True
                    )
                )
                inserted["recruiters"] += 1

        for (jid, rid, oid, role_id, title, desc, emp, mode, loc, exp, smin, smax, cur, per, status, reqs) in JOB_POSTINGS:
            if conn.execute(select(db.postings.c.id).where(db.postings.c.id == jid)).scalar_one_or_none() is None:
                conn.execute(
                    db.postings.insert().values(
                        id=jid, recruiter_id=rid, org_id=oid, role_id=role_id, title=title,
                        description=desc, employment_type=emp, work_mode=mode, location=loc,
                        experience_note=exp, salary_min=smin, salary_max=smax, currency=cur,
                        salary_period=per, status=status, is_fictional_demo=True,
                    )
                )
                for sk_id, min_lvl, rtype in reqs:
                    conn.execute(
                        db.posting_skills.insert().values(
                            id=f"PR-{jid}-{sk_id}", posting_id=jid, skill_id=sk_id,
                            min_level=min_lvl, requirement_type=rtype,
                        )
                    )
                inserted["job_postings"] += 1

    return inserted


if __name__ == "__main__":
    from backend.app import create_app
    app = create_app()
    print("Seeded:", seed_recruitment(app.extensions["database"]))
    app.extensions["database"].dispose()
