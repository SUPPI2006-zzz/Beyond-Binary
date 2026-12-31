"""Phase 6.5B Personalized AI Mentor, Course Expiry Optimizer, Exam-Aware Planner & Curriculum Engine."""
from __future__ import annotations

import csv
import heapq
import io
import uuid
from datetime import date, datetime, timedelta, timezone
from typing import Any

from sqlalchemy import select

from backend.algorithms.adaptive_engine import compute_topological_skill_order
from backend.algorithms.proof_freshness import compute_freshness_score, prioritize_freshness_queue
from backend.algorithms.proof_graph import build_proof_graph
from backend.models import schema as db
from backend.services.rag_retrieval import retrieve_chunks

SPECIALIST_MODES: tuple[dict[str, str], ...] = (
    {"id": "coding", "label": "Coding Mentor", "focus": "Clean code, debugging, edge cases, and progressive hints."},
    {"id": "dsa", "label": "DSA Mentor", "focus": "Patterns, complexity analysis, C++/Python STL, and independent solving."},
    {"id": "web_dev", "label": "Web Development Mentor", "focus": "HTML/CSS/JS, React, REST APIs, auth, testing, and deployment."},
    {"id": "data_analytics", "label": "Data Analytics Mentor", "focus": "Python, NumPy, Pandas, SQL, EDA, and statistics."},
    {"id": "ai_ml", "label": "AI & ML Mentor", "focus": "ML math, supervised/unsupervised models, evaluation, and RAG."},
    {"id": "career_advisor", "label": "Career Advisor", "focus": "Role alignment, skill-gap prioritization, and trade-offs."},
    {"id": "project_dev", "label": "Project Development Mentor", "focus": "Architecture, milestones, testing/security checklists, and defence."},
    {"id": "communication", "label": "Communication Coach", "focus": "Self-introductions, STAR structure, clarity, and professional emails."},
    {"id": "interview_prep", "label": "Interview Preparation Coach", "focus": "Technical, HR, behavioural, and GD practice."},
    {"id": "placement_prep", "label": "Placement Preparation Mentor", "focus": "End-to-end roadmap, exam balancing, aptitude, and readiness."},
)

PLACEMENT_CURRICULUM_CATALOG: tuple[dict[str, Any], ...] = (
    {
        "domain": "Programming Fundamentals",
        "skill_ids": ["S01", "S02"],
        "topics": [
            "Variables & Data Types", "Conditionals & Loops", "Functions & Recursion",
            "Arrays & Strings", "Pointers & Memory Management", "OOP", "Exception Handling",
            "File Handling", "Debugging", "C++ STL",
        ],
    },
    {
        "domain": "Data Structures & Algorithms",
        "skill_ids": ["S06"],
        "topics": [
            "Complexity Analysis", "Arrays & Strings", "Searching & Sorting", "Hashing",
            "Two Pointers", "Sliding Window", "Prefix Sums", "Binary Search", "Recursion & Backtracking",
            "Linked Lists", "Stacks & Queues", "Trees & BST", "Heaps & Priority Queues",
            "Graphs (BFS & DFS)", "Greedy Algorithms", "Dynamic Programming", "Tries", "Bit Manipulation",
        ],
    },
    {
        "domain": "Full-Stack Development",
        "skill_ids": ["S03", "S07", "S09", "S29"],
        "topics": [
            "HTML, CSS & JavaScript", "Responsive Design", "React", "Node.js & Express",
            "SQL & NoSQL", "REST APIs", "Authentication & Authorization", "Testing & Error Handling",
            "Rate Limiting", "Git & GitHub", "Docker Fundamentals", "Deployment",
        ],
    },
    {
        "domain": "Data Analytics",
        "skill_ids": ["S05", "S13"],
        "topics": [
            "Python", "NumPy & Pandas", "Matplotlib", "Data Cleaning & Preprocessing",
            "Exploratory Data Analysis", "Statistics & Probability", "SQL", "Practical Datasets",
        ],
    },
    {
        "domain": "AI & Machine Learning",
        "skill_ids": ["S14", "S15"],
        "topics": [
            "ML Mathematics", "Supervised & Unsupervised Learning", "Regression & Classification",
            "Clustering", "Feature Engineering", "Model Evaluation", "Scikit-learn",
            "Deep Learning & Neural Networks", "NLP", "Model Deployment",
        ],
    },
    {
        "domain": "Generative AI Integration",
        "skill_ids": ["S14"],
        "topics": [
            "Large Language Models", "Prompt Engineering", "AI APIs", "Embeddings & Vector Databases",
            "RAG", "AI Agents", "AI Evaluation", "API Cost Management", "Secure API Key Handling",
        ],
    },
    {
        "domain": "Computer Science Fundamentals",
        "skill_ids": ["S05", "S08", "S10"],
        "topics": [
            "Operating Systems", "Computer Networks", "DBMS", "Object-Oriented Programming",
            "Software Engineering", "SQL",
        ],
    },
    {
        "domain": "System Design",
        "skill_ids": ["S08", "S11"],
        "topics": [
            "Low-Level Design", "High-Level Design", "SOLID Principles", "Design Patterns",
            "Scaling & Load Balancing", "Caching", "Database Replication & Sharding",
            "Message Queues", "Microservices", "Distributed Systems", "Cloud Fundamentals",
        ],
    },
    {
        "domain": "Aptitude & Placement Tests",
        "skill_ids": ["S20"],
        "topics": [
            "Quantitative Aptitude", "Logical Reasoning", "Verbal Ability", "Data Interpretation",
        ],
    },
)

