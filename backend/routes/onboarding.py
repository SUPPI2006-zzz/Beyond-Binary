"""Intelligent learner onboarding catalog, Neon persistence, curated roles & AI career discovery."""
from __future__ import annotations

import json
import os
import re
import urllib.request
from datetime import datetime, timezone
from typing import Any

from flask import Blueprint, current_app, request
from sqlalchemy import select, text

from backend.models import schema as db
from backend.middleware.auth import verify_bearer_token
from werkzeug.exceptions import BadRequest, Forbidden, Unauthorized

onboarding_api = Blueprint("onboarding", __name__, url_prefix="/api/onboarding")
_LEARNER_RE = re.compile(r"^L[0-9]{3}$")

LEARNER_PROFILES: list[dict[str, str]] = [
    {"id": "beginner", "label": "Complete Beginner", "description": "Starting fresh with zero prior coding or tech experience."},
    {"id": "school_student", "label": "School Student", "description": "Exploring digital literacy, logic, and future career options."},
    {"id": "college_student", "label": "College Student", "description": "Building real skills for internships, projects, and placements."},
    {"id": "self_taught", "label": "Self-Taught Learner", "description": "Learning independently and ready to prove your abilities."},
    {"id": "fresher", "label": "Fresher", "description": "Recent graduate looking to stand out with verified skills."},
    {"id": "job_seeker", "label": "Job Seeker", "description": "Preparing applications, resumes, and interviews for roles."},
    {"id": "working_professional", "label": "Working Professional", "description": "Upskilling to advance in your current career track."},
    {"id": "career_switcher", "label": "Career Switcher", "description": "Transitioning into a new technology or data domain."},
]

LEARNING_GOALS: list[dict[str, str]] = [
    {"id": "explore", "label": "Explore career options"},
    {"id": "learn_from_scratch", "label": "Learn programming from scratch"},
    {"id": "new_skill", "label": "Learn a new skill"},
    {"id": "strengths_weaknesses", "label": "Discover strengths and weaknesses"},
    {"id": "build_projects", "label": "Build practical projects"},
    {"id": "internships", "label": "Prepare for internships"},
    {"id": "campus_placements", "label": "Prepare for campus placements"},
    {"id": "resume_ats", "label": "Improve resume and ATS compatibility"},
    {"id": "interviews", "label": "Prepare for interviews"},
    {"id": "job_ready", "label": "Become job-ready"},
    {"id": "credentials", "label": "Earn verified credentials"},
    {"id": "upskill", "label": "Upskill in my current profession"},
    {"id": "switch_careers", "label": "Switch careers"},
    {"id": "guide_me", "label": "I'm not sure — Guide me"},
]

LEARNING_PATHS: list[dict[str, Any]] = [
    {"id": "PATH-01", "title": "Computer Fundamentals", "category": "Foundations", "skills": ["S01", "S16"], "level": "beginner"},
    {"id": "PATH-02", "title": "Programming Fundamentals", "category": "Foundations", "skills": ["S01", "S02"], "level": "beginner"},
    {"id": "PATH-03", "title": "Python for Beginners", "category": "Programming", "skills": ["S01", "S04"], "level": "beginner"},
    {"id": "PATH-04", "title": "Web Development Fundamentals", "category": "Web", "skills": ["S02", "S03"], "level": "beginner"},
    {"id": "PATH-05", "title": "Data Structures and Algorithms", "category": "CS Core", "skills": ["S01", "S06"], "level": "intermediate"},
    {"id": "PATH-06", "title": "AI and Machine Learning Foundations", "category": "AI & Data", "skills": ["S01", "S05"], "level": "intermediate"},
    {"id": "PATH-07", "title": "Data Analysis Foundations", "category": "AI & Data", "skills": ["S05", "S10"], "level": "beginner"},
    {"id": "PATH-08", "title": "Digital Literacy", "category": "Foundations", "skills": ["S10"], "level": "beginner"},
    {"id": "PATH-09", "title": "Communication Skills", "category": "Career", "skills": ["S16", "S17"], "level": "beginner"},
    {"id": "PATH-10", "title": "Logical Thinking and Problem Solving", "category": "Foundations", "skills": ["S01", "S06"], "level": "beginner"},
    {"id": "PATH-11", "title": "Career Discovery", "category": "Exploration", "skills": ["S01", "S02", "S05"], "level": "beginner"},
    {"id": "PATH-12", "title": "Internship Preparation", "category": "Career", "skills": ["S01", "S04", "S05"], "level": "intermediate"},
    {"id": "PATH-13", "title": "Placement Preparation", "category": "Career", "skills": ["S01", "S05", "S06"], "level": "intermediate"},
]

