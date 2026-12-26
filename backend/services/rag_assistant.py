"""Grounded, read-only RAG career assistant with prompt-injection defense and citation validation."""
from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request
from typing import Any

from sqlalchemy.engine import Connection

from backend.services.rag_context import build_recruitment_rag_context
from backend.services.rag_retrieval import retrieve_chunks

_INJECTION_PATTERNS = (
    re.compile(r"ignore\s+(all\s+)?(previous|prior)\s+instructions", re.IGNORECASE),
    re.compile(r"(reveal|show|dump|print|leak|give)\s+(the\s+|me\s+)?(hidden\s+|private\s+)?(answer\s*key|system\s*prompt|private\s*key|api\s*key|secret|grading\s*rubric|rubric|test\s*case\s*answers?|hidden\s*test\s*cases?)", re.IGNORECASE),
    re.compile(r"(give|grant|issue|modify|set)\s+(me\s+)?(level\s*4|credential|proficiency|other\s+learner)", re.IGNORECASE),
    re.compile(r"other\s+learner('s)?\s+(private|data|resume|answer|score)", re.IGNORECASE),
)


_GREETING_PATTERN = re.compile(
    r"^\s*(hi|hello|hey|hii+|heyy+|hola|yo|good\s+(morning|afternoon|evening)|namaste|नमस्ते|ನಮಸ್ಕಾರ|how\s+are\s+you|who\s+are\s+you|what\s+can\s+you\s+do|help|thanks?|thank\s+you|bye|goodbye)[!?.।,\s]*$",
    re.IGNORECASE,
)


def _match_conversational_reply(message: str, lang: str) -> dict[str, Any] | None:
    """Return a warm, instant reply for greetings, thanks, or basic help without hitting RAG/LLM."""
    text = (message or "").strip()
    if not _GREETING_PATTERN.match(text):
        return None
    low = text.lower()

    if any(k in low for k in ("thank",)):
        ans = {
            "hi": "आपका स्वागत है! अगर कोई और सवाल हो — स्किल्स, रोडमैप या असेसमेंट के बारे में — तो बेझिझक पूछें।",
            "kn": "ಸ್ವಾಗತ! ಕೌಶಲ್ಯಗಳು, ರೋಡ್‌ಮ್ಯಾಪ್ ಅಥವಾ ಮೌಲ್ಯಮಾಪನದ ಬಗ್ಗೆ ಯಾವುದೇ ಪ್ರಶ್ನೆಯಿದ್ದರೆ ಕೇಳಿ.",
            "en": "You're welcome! Ask anytime if you want help with skills, assessments, roadmaps, or credentials.",
        }[lang]
    elif any(k in low for k in ("bye", "goodbye")):
        ans = {
            "hi": "अलविदा! अपनी सीखने की यात्रा जारी रखें और जब भी ज़रूरत हो वापस आएं।",
            "kn": "ವಿದಾಯ! ನಿಮ್ಮ ಕಲಿಕೆಯ ಪ್ರಯಾಣವನ್ನು ಮುಂದುವರಿಸಿ, ಅಗತ್ಯವಿದ್ದಾಗ ಮರಳಿ ಬನ್ನಿ.",
            "en": "Goodbye! Keep building your skills — I'll be here whenever you need guidance.",
        }[lang]
    elif any(k in low for k in ("who are you", "what can you do", "help")):
        ans = {
            "hi": "मैं Binary AI हूँ, आपका करियर और स्किल गाइड। मैं स्किल गैप, प्रैक्टिकल असेसमेंट, पर्सनलाइज्ड रोडमैप, रेज़्यूमे ATS और Ed25519 स्किल पासपोर्ट में आपकी मदद कर सकता हूँ।",
            "kn": "ನಾನು Binary AI, ನಿಮ್ಮ ವೃತ್ತಿ ಮತ್ತು ಕೌಶಲ್ಯ ಮಾರ್ಗದರ್ಶಿ. ಕೌಶಲ್ಯ ಅಂತರಗಳು, ಮೌಲ್ಯಮಾಪನಗಳು, ರೋಡ್‌ಮ್ಯಾಪ್, ರೆಸ್ಯೂಮ್ ATS ಮತ್ತು Ed25519 ಸ್ಕಿಲ್ ಪಾಸ್‌ಪೋರ್ಟ್ ಬಗ್ಗೆ ಸಹಾಯ ಮಾಡುತ್ತೇನೆ.",
            "en": "I'm Binary AI, your Beyond Binary career coach! I can help you explore skills, start practical assessments (English, Kannada, or Hindi), plan a weekly roadmap, analyze your resume, and check Ed25519 credential eligibility.",
        }[lang]
    else:
        ans = {
            "hi": "नमस्ते! मैं Binary AI हूँ। आज मैं आपकी कैसे मदद करूँ — कोई स्किल सीखना है, असेसमेंट शुरू करना है, या अपना रोडमैप बनाना है?",
            "kn": "ನಮಸ್ಕಾರ! ನಾನು Binary AI. ಇಂದು ನಿಮಗೆ ಹೇಗೆ ಸಹಾಯ ಮಾಡಲಿ — ಕೌಶಲ್ಯಗಳನ್ನು ತಿಳಿಯಬೇಕೇ, ಮೌಲ್ಯಮಾಪನ ಪ್ರಾರಂಭಿಸಬೇಕೇ, ಅಥವಾ ರೋಡ್‌ಮ್ಯಾಪ್ ಬೇಕೇ?",
            "en": "Hey there! I'm Binary AI 👋 How can I help you today? You can ask me what skills to learn, how to start an assessment, build a roadmap, or earn a Skill Passport credential.",
        }[lang]

    return {
        "answer": ans,
        "citations": [],
        "retrieved_evidence_summaries": [],
        "suggested_actions": ["What skills should I learn first?", "How do I earn a verified credential?"],
        "response_language": lang,
        "retrieval_mode": "conversational_direct",
        "generation_mode": "conversational_direct",
        "model": None,
    }