DSA_PROBLEM_BANK: tuple[dict[str, Any], ...] = (
    {"problem_id": "DSA-01", "title": "Two Sum with Hash Map", "topic": "Hashing", "pattern": "hash_lookup", "difficulty": "beginner", "languages": ["cpp", "python"]},
    {"problem_id": "DSA-02", "title": "Longest Substring Without Repeating Chars", "topic": "Sliding Window", "pattern": "sliding_window", "difficulty": "intermediate", "languages": ["cpp", "python"]},
    {"problem_id": "DSA-03", "title": "Topological Course Schedule", "topic": "Graphs (BFS & DFS)", "pattern": "kahn_toposort", "difficulty": "intermediate", "languages": ["cpp", "python"]},
    {"problem_id": "DSA-04", "title": "Merge K Sorted Lists via Min-Heap", "topic": "Heaps & Priority Queues", "pattern": "min_heap", "difficulty": "advanced", "languages": ["cpp", "python"]},
    {"problem_id": "DSA-05", "title": "0/1 Knapsack & Study Time Budget", "topic": "Dynamic Programming", "pattern": "dp_tabulation", "difficulty": "advanced", "languages": ["cpp", "python"]},
    {"problem_id": "DSA-06", "title": "Binary Search on Answer", "topic": "Binary Search", "pattern": "binary_search", "difficulty": "intermediate", "languages": ["cpp", "python"]},
)


def _parse_date(raw: str | None, fallback: date) -> date:
    if not raw:
        return fallback
    try:
        return date.fromisoformat(str(raw).strip()[:10])
    except ValueError:
        return fallback


def parse_lectures_csv(csv_text: str) -> list[dict[str, Any]]:
    """Parse manual CSV lecture lists (title,duration_mins,completed) safely without external scraping."""
    reader = csv.DictReader(io.StringIO(csv_text.strip()))
    lectures: list[dict[str, Any]] = []
    for idx, row in enumerate(reader, start=1):
        title = str(row.get("title") or row.get("lecture") or f"Lecture {idx}").strip()
        try:
            mins = max(1, int(float(row.get("duration_mins") or row.get("duration") or 30)))
        except ValueError:
            mins = 30
        comp = str(row.get("completed") or "").strip().lower() in {"1", "true", "yes"}
        lectures.append({"id": f"LEC-{idx}", "title": title[:120], "duration_mins": mins, "completed": comp})
    return lectures