CURATED_ROLES: list[dict[str, Any]] = [
    {"id": "CR01", "title": "Full Stack Developer", "category": "Engineering", "skills": ["S01", "S02", "S03", "S05"], "starter": "Web Development Fundamentals"},
    {"id": "CR02", "title": "Python Developer", "category": "Engineering", "skills": ["S01", "S04", "S05"], "starter": "Python for Beginners"},
    {"id": "CR03", "title": "Java Developer", "category": "Engineering", "skills": ["S01", "S04", "S06"], "starter": "Programming Fundamentals"},
    {"id": "CR04", "title": "Mobile App Developer", "category": "Engineering", "skills": ["S02", "S03", "S04"], "starter": "Web Development Fundamentals"},
    {"id": "CR05", "title": "AI Engineer", "category": "AI & Data", "skills": ["S01", "S05", "S06"], "starter": "AI and Machine Learning Foundations"},
    {"id": "CR06", "title": "Generative AI Developer", "category": "AI & Data", "skills": ["S01", "S02", "S05"], "starter": "Python for Beginners"},
    {"id": "CR07", "title": "Data Scientist", "category": "AI & Data", "skills": ["S01", "S05", "S10"], "starter": "Data Analysis Foundations"},
    {"id": "CR08", "title": "Data Engineer", "category": "AI & Data", "skills": ["S01", "S05", "S04"], "starter": "Data Analysis Foundations"},
    {"id": "CR09", "title": "Cloud Engineer", "category": "Infrastructure", "skills": ["S01", "S04"], "starter": "Computer Fundamentals"},
    {"id": "CR10", "title": "DevOps Engineer", "category": "Infrastructure", "skills": ["S01", "S04"], "starter": "Computer Fundamentals"},
    {"id": "CR11", "title": "Cybersecurity Analyst", "category": "Security", "skills": ["S01", "S04"], "starter": "Computer Fundamentals"},
    {"id": "CR12", "title": "Software Tester", "category": "Quality", "skills": ["S01", "S02", "S04"], "starter": "Programming Fundamentals"},
    {"id": "CR13", "title": "UI/UX Designer", "category": "Design", "skills": ["S03", "S16"], "starter": "Web Development Fundamentals"},
    {"id": "CR14", "title": "Product Designer", "category": "Design", "skills": ["S03", "S16", "S17"], "starter": "Communication Skills"},
    {"id": "CR15", "title": "Product Manager", "category": "Product", "skills": ["S10", "S16", "S17"], "starter": "Career Discovery"},
    {"id": "CR16", "title": "Business Intelligence Analyst", "category": "AI & Data", "skills": ["S05", "S10"], "starter": "Data Analysis Foundations"},
    {"id": "CR17", "title": "Database Administrator", "category": "Infrastructure", "skills": ["S05", "S04"], "starter": "Data Analysis Foundations"},
    {"id": "CR18", "title": "Network Engineer", "category": "Infrastructure", "skills": ["S04"], "starter": "Computer Fundamentals"},
    {"id": "CR19", "title": "Technical Support Engineer", "category": "Operations", "skills": ["S04", "S16"], "starter": "Computer Fundamentals"},
    {"id": "CR20", "title": "Digital Marketing Specialist", "category": "Growth", "skills": ["S10", "S16"], "starter": "Digital Literacy"},
    {"id": "CR21", "title": "Technical Writer", "category": "Content", "skills": ["S03", "S16", "S17"], "starter": "Communication Skills"},
]