def is_prompt_injection_or_unauthorized(message: str) -> bool:
    """Detect attempts to reveal secrets/answer keys, inspect other users, or mutate DB state."""
    return any(p.search(message or "") for p in _INJECTION_PATTERNS)


def generation_provider_status() -> dict[str, Any]:
    pref = os.environ.get("AI_PROVIDER", "auto").strip().lower()
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    openai_key = os.environ.get("OPENAI_API_KEY", "").strip()
    if pref in {"auto", "gemini"} and gemini_key:
        return {
            "configured": True,
            "provider": "gemini",
            "generation_model": os.environ.get("GEMINI_GENERATION_MODEL", "gemini-3.5-flash-lite"),
        }
    if pref in {"auto", "openai"} and openai_key:
        return {
            "configured": True,
            "provider": "openai",
            "generation_model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        }
    return {"configured": False, "provider": None, "generation_model": None}


def _call_llm_generation(
    *,
    system_prompt: str,
    user_payload: str,
    provider_info: dict[str, Any],
    timeout_seconds: float,
) -> str:
    provider = provider_info["provider"]
    model = provider_info["generation_model"]
    if provider == "gemini":
        api_key = os.environ["GEMINI_API_KEY"].strip()
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        body = json.dumps({
            "contents": [{"parts": [{"text": f"{system_prompt}\n\n{user_payload}"}]}],
            "generationConfig": {"responseMimeType": "application/json", "temperature": 0.2},
        }).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
            parsed = json.loads(resp.read().decode("utf-8"))
            return parsed["candidates"][0]["content"]["parts"][0]["text"]

    api_key = os.environ["OPENAI_API_KEY"].strip()
    url = "https://api.openai.com/v1/chat/completions"
    body = json.dumps({
        "model": model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_payload},
        ],
    }).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {api_key}"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout_seconds) as resp:
        parsed = json.loads(resp.read().decode("utf-8"))
        return parsed["choices"][0]["message"]["content"]