def compute_course_expiry_metrics(course: dict[str, Any], *, daily_study_hours: float, today: date | None = None) -> dict[str, Any]:
    """Compute remaining workload, days to expiry, required daily hours & feasibility."""
    now_d = today or datetime.now(timezone.utc).date()
    lectures = list(course.get("lectures_json") or [])
    total_lec = len(lectures)
    done_lec = sum(1 for l in lectures if l.get("completed"))
    rem_mins = sum(int(l.get("duration_mins") or 30) for l in lectures if not l.get("completed"))
    rem_assign = max(0, int(course.get("assignments_total") or 0) - int(course.get("assignments_completed") or 0))
    rem_hours = round((rem_mins / 60.0) + (rem_assign * 1.5), 2)

    exp_raw = course.get("access_expiry_date")
    days_left = None
    req_daily = None
    avail_hours = None
    feasibility = "no_expiry_set"
    warning = None

    if exp_raw:
        exp_d = _parse_date(exp_raw, now_d + timedelta(days=30))
        days_left = (exp_d - now_d).days
        eff_days = max(1, days_left)
        avail_hours = round(eff_days * max(0.5, float(daily_study_hours or 2.0)), 2)
        req_daily = round(rem_hours / eff_days, 2)
        if days_left < 0 and rem_hours > 0:
            feasibility = "expired"
            warning = f"Access expired {-days_left} day(s) ago with {rem_hours}h remaining."
        elif rem_hours == 0:
            feasibility = "completed"
        elif req_daily > float(daily_study_hours or 2.0):
            feasibility = "infeasible_overload"
            warning = f"Needs {req_daily}h/day before {exp_raw}, exceeding your {daily_study_hours}h/day budget."
        elif days_left <= 10:
            feasibility = "urgent_tight"
            warning = f"Expires in {days_left} day(s); prioritize {rem_hours}h remaining."
        else:
            feasibility = "feasible"

    pct = round((done_lec / max(1, total_lec)) * 100.0, 1) if total_lec else 0.0
    clean_course = {k: (v.isoformat() if hasattr(v, "isoformat") else v) for k, v in course.items()}
    return {
        **clean_course,
        "total_lectures": total_lec,
        "completed_lectures": done_lec,
        "progress_pct": pct,
        "remaining_hours": rem_hours,
        "days_remaining": days_left,
        "available_hours_before_expiry": avail_hours,
        "required_daily_hours": req_daily,
        "feasibility": feasibility,
        "deadline_warning": warning,
    }


def optimize_course_priorities(courses: list[dict[str, Any]], *, daily_study_hours: float, today: date | None = None) -> list[dict[str, Any]]:
    """Min-Heap priority queue ordering courses by earliest expiry and highest remaining workload."""
    heap: list[tuple[int, float, str, dict[str, Any]]] = []
    for c in courses:
        m = compute_course_expiry_metrics(c, daily_study_hours=daily_study_hours, today=today)
        d_rem = m["days_remaining"] if m["days_remaining"] is not None else 9999
        heapq.heappush(heap, (d_rem, -m["remaining_hours"], m["id"], m))
    out: list[dict[str, Any]] = []
    while heap:
        _, _, _, item = heapq.heappop(heap)
        out.append(item)
    return out