def _ensure_onboarding_table(conn) -> None:
    conn.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS onboarding_preferences (
                learner_id VARCHAR(64) PRIMARY KEY,
                payload_json TEXT NOT NULL,
                updated_at VARCHAR(64) NOT NULL
            )
            """
        )
    )


def _deterministic_recommendations(profile: str, goals: set[str], experience: str, interest: str) -> list[dict[str, Any]]:
    recs: list[dict[str, Any]] = []
    if profile in {"beginner", "school_student"} or experience == "none" or "learn_from_scratch" in goals:
        recs.append({
            "id": "PATH-03",
            "title": "Python for Beginners",
            "type": "learning_path",
            "reason": "Starts gently with practical fundamentals before choosing a specialized job role.",
            "next_url": "/assessment?skill_id=S01",
        })
    if "data" in interest or "ai" in interest or "analytics" in interest:
        recs.append({
            "id": "CR07",
            "title": "Data Scientist / Data Analysis Foundations",
            "type": "career_path",
            "reason": "Matches your stated interest in data and AI; starts with SQL and Python basics.",
            "next_url": "/roadmap?skill_id=S05",
        })
    if "web" in interest or "design" in interest or "frontend" in interest:
        recs.append({
            "id": "CR01",
            "title": "Full Stack Developer",
            "type": "career_path",
            "reason": "Matches your interest in building visible web products using HTML/CSS and JavaScript.",
            "next_url": "/roadmap?skill_id=S02",
        })
    if "campus_placements" in goals or "internships" in goals:
        recs.append({
            "id": "PATH-13",
            "title": "Placement Preparation",
            "type": "learning_path",
            "reason": "Focuses directly on coding, debugging, and core problem solving for placements.",
            "next_url": "/assessment?skill_id=S01",
        })
    for fallback in [
        {
            "id": "PATH-11",
            "title": "Career Discovery",
            "type": "learning_path",
            "reason": "Explore short beginner challenges across programming, web, and data without locking into one job.",
            "next_url": "/assessment",
        },
        {
            "id": "PATH-04",
            "title": "Web Development Fundamentals",
            "type": "learning_path",
            "reason": "Fast visual feedback loop ideal for building your first practical projects.",
            "next_url": "/roadmap?skill_id=S03",
        },
        {
            "id": "PATH-07",
            "title": "Data Analysis Foundations",
            "type": "learning_path",
            "reason": "Strong entry point for both technical and business-focused careers.",
            "next_url": "/roadmap?skill_id=S05",
        },
    ]:
        if all(r["id"] != fallback["id"] for r in recs) and len(recs) < 3:
            recs.append(fallback)
    return recs[:3]


def _gemini_recommendations(profile: str, goals: list[str], experience: str, interest: str, language: str) -> list[dict[str, Any]] | None:
    api_key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None
    model = os.environ.get("GEMINI_GENERATION_MODEL", "gemini-3.5-flash-lite").strip()
    prompt = (
        "You are Beyond Binary's career coach. Recommend exactly 3 beginner-friendly starting paths or roles "
        "using ONLY titles from the provided lists. Never award skills or scores. Return strict JSON: "
        '{"recommendations":[{"id":"...","title":"...","type":"learning_path|career_path","reason":"...","next_url":"/assessment|/roadmap"}]}. '
        f"Learner profile: {profile}, experience: {experience}, goals: {goals}, interests: {interest}, language: {language}. "
        f"Available paths: {[p['title'] for p in LEARNING_PATHS]}. "
        f"Available curated roles: {[r['title'] for r in CURATED_ROLES]}."
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
    body = json.dumps({
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"responseMimeType": "application/json", "temperature": 0.25},
    }).encode("utf-8")
    req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=10) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
            txt = parsed["candidates"][0]["content"]["parts"][0]["text"]
            data = json.loads(txt)
            items = data.get("recommendations")
            if isinstance(items, list) and len(items) > 0:
                cleaned = []
                for idx, it in enumerate(items[:3]):
                    cleaned.append({
                        "id": str(it.get("id") or f"AI-{idx + 1}")[:24],
                        "title": str(it.get("title") or "Career Discovery")[:120],
                        "type": "career_path" if it.get("type") == "career_path" else "learning_path",
                        "reason": str(it.get("reason") or "Recommended based on your goals and interests.")[:280],
                        "next_url": "/roadmap" if "/roadmap" in str(it.get("next_url", "")) else "/assessment",
                    })
                return cleaned
    except Exception:
        return None
    return None


@onboarding_api.get("/catalog")
def get_onboarding_catalog():
    engine = current_app.extensions["database"]
    with engine.connect() as conn:
        organizer_roles = [
            {"id": r["id"], "title": r["title"], "description": r["description"], "source": "organizer"}
            for r in conn.execute(select(db.roles.c.id, db.roles.c.title, db.roles.c.description).order_by(db.roles.c.id)).mappings()
        ]
    return {
        "data": {
            "learner_profiles": LEARNER_PROFILES,
            "learning_goals": LEARNING_GOALS,
            "learning_paths": LEARNING_PATHS,
            "organizer_roles": organizer_roles,
            "curated_roles": [{**r, "source": "platform_curated"} for r in CURATED_ROLES],
            "counts": {
                "profiles": len(LEARNER_PROFILES),
                "goals": len(LEARNING_GOALS),
                "learning_paths": len(LEARNING_PATHS),
                "organizer_roles": len(organizer_roles),
                "curated_roles": len(CURATED_ROLES),
                "total_roles": len(organizer_roles) + len(CURATED_ROLES),
            },
        }
    }


@onboarding_api.post("/recommend")
def recommend_paths():
    payload = request.get_json(silent=True) or {}
    profile = str(payload.get("profile_id", "beginner")).strip()
    goals_list = [str(g).strip() for g in (payload.get("goals") or [])]
    interest = str(payload.get("interest", "")).strip()
    experience = str(payload.get("experience_level", "none")).strip().lower()
    language = "kn" if str(payload.get("language", "en")) == "kn" else "en"

    ai_recs = _gemini_recommendations(profile, goals_list, experience, interest, language)
    if ai_recs:
        method = "live_gemini_career_discovery"
        recs = ai_recs
    else:
        method = "deterministic_interest_discovery"
        recs = _deterministic_recommendations(profile, set(goals_list), experience, interest.lower())

    return {
        "data": {
            "recommendations": recs,
            "method": method,
            "note": "Interest selections never award verified skills or proficiency levels.",
        }
    }


def _authorize_preferences_access(conn, learner_id: str) -> str:
    """
    Strictly enforce ownership on onboarding preferences:
    - If a Bearer token is supplied (or in production), verify JWT and bind ownership
      exclusively to the verified subject (rejecting cross-learner URL tampering with 403).
    - In development demo mode without a Bearer token, only permit explicitly flagged
      synthetic mock learner records (is_mock = true).
    """
    auth_header = request.headers.get("Authorization", "")
    is_prod = os.environ.get("BEYOND_BINARY_ENV", "development").strip().lower() == "production"

    if auth_header.startswith("Bearer ") or is_prod:
        if not auth_header.startswith("Bearer "):
            raise Unauthorized("Authentication required.")
        claims = verify_bearer_token(auth_header[7:].strip())
        sub = claims["sub"]
        if learner_id not in {sub, "me"}:
            raise Forbidden("Cannot access or modify another learner's onboarding preferences.")
        return sub

    if not _LEARNER_RE.fullmatch(learner_id):
        raise BadRequest("Invalid learner_id format.")
    row = conn.execute(
        select(db.learners.c.is_mock).where(db.learners.c.id == learner_id)
    ).mappings().one_or_none()
    if row is None or not row["is_mock"]:
        raise Forbidden("Unauthenticated access is restricted to synthetic demo learners only.")
    return learner_id


@onboarding_api.get("/preferences/<learner_id>")
def get_preferences(learner_id: str):
    engine = current_app.extensions["database"]
    with engine.begin() as conn:
        owner_id = _authorize_preferences_access(conn, learner_id)
        _ensure_onboarding_table(conn)
        row = conn.execute(
            text("SELECT payload_json, updated_at FROM onboarding_preferences WHERE learner_id = :lid"),
            {"lid": owner_id},
        ).mappings().one_or_none()
    if not row:
        return {"data": None}
    return {"data": {**json.loads(row["payload_json"]), "learner_id": owner_id, "updated_at": row["updated_at"]}}


@onboarding_api.put("/preferences/<learner_id>")
def save_preferences(learner_id: str):
    payload = request.get_json(silent=True) or {}
    clean = {
        "profile_id": str(payload.get("profile_id", "beginner"))[:40],
        "goals": [str(g)[:40] for g in (payload.get("goals") or [])][:14],
        "experience_level": str(payload.get("experience_level", "none"))[:30],
        "language": "kn" if payload.get("language") == "kn" else "en",
        "weekly_hours": max(1, min(40, int(payload.get("weekly_hours", 6)))),
        "interest": str(payload.get("interest", ""))[:200],
    }
    now_iso = datetime.now(timezone.utc).isoformat()
    engine = current_app.extensions["database"]
    with engine.begin() as conn:
        owner_id = _authorize_preferences_access(conn, learner_id)
        _ensure_onboarding_table(conn)
        conn.execute(
            text(
                """
                INSERT INTO onboarding_preferences (learner_id, payload_json, updated_at)
                VALUES (:lid, :payload, :ts)
                ON CONFLICT (learner_id) DO UPDATE
                SET payload_json = EXCLUDED.payload_json, updated_at = EXCLUDED.updated_at
                """
            ),
            {"lid": owner_id, "payload": json.dumps(clean), "ts": now_iso},
        )
    return {"data": {**clean, "learner_id": owner_id, "updated_at": now_iso, "persisted": True}}