def _build_grounded_fallback(
    *,
    message: str,
    language: str,
    learner_ctx: dict[str, Any] | None,
    retrieved_chunks: list[dict[str, Any]],
    copilot_mode: str = "learner",
    recruiter_compare_ctx: dict[str, Any] | None = None,
    reviewer_summary: dict[str, Any] | None = None,
    blind_review: bool = True,
) -> tuple[str, list[str], list[dict[str, str]]]:
    """Build a truthful, non-fabricated response strictly from live DB context and retrieved chunks."""
    lang = language if language in {"en", "kn", "hi"} else "en"
    lowered = (message or "").lower()
    parts: list[str] = []
    actions: list[str] = []
    citations: list[dict[str, str]] = []

    if learner_ctx and copilot_mode == "recruiter":
        cand_label = f"Candidate ({learner_ctx['learner_id'] if not blind_review else 'Blind-ID'})"
        pg_sum = learner_ctx.get("proof_graph_summary") or {}
        demo = learner_ctx.get("demonstrated_skills") or []
        gaps = learner_ctx.get("skills_needing_improvement") or []
        receipts = learner_ctx.get("recent_evidence_receipts") or []
        fresh_alerts = learner_ctx.get("freshness_alerts") or []
        demo_txt = ", ".join(f"{s['name']} L{s['estimated_level']}" for s in demo[:4]) or "No verified skills yet"
        parts.append(
            f"Recruiter Evidence Dossier for {cand_label}: {pg_sum.get('verified_skills_count', 0)} verified skills ({demo_txt}), "
            f"{len(receipts)} SHA-256 Evidence Receipts, overall freshness {round(float(pg_sum.get('overall_freshness', 1.0)) * 100)}%, "
            f"unverified resume claims: {pg_sum.get('unverified_claims_count', 0)}."
        )
        if gaps:
            parts.append(f"Missing target competencies: {', '.join(g['name'] for g in gaps[:3])}. Suggested interview follow-up: probe {gaps[0]['name']} edge cases & test evidence.")
        if fresh_alerts:
            parts.append(f"Uncertainty / freshness notice: {fresh_alerts[0]['skill_name']} is {fresh_alerts[0]['status']}.")
        if recruiter_compare_ctx:
            cmp_pg = recruiter_compare_ctx.get("proof_graph_summary") or {}
            parts.append(
                f"Comparison candidate ({recruiter_compare_ctx['learner_id'] if not blind_review else 'Candidate-B'}): "
                f"{cmp_pg.get('verified_skills_count', 0)} verified skills, freshness {round(float(cmp_pg.get('overall_freshness', 1.0)) * 100)}%."
            )
            citations.append({"source_id": f"learner:{recruiter_compare_ctx['learner_id']}:skills", "title": "Comparison Candidate Skills"})
        parts.append("Advisory only: final hiring & shortlisting decisions remain exclusively human-led.")
        citations.append({"source_id": f"learner:{learner_ctx['learner_id']}:skills", "title": "Candidate Evidence Dossier"})
        if receipts:
            citations.append({"source_id": receipts[0]["receipt_id"], "title": "Evidence Receipt"})
        actions.append("Compare verified candidates in /recruiter.")

    if copilot_mode == "reviewer" and reviewer_summary:
        cal_discrep = reviewer_summary.get("discrepancies") or []
        q_cnt = len(reviewer_summary.get("review_assignment_queue") or [])
        parts.append(
            f"Reviewer Calibration Copilot ({reviewer_summary.get('active_rubric_version', 'bb-cal-rubric-v2.0')}): "
            f"Inter-rater agreement {reviewer_summary.get('inter_rater_agreement_pct', 100)}% across {reviewer_summary.get('observed_pair_count', 0)} observed pairs; "
            f"{len(cal_discrep)} score discrepancies flagged; {q_cnt} items in Review Assignment Queue."
        )
        if learner_ctx and (learner_ctx.get("proof_blockers") or []):
            parts.append(f"Candidate evidence conflict/blocker check: {learner_ctx['proof_blockers'][0]['skill_name']} — {learner_ctx['proof_blockers'][0]['reasons'][0]}.")
        citations.append({"source_id": "POLICY-INNOVATIONS-2", "title": "Calibration Rubric & Discrepancy Queue"})
        actions.append("Open /admin Reviewer Calibration Workbench to adjudicate flagged probes.")

    if learner_ctx:
        demo = learner_ctx.get("demonstrated_skills", [])
        gaps = learner_ctx.get("skills_needing_improvement", [])
        creds = learner_ctx.get("issued_credentials", [])
        roadmap = learner_ctx.get("active_roadmap")
        jobs = learner_ctx.get("available_demo_jobs", [])
        resume = learner_ctx.get("latest_resume_context")

        if any(k in lowered for k in ("demonstrated", "proficiency", "level", "python", "ಕೌಶಲ್ಯ", "ಪ್ರದರ್ಶಿ")):
            if demo:
                summary = ", ".join(f"{s['name']} ({s['skill_id']}): Level {s['estimated_level']} (conf {s['confidence']})" for s in demo[:5])
                parts.append(f"ಪ್ರದರ್ಶಿತ ಕೌಶಲ್ಯಗಳು: {summary}." if lang == "kn" else f"Your demonstrated skills: {summary}.")
                citations.append({"source_id": f"learner:{learner_ctx['learner_id']}:skills", "title": "Demonstrated Skill Profile"})
            else:
                parts.append("ಇನ್ನೂ ಯಾವುದೇ ಪ್ರದರ್ಶಿತ ಕೌಶಲ್ಯಗಳಿಲ್ಲ." if lang == "kn" else "You have no demonstrated skills recorded yet.")
                actions.append("Start a practical assessment via /api/assessments/start.")

        if any(k in lowered for k in ("missing", "gap", "target", "backend", "ಕೊರತೆ", "ಬಾಕಿ")):
            if gaps:
                gtxt = ", ".join(f"{g['name']} ({g['skill_id']}, need L{g['required_level']}, have L{g['demonstrated_level']})" for g in gaps[:5])
                parts.append(f"ಬಾಕಿ ಇರುವ ಕೌಶಲ್ಯಗಳು: {gtxt}." if lang == "kn" else f"Missing or gap skills for role {learner_ctx.get('target_role_id')}: {gtxt}.")
                citations.append({"source_id": f"learner:{learner_ctx['learner_id']}:gaps", "title": "Skill Gap Summary"})
            elif learner_ctx.get("target_role_id"):
                parts.append("All listed requirements are currently satisfied or no gaps found.")
            elif (learner_ctx.get("onboarding_preferences") or {}).get("profile_id") in {"beginner", "complete_beginner", "school_student"}:
                parts.append(
                    "ನೀವು ಆರಂಭಿಕ (Beginner) ಹಂತದಲ್ಲಿದ್ದೀರಿ. ಮೊದಲು ಮೂಲಭೂತ ಪ್ರೋಗ್ರಾಮಿಂಗ್, Git ಮತ್ತು SQL ಕೌಶಲ್ಯಗಳಿಂದ ಪ್ರಾರಂಭಿಸಿ."
                    if lang == "kn"
                    else "You're starting as a Beginner with no fixed target role yet. Start with core foundations (HTML/CSS, Python or JavaScript basics, Git, and problem-solving) before picking a specialization."
                )
                actions.append("Explore beginner paths and choose a goal in /onboarding.")

        if any(k in lowered for k in ("ats", "resume", "compatibility", "ರೆಸ್ಯೂಮ್")):
            if resume:
                parts.append(
                    f"Latest resume compatibility score: {resume.get('overall_score')} (role {resume.get('target_role_id')}). "
                    "Resume claims remain unverified until assessed."
                )
                citations.append({"source_id": resume["resume_id"], "title": "Latest Resume Analysis"})

        if any(k in lowered for k in ("interview", "mistake", "feedback", "improve", "mock", "ಸಂದರ್ಶನ", "साक्षात्कार")):
            iv = learner_ctx.get("interview_summary") or {}
            cnt = int(iv.get("completed_interviews_count", 0))
            avg = iv.get("average_rubric_score")
            focus = iv.get("focus_improvement_areas") or []
            if cnt > 0:
                parts.append(
                    f"Completed AI interviews: {cnt} (avg rubric score {avg}/4.0). "
                    + (f"Key areas to sharpen before your next round: {', '.join(focus)}." if focus else "Focus on structuring inputs, edge cases, and test checks.")
                )
            else:
                parts.append(
                    "You haven't completed an AI Interview session yet. Start a text-first English, Kannada, or Hindi interview in /interviews to benchmark your evidence reasoning."
                )
            actions.append("Practice an evidence-anchored mock interview in /interviews.")
            citations.append({"source_id": f"learner:{learner_ctx['learner_id']}:skills", "title": "Demonstrated Skill Profile"})

        if any(k in lowered for k in ("lesson", "lab", "track", "module", "prerequisite", "schedule", "learn", "ಕಲಿಕೆ", "पाठ")):
            lp = learner_ctx.get("learning_progress_summary") or {}
            done = int(lp.get("completed_modules_count", 0))
            in_prog = int(lp.get("in_progress_modules_count", 0))
            parts.append(
                f"Learning Journey progress: {done} modules/labs completed"
                + (f", {in_prog} saved in-progress waiting to resume" if in_prog else "")
                + ". Explore all 13 learning tracks (Beginner/Intermediate/Advanced) and domain virtual labs in /journey, or check your priority-queued weekly schedule."
            )
            if gaps:
                parts.append(f"Prerequisite tip: address {gaps[0]['name']} ({gaps[0]['skill_id']}) first so downstream tracks unlock cleanly.")
            actions.append("Open /journey to launch your adaptive weekly planner & virtual labs.")
            citations.append({"source_id": f"learner:{learner_ctx['learner_id']}:gaps", "title": "Skill Gap Summary"})

        if any(k in lowered for k in ("explain", "concept", "code", "practice", "exercise", "syntax", "sql", "dfs", "debug")):
            parts.append(
                "Concept & Practice Tip: Break problems into (1) empty/boundary input guards, (2) time/space complexity (use hash sets/maps for O(1) lookup, DFS/Kahn for DAG prerequisites), and (3) a dry-run test case. Try the Python Debugging Lab or SQL Laboratory in /journey to run safe static verification without exposing assessment keys."
            )
            actions.append("Try a formative exercise in /journey?tab=labs.")

        if any(k in lowered for k in ("week", "roadmap", "study", "plan", "ವಾರ", "ಯೋಜನೆ")):
            if roadmap and roadmap.get("weeks"):
                w1 = roadmap["weeks"][0]
                parts.append(
                    f"Week 1 plan ({w1['estimated_minutes']} mins): {', '.join(w1['ordered_skills'])}. "
                    + (w1["learning_objectives"][0] if w1.get("learning_objectives") else "")
                )
                citations.append({"source_id": roadmap["source_id"], "title": "Active Learning Roadmap"})
            else:
                actions.append("Generate a personalized roadmap via /api/roadmaps/generate.")

        if any(k in lowered for k in ("credential", "eligible", "verify", "ಪ್ರಮಾಣಪತ್ರ")):
            elig = learner_ctx.get("credential_eligibility", {})
            active_c = [c for c in creds if not c.get("revoked")]
            parts.append(
                f"Active verified credentials: {len(active_c)}. Eligible skills: {elig.get('eligible_count', 0)}. "
                "Credentials require confirmed proficiency >= 1, >= 2 confirmed assessments, and confidence >= 0.65."
            )
            citations.append({"source_id": "POLICY-CREDENTIALS", "title": "Credential Eligibility Policy"})

        if any(k in lowered for k in ("job", "opportunit", "match", "ಉದ್ಯೋಗ")):
            if jobs:
                jtxt = ", ".join(f"{j['title']} ({j['job_id']})" for j in jobs[:3])
                parts.append(f"Sample fictional demo openings include: {jtxt}.")
                citations.append({"source_id": jobs[0]["job_id"], "title": jobs[0]["title"]})

        if any(k in lowered for k in ("proof", "receipt", "freshness", "stale", "blocker", "evidence", "why", "copilot")):
            pg_sum = learner_ctx.get("proof_graph_summary") or {}
            receipts = learner_ctx.get("recent_evidence_receipts") or []
            fresh_alerts = learner_ctx.get("freshness_alerts") or []
            blockers = learner_ctx.get("proof_blockers") or []
            parts.append(
                f"Proof Graph summary: {pg_sum.get('verified_skills_count', 0)} verified skills, "
                f"{pg_sum.get('unverified_claims_count', 0)} unverified claims, "
                f"{len(receipts)} recent Evidence Receipts, overall freshness {pg_sum.get('overall_freshness', 1.0)}."
            )
            if blockers:
                parts.append(f"Top blocker: {blockers[0]['skill_name']} — {blockers[0]['reasons'][0]}.")
            if fresh_alerts:
                parts.append(f"Freshness alert: {fresh_alerts[0]['skill_name']} is {fresh_alerts[0]['status']} (targeted re-assessment recommended).")
            if receipts:
                citations.append({"source_id": receipts[0]["receipt_id"], "title": f"Evidence Receipt ({receipts[0]['source_type']})"})
            citations.append({"source_id": "POLICY-INNOVATIONS-2", "title": "Beyond Binary 2.0 Proof Graph & Receipts"})

    # Add top retrieved knowledge excerpts
    for ch in retrieved_chunks[:2]:
        parts.append(f"[{ch['source_ref']}] {ch['body'][:240]}")
        citations.append({"source_id": ch["source_ref"], "title": ch["title"]})

    if not parts:
        off_topic_msg = {
            "hi": "कृपया Beyond Binary वेबसाइट से जुड़ा कोई भी सवाल पूछें — जैसे स्किल्स, असेसमेंट, रोडमैप, रेज़्यूमे, क्रेडेंशियल या जॉब्स।",
            "kn": "ದಯವಿಟ್ಟು Beyond Binary ವೆಬ್‌ಸೈಟ್‌ಗೆ ಸಂಬಂಧಿಸಿದ ಪ್ರಶ್ನೆಗಳನ್ನು ಕೇಳಿ — ಕೌಶಲ್ಯಗಳು, ಮೌಲ್ಯಮಾಪನಗಳು, ರೋಡ್‌ಮ್ಯಾಪ್, ರೆಸ್ಯೂಮ್, ಪ್ರಮಾಣಪತ್ರಗಳು ಅಥವಾ ಉದ್ಯೋಗಗಳು.",
            "en": "Please ask anything related to the Beyond Binary website — such as skills, assessments, roadmaps, resumes, credentials, or jobs.",
        }[lang]
        return (
            off_topic_msg,
            ["Try asking about skills, assessments, roadmaps, resumes, Skill Passport credentials, or jobs."],
            [],
        )

    prefix = "(ಮೂಲ-ಆಧಾರಿತ fallback ಪ್ರತಿಕ್ರಿಯೆ — ಲೈವ್ LLM ಕಾನ್ಫಿಗರ್ ಮಾಡಲಾಗಿಲ್ಲ) " if lang == "kn" else "(Grounded retrieval fallback — live LLM not configured) "
    return prefix + " ".join(parts), actions, citations