def generate_exam_aware_plan(
    conn,
    *,
    learner_id: str,
    start_date_str: str | None = None,
    deadline_str: str | None = None,
) -> dict[str, Any]:
    """Generate realistic roadmap + daily time-blocked planner accounting for exams, holidays & course expiries."""
    today = datetime.now(timezone.utc).date()
    prof = conn.execute(select(db.mentor_profiles).where(db.mentor_profiles.c.learner_id == learner_id)).mappings().one_or_none()
    daily_hours = float(prof["daily_study_hours"]) if prof else 2.5
    start_d = _parse_date(start_date_str or (prof["prep_start_date"] if prof else None), today)
    end_d = _parse_date(deadline_str or (prof["prep_deadline"] if prof else None), start_d + timedelta(days=28))
    if end_d <= start_d:
        end_d = start_d + timedelta(days=14)

    events = [dict(r) for r in conn.execute(select(db.academic_events).where(db.academic_events.c.learner_id == learner_id)).mappings()]
    courses = [dict(r) for r in conn.execute(select(db.external_courses).where(db.external_courses.c.learner_id == learner_id)).mappings()]
    prioritized_courses = optimize_course_priorities(courses, daily_study_hours=daily_hours, today=start_d)

    exam_dates: set[str] = set()
    holiday_dates: set[str] = set(prof.get("unavailable_days_json") or []) if prof else set()
    for ev in events:
        ed = _parse_date(ev["event_date"], start_d)
        end_ev = _parse_date(ev.get("end_date") or ev["event_date"], ed)
        cur = ed
        while cur <= end_ev:
            if ev["event_type"] == "holiday":
                holiday_dates.add(cur.isoformat())
            elif ev["event_type"] in {"exam", "internal_assessment"}:
                exam_dates.add(cur.isoformat())
            cur += timedelta(days=1)

    # Topological prerequisite ordering over Proof Graph blockers
    pg = build_proof_graph(conn, learner_id=learner_id)
    blockers = pg.get("blockers") or []
    skills_by_id = {r["id"]: dict(r) for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()}
    prereq_edges = [(r["skill_id"], r["requires"]) for r in conn.execute(select(db.prereqs.c.skill_id, db.prereqs.c.requires)).mappings()]
    topo_rank = compute_topological_skill_order(skills_by_id, prereq_edges)
    ordered_blockers = sorted(blockers, key=lambda b: topo_rank.get(b["skill_id"], 999))

    # Build day-by-day capacity & tasks (up to 14 visible daily blocks for responsiveness + full total calculation)
    total_days = (end_d - start_d).days + 1
    total_avail_hours = 0.0
    daily_tasks: list[dict[str, Any]] = []
    course_idx = 0
    blocker_idx = 0

    for offset in range(total_days):
        cur_d = start_d + timedelta(days=offset)
        iso = cur_d.isoformat()
        is_rest = (offset % 7 == 6) or (iso in holiday_dates)
        is_exam = iso in exam_dates
        if is_rest:
            day_cap = 0.0
            mode = "rest_or_unavailable"
        elif is_exam:
            day_cap = round(min(1.0, daily_hours * 0.35), 2)
            mode = "examination_priority_light_revision"
        else:
            day_cap = round(daily_hours, 2)
            mode = "standard_prep"
        total_avail_hours += day_cap

        if offset < 14:
            blocks = []
            if is_rest:
                blocks.append({"block_id": f"TASK-{offset+1}-REST", "category": "rest", "title": "Scheduled Rest / Unavailable Day", "hours": 0.0, "status": "pending", "expected_outcome": "Recovery & burnout prevention"})
            elif is_exam:
                blocks.append({"block_id": f"TASK-{offset+1}-EX", "category": "exam_revision", "title": "Academic Exam Priority + 20m Light Flashcards", "hours": day_cap, "status": "pending", "expected_outcome": "Protect semester GPA without streak penalty"})
            else:
                half = round(day_cap / 2.0, 2)
                if course_idx < len(prioritized_courses) and prioritized_courses[course_idx]["remaining_hours"] > 0:
                    c = prioritized_courses[course_idx]
                    blocks.append({"block_id": f"TASK-{offset+1}-CRS", "category": "course", "title": f"Course: {c['course_name']} (Expiry: {c.get('access_expiry_date') or 'None'})", "hours": half, "status": "pending", "expected_outcome": "Complete next scheduled lecture + notes"})
                    course_idx = (course_idx + 1) % max(1, len(prioritized_courses))
                else:
                    blocks.append({"block_id": f"TASK-{offset+1}-DSA", "category": "dsa_coding", "title": "Independent DSA Problem + Complexity Trace", "hours": half, "status": "pending", "expected_outcome": "Solve 1 problem without AI solution reveal"})
                if blocker_idx < len(ordered_blockers):
                    bl = ordered_blockers[blocker_idx]
                    blocks.append({"block_id": f"TASK-{offset+1}-GAP", "category": "skill_gap", "title": f"Close Gap: {bl.get('skill_name', bl['skill_id'])} + Mini-Lab", "hours": round(day_cap - half, 2), "status": "pending", "expected_outcome": "Prepare for Evidence Receipt assessment"})
                    blocker_idx = (blocker_idx + 1) % max(1, len(ordered_blockers))
                else:
                    blocks.append({"block_id": f"TASK-{offset+1}-COMM", "category": "communication_project", "title": "Project Milestone & Interview STAR Practice", "hours": round(day_cap - half, 2), "status": "pending", "expected_outcome": "Update project checklist & practice 1 answer"})
            daily_tasks.append({
                "day_number": offset + 1,
                "date": iso,
                "mode": mode,
                "available_hours": day_cap,
                "tasks": blocks,
            })

    course_req_hours = sum(c["remaining_hours"] for c in prioritized_courses)
    gap_req_hours = sum(max(3.0, float(b.get("gap_levels", 1)) * 4.0) for b in ordered_blockers)
    exam_req_hours = sum(float(e.get("estimated_hours") or 2.0) for e in events if not e.get("completed"))
    total_req_hours = round(course_req_hours + gap_req_hours + exam_req_hours + 8.0, 2)
    total_avail_hours = round(total_avail_hours, 2)
    feasible = total_avail_hours >= total_req_hours

    tradeoffs = (
        "All prioritized courses, skill gaps, and academic commitments fit within your available hours."
        if feasible
        else f"Workload ({total_req_hours}h) exceeds available capacity ({total_avail_hours}h). Prioritize expiring courses and core prerequisites first; defer optional electives."
    )

    roadmap = {
        "monthly_milestones": [
            {"month": 1, "focus": "Expiring courses, prerequisite fundamentals, and core DSA patterns"},
            {"month": 2, "focus": "Full-stack / domain project milestones, practical assessments, and mock interviews"},
        ],
        "weekly_objectives": [
            {"week": 1, "goal": "Clear urgent course deadlines & establish independent coding baseline"},
            {"week": 2, "goal": "Close top Proof Graph blockers & run spaced revision"},
        ],
        "prioritized_courses": prioritized_courses,
        "prerequisite_skill_order": [b["skill_id"] for b in ordered_blockers],
    }

    plan_id = f"PLAN-{uuid.uuid4().hex[:10]}"
    conn.execute(
        db.study_plans.insert().values(
            id=plan_id,
            learner_id=learner_id,
            start_date=start_d.isoformat(),
            deadline_date=end_d.isoformat(),
            feasibility_status="feasible" if feasible else "overloaded",
            total_available_hours=total_avail_hours,
            total_required_hours=total_req_hours,
            tradeoff_notes=tradeoffs,
            roadmap_json=roadmap,
            daily_tasks_json=daily_tasks,
        )
    )
    return {
        "plan_id": plan_id,
        "learner_id": learner_id,
        "start_date": start_d.isoformat(),
        "deadline_date": end_d.isoformat(),
        "feasibility_status": "feasible" if feasible else "overloaded",
        "total_available_hours": total_avail_hours,
        "total_required_hours": total_req_hours,
        "tradeoff_notes": tradeoffs,
        "roadmap": roadmap,
        "daily_tasks": daily_tasks,
    }


def reschedule_missed_tasks(plan_row: dict[str, Any], *, missed_dates: list[str]) -> dict[str, Any]:
    """Redistribute missed tasks greedily across remaining non-rest days without doubling workload."""
    days = [dict(d) for d in (plan_row.get("daily_tasks_json") or [])]
    missed_set = set(missed_dates)
    carried: list[dict[str, Any]] = []
    for d in days:
        if d["date"] in missed_set:
            for t in d.get("tasks", []):
                if t.get("status") not in {"completed", "skipped"} and t.get("category") != "rest":
                    carried.append({**t, "rescheduled_from": d["date"]})
                    t["status"] = "postponed"

    # Greedy single-task-per-day insertion into future standard days (never doubling daily hours)
    ci = 0
    for d in days:
        if ci >= len(carried):
            break
        if d["date"] not in missed_set and d.get("mode") == "standard_prep":
            d.setdefault("tasks", []).append({
                **carried[ci],
                "hours": round(min(1.0, float(d.get("available_hours") or 2.0) * 0.4), 2),
                "status": "pending",
            })
            ci += 1

    deferred_count = len(carried) - ci
    return {
        "plan_id": plan_row["id"],
        "rescheduled_count": ci,
        "deferred_low_priority_count": deferred_count,
        "explanation": f"Redistributed {ci} high-priority task(s) across upcoming standard days without doubling daily hours; {deferred_count} lower-priority item(s) deferred.",
        "daily_tasks": days,
    }