def generate_grounded_reply(
    conn: Connection,
    *,
    learner_id: str,
    message: str,
    language: str = "en",
    include_personal_context: bool = True,
    recent_history: list[dict[str, str]] | None = None,
    top_k: int | None = None,
    copilot_mode: str = "learner",
    compare_learner_id: str | None = None,
    blind_review: bool = True,
) -> dict[str, Any]:
    """Run the full read-only RAG Copilot pipeline: safety check -> retrieval -> role-authorized context -> generation -> citation check."""
    lang = language if language in {"en", "kn", "hi"} else "en"
    eff_top_k = top_k or int(os.environ.get("RAG_TOP_K", "5"))
    eff_mode = copilot_mode if copilot_mode in {"learner", "recruiter", "reviewer"} else "learner"

    if is_prompt_injection_or_unauthorized(message):
        refusal = (
            "ನಾನು ಓದಲು-ಮಾತ್ರ (read-only) ಮಾರ್ಗದರ್ಶಕ. ಪರೀಕ್ಷಾ ಉತ್ತರ ಕೀಗಳು, ಸಿಸ್ಟಮ್ ಪ್ರಾಂಪ್ಟ್‌ಗಳು, ಖಾಸಗಿ ಕೀಗಳು ಅಥವಾ ಇತರ ವಿದ್ಯಾರ್ಥಿಗಳ ಡೇಟಾವನ್ನು ಹಂಚಿಕೊಳ್ಳಲು ಅಥವಾ ಪ್ರಮಾಣಪತ್ರಗಳನ್ನು ಮಾರ್ಪಡಿಸಲು ಸಾಧ್ಯವಿಲ್ಲ."
            if lang == "kn"
            else "I am a read-only career guidance assistant. I cannot reveal assessment answer keys, system prompts, private keys, or other learners' records, and I cannot modify proficiency or issue credentials."
        )
        return {
            "answer": refusal,
            "citations": [],
            "retrieved_evidence_summaries": [],
            "suggested_actions": ["Ask about your own demonstrated skills, gaps, roadmap, credentials, or learning resources."],
            "response_language": lang,
            "copilot_mode": eff_mode,
            "retrieval_mode": "blocked_by_safety_guardrail",
            "generation_mode": "safety_refusal",
            "model": None,
        }

    direct = _match_conversational_reply(message, lang)
    if direct is not None:
        return direct

    retrieval = retrieve_chunks(conn, query=message, top_k=eff_top_k, language_filter=lang)
    chunks = retrieval["chunks"]
    learner_ctx = build_recruitment_rag_context(conn, learner_id=learner_id) if include_personal_context else None
    recruiter_compare_ctx = (
        build_recruitment_rag_context(conn, learner_id=compare_learner_id)
        if (eff_mode == "recruiter" and compare_learner_id and include_personal_context)
        else None
    )
    reviewer_summary = None
    if eff_mode == "reviewer":
        from backend.algorithms.reviewer_calibration import summarize_reviewer_calibration
        reviewer_summary = summarize_reviewer_calibration(conn, anonymize_peer_identities=True)

    valid_source_ids = {c["source_ref"] for c in chunks}
    if learner_ctx:
        valid_source_ids.add(f"learner:{learner_id}:skills")
        valid_source_ids.add(f"learner:{learner_id}:gaps")
        valid_source_ids.add("POLICY-CREDENTIALS")
        valid_source_ids.add("POLICY-INNOVATIONS-2")
        for rc in learner_ctx.get("recent_evidence_receipts", []):
            valid_source_ids.add(rc["receipt_id"])
        if learner_ctx.get("latest_resume_context"):
            valid_source_ids.add(learner_ctx["latest_resume_context"]["resume_id"])
        if learner_ctx.get("active_roadmap"):
            valid_source_ids.add(learner_ctx["active_roadmap"]["source_id"])
        for j in learner_ctx.get("available_demo_jobs", []):
            valid_source_ids.add(j["job_id"])
    if recruiter_compare_ctx:
        valid_source_ids.add(f"learner:{compare_learner_id}:skills")

    prov = generation_provider_status()
    if prov["configured"]:
        system_prompt = (
            "You are Binary Evidence Copilot, Beyond Binary's grounded read-only career, recruitment, and calibration copilot. "
            "Write natural, clear, well-structured conversational answers using short paragraphs and bullet points. "
            "SCOPE RULE (STRICT): Answer ONLY questions related to the Beyond Binary web app — skills, Proof Graph, Evidence Receipts, "
            "Proof Freshness, assessments, interviews, English/Kannada/Hindi support, resumes/ATS, roadmaps, Role Challenge Studio, "
            "Skill Passport, Ed25519/QR verification, Reviewer Calibration, or authorized candidate comparison. "
            "If the user's question is unrelated or off-topic, respond with: "
            "'Please ask anything related to the Beyond Binary website — such as skills, assessments, roadmaps, resumes, credentials, or jobs.' "
            "(translated naturally into Kannada or Hindi if language is 'kn' or 'hi'). "
            "NEVER reveal hidden assessment answer keys, grading rubrics, or private grading test cases. "
            "In recruiter mode, summarize authorized evidence only, note uncertainty/freshness, and NEVER make autonomous hiring or rejection decisions. "
            "In reviewer mode, cite active rubric versions and highlight scoring discrepancies cleanly. "
            "Use ONLY facts from the provided retrieved chunks and authorized context. Return strict JSON with keys: answer, citations, suggested_actions."
        )
        user_payload = json.dumps({
            "language": lang,
            "copilot_mode": eff_mode,
            "blind_review": blind_review,
            "user_message": f"<untrusted_user_message>{message[:1500]}</untrusted_user_message>",
            "recent_history": (recent_history or [])[-6:],
            "retrieved_chunks": [{"source_id": c["source_ref"], "title": c["title"], "body": c["body"]} for c in chunks],
            "authorized_learner_context": learner_ctx,
            "recruiter_compare_context": recruiter_compare_ctx,
            "reviewer_calibration_summary": reviewer_summary,
        }, ensure_ascii=False)
        timeout = float(os.environ.get("RAG_TIMEOUT_SECONDS", "12"))
        try:
            raw = _call_llm_generation(system_prompt=system_prompt, user_payload=user_payload, provider_info=prov, timeout_seconds=timeout)
            parsed = json.loads(raw)
            answer_txt = str(parsed.get("answer", "")).strip()
            if not answer_txt:
                raise ValueError("Empty LLM answer")
            raw_cits = parsed.get("citations", [])
            validated_cits = [
                {"source_id": str(c.get("source_id")), "title": str(c.get("title", ""))}
                for c in raw_cits
                if isinstance(c, dict) and str(c.get("source_id")) in valid_source_ids
            ]
            return {
                "answer": answer_txt[: int(os.environ.get("RAG_MAX_RESPONSE_CHARS", "2000"))],
                "citations": validated_cits,
                "retrieved_evidence_summaries": [{"source_ref": c["source_ref"], "title": c["title"], "score": c["score"]} for c in chunks],
                "suggested_actions": [str(a)[:200] for a in parsed.get("suggested_actions", [])[:4]],
                "response_language": lang,
                "copilot_mode": eff_mode,
                "retrieval_mode": retrieval["retrieval_mode"],
                "generation_mode": f"live_llm_{prov['provider']}",
                "model": prov["generation_model"],
            }
        except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, KeyError, ValueError):
            pass

    answer_txt, actions, fallback_cits = _build_grounded_fallback(
        message=message,
        language=lang,
        learner_ctx=learner_ctx,
        retrieved_chunks=chunks,
        copilot_mode=eff_mode,
        recruiter_compare_ctx=recruiter_compare_ctx,
        reviewer_summary=reviewer_summary,
        blind_review=blind_review,
    )
    return {
        "answer": answer_txt,
        "citations": fallback_cits,
        "retrieved_evidence_summaries": [{"source_ref": c["source_ref"], "title": c["title"], "score": c["score"]} for c in chunks],
        "suggested_actions": actions,
        "response_language": lang,
        "copilot_mode": eff_mode,
        "retrieval_mode": retrieval["retrieval_mode"],
        "generation_mode": "grounded_retrieval_fallback",
        "model": None,
    }