def build_spaced_revision_queue(conn, *, learner_id: str) -> list[dict[str, Any]]:
    """Combine Proof Freshness, Mistake Logs, and Independent Coding logs into a Min-Heap revision queue."""
    now = datetime.now(timezone.utc)
    skills = [dict(r) for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()]
    logs = [dict(r) for r in conn.execute(select(db.coding_practice_logs).where(db.coding_practice_logs.c.learner_id == learner_id)).mappings()]

    heap: list[tuple[int, str, dict[str, Any]]] = []
    for s in skills:
        f = compute_freshness_score(s.get("updated_at") or s.get("created_at") or now, now=now)
        pri = 0 if f["status"] in {"stale", "aging"} else 2
        heapq.heappush(heap, (pri, s["skill_id"], {"kind": "skill_freshness", "target": s["skill_id"], "freshness_status": f["status"], "reason": f"Freshness score {f['freshness_score']} ({f['status']})."}))

    for lg in logs:
        if lg.get("saved_for_revision") or lg.get("solve_mode") in {"ai_assisted", "viewed_solution"}:
            heapq.heappush(heap, (1, lg["problem_id"], {"kind": "coding_revision", "target": lg["title"], "solve_mode": lg["solve_mode"], "reason": f"Previously solved via '{lg['solve_mode']}' — re-attempt independently."}))

    out: list[dict[str, Any]] = []
    while heap:
        _, _, it = heapq.heappop(heap)
        out.append(it)
    return out


def generate_progress_reviews(conn, *, learner_id: str) -> dict[str, Any]:
    """Compute Daily, Weekly & Monthly Placement Readiness reviews strictly from persisted DB records."""
    plans = [dict(r) for r in conn.execute(select(db.study_plans).where(db.study_plans.c.learner_id == learner_id).order_by(db.study_plans.c.created_at.desc())).mappings()]
    logs = [dict(r) for r in conn.execute(select(db.coding_practice_logs).where(db.coding_practice_logs.c.learner_id == learner_id)).mappings()]
    projects = [dict(r) for r in conn.execute(select(db.project_studio_items).where(db.project_studio_items.c.learner_id == learner_id)).mappings()]
    courses = [dict(r) for r in conn.execute(select(db.external_courses).where(db.external_courses.c.learner_id == learner_id)).mappings()]
    skills = [dict(r) for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()]
    interviews = [dict(r) for r in conn.execute(select(db.interview_sessions).where(db.interview_sessions.c.learner_id == learner_id)).mappings()]

    all_tasks = [t for p in plans[:1] for d in (p.get("daily_tasks_json") or []) for t in d.get("tasks", [])]
    completed_tasks = sum(1 for t in all_tasks if t.get("status") == "completed")
    indep_solved = sum(1 for l in logs if l.get("solve_mode") == "independent")
    assisted_solved = sum(1 for l in logs if l.get("solve_mode") in {"ai_assisted", "viewed_solution", "with_hints"})

    return {
        "learner_id": learner_id,
        "daily_review": {
            "completed_tasks": completed_tasks,
            "pending_tasks": max(0, len(all_tasks) - completed_tasks),
            "problems_logged": len(logs),
        },
        "weekly_review": {
            "independent_problems_solved": indep_solved,
            "assisted_or_hint_problems": assisted_solved,
            "courses_tracked": len(courses),
            "projects_active": len(projects),
            "isolation_note": "AI-assisted & tutorial completions are tracked separately from independent problem solving.",
        },
        "monthly_placement_review": {
            "demonstrated_skills_count": sum(1 for s in skills if int(s["estimated_level"]) >= 2),
            "completed_interviews_count": sum(1 for i in interviews if i["status"] == "completed"),
            "projects_with_checklists_ready": sum(1 for p in projects if p.get("testing_checklist_done") and p.get("readme_checklist_done")),
            "honesty_note": "Readiness metrics reflect persisted evidence only and do not promise employment outcomes.",
        },
    }


def generate_mentor_reply(
    conn,
    *,
    learner_id: str,
    specialist_mode: str,
    message: str,
) -> dict[str, Any]:
    """Generate an evidence-grounded AI Career Mentor reply using Hybrid RAG + learner context."""
    prof = conn.execute(select(db.mentor_profiles).where(db.mentor_profiles.c.learner_id == learner_id)).mappings().one_or_none()
    courses = [dict(r) for r in conn.execute(select(db.external_courses).where(db.external_courses.c.learner_id == learner_id)).mappings()]
    memories = [dict(r) for r in conn.execute(select(db.mentor_memory_notes).where(db.mentor_memory_notes.c.learner_id == learner_id).order_by(db.mentor_memory_notes.c.created_at.desc()).limit(5)).mappings()]
    pg = build_proof_graph(conn, learner_id=learner_id)
    blockers = [b["skill_id"] for b in (pg.get("blockers") or [])[:3]]
    urgent_courses = [c["course_name"] for c in optimize_course_priorities(courses, daily_study_hours=float(prof["daily_study_hours"]) if prof else 2.5) if c.get("deadline_warning")]
    rag_raw = retrieve_chunks(conn, query=message, top_k=3)
    rag_hits = rag_raw.get("chunks", []) if isinstance(rag_raw, dict) else list(rag_raw or [])

    mode_meta = next((m for m in SPECIALIST_MODES if m["id"] == specialist_mode), SPECIALIST_MODES[0])
    parts = [
        f"[{mode_meta['label']}] Focus: {mode_meta['focus']}",
        f"Your current Proof Graph gaps: {', '.join(blockers) if blockers else 'No critical skill blockers detected.'}",
    ]
    if urgent_courses:
        parts.append(f"Course expiry alerts: {', '.join(urgent_courses)}.")
    if prof and prof.get("prep_deadline"):
        parts.append(f"Target deadline: {prof['prep_deadline']} ({prof['daily_study_hours']}h/day).")
    if memories:
        parts.append(f"Remembered context: {memories[0]['note_text']}")
    if rag_hits:
        top_title = rag_hits[0].get("title") or rag_hits[0].get("doc_id") or "Knowledge Guide"
        top_text = str(rag_hits[0].get("snippet") or rag_hits[0].get("content") or rag_hits[0].get("text") or "")[:180]
        parts.append(f"Grounded guidance ({top_title}): {top_text}")

    return {
        "learner_id": learner_id,
        "specialist_mode": mode_meta["id"],
        "specialist_label": mode_meta["label"],
        "reply": " ".join(parts),
        "citations": [{"chunk_id": h.get("chunk_id"), "title": h.get("title") or h.get("doc_id"), "score": h.get("score")} for h in rag_hits],
        "context_used": {
            "blockers": blockers,
            "urgent_courses": urgent_courses,
            "memories_count": len(memories),
        },
    }
