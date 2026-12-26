"""Claim classification, SSRF-safe GitHub/portfolio/certificate verification, AI Project Defence & unified Claim-to-Evidence DSA engine."""
from __future__ import annotations

import hashlib
import heapq
import ipaddress
import json
import math
import re
import socket
import urllib.error
import urllib.request
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from sqlalchemy import select
from sqlalchemy.engine import Connection
from werkzeug.utils import secure_filename

from backend.algorithms.proof_freshness import prioritize_freshness_queue
from backend.algorithms.skill_extractor import SKILL_ALIASES
from backend.models import schema as db
from backend.services.ai_evaluator import EVALUATOR_VERSION, get_evaluator
from backend.services.credential_service import verify_submitted_credential
from backend.services.document_parser import sanitize_untrusted_text
from backend.services.evidence_receipts import issue_evidence_receipt

_GITHUB_URL_RE = re.compile(r"^https?://(?:www\.)?github\.com/([A-Za-z0-9_.-]+)(?:/([A-Za-z0-9_.-]+))?/?$")
_MAX_REMOTE_BYTES = 262_144
_SAFE_SCREENSHOT_EXT = {".png", ".jpg", ".jpeg", ".webp", ".pdf"}
_VALID_OWNERSHIP_ROLES = {"sole_author", "primary_maintainer", "contributor", "collaborator"}
_VALID_REVIEW_DECISIONS = {"verified", "rejected", "unverifiable", "pending"}

_LANGUAGE_TO_SKILLS: dict[str, list[str]] = {
    "python": ["S01", "S04", "S06"],
    "javascript": ["S02", "S03"],
    "typescript": ["S02", "S03"],
    "html": ["S03"],
    "css": ["S03"],
    "sql": ["S05"],
    "plpgsql": ["S05"],
    "jupyter notebook": ["S01", "S05", "S10", "S14", "S15"],
    "shell": ["S04", "S21"],
}

_DEPENDENCY_TO_SKILLS: dict[str, tuple[str, ...]] = {
    "flask": ("S01", "S08", "S28"),
    "django": ("S01", "S08", "S28"),
    "fastapi": ("S01", "S08", "S28"),
    "pytest": ("S01", "S09", "S30"),
    "unittest": ("S01", "S09"),
    "sqlalchemy": ("S01", "S05", "S28"),
    "psycopg": ("S05",),
    "pandas": ("S01", "S12", "S14"),
    "scikit-learn": ("S01", "S15"),
    "matplotlib": ("S13",),
    "react": ("S02", "S03", "S29"),
    "vite": ("S02", "S29"),
    "express": ("S02", "S08", "S28"),
    "playwright": ("S09", "S30"),
    "vitest": ("S02", "S09"),
    "docker": ("S22",),
}

_DEFENCE_TEMPLATES: dict[str, dict[str, str]] = {
    "en": {
        "q1": "In '{title}' ({evidence_note}), explain your individual contribution, how {primary} is structured, and the key data flow or state boundary you designed.",
        "q2": "Describe one concrete bug, edge case, or failure mode in '{title}' involving {primary}, and how you tested and verified the fix.",
        "q3": "If '{title}' grew 10x in traffic or dataset size, what bottleneck would hit {secondary} first and what engineering tradeoff would you choose?",
        "fu": "Follow-up on {focus_skill}: your previous response missed detail on {missing}. Walk through a concrete input/output example or test scenario from '{title}'.",
    },
    "kn": {
        "q1": "'{title}' ({evidence_note}) ಪ್ರಾಜೆಕ್ಟ್‌ನಲ್ಲಿ ನಿಮ್ಮ ವೈಯಕ್ತಿಕ ಕೊಡುಗೆ ಏನು, {primary} ರಚನೆ ಮತ್ತು ಡೇಟಾ ಹರಿವನ್ನು ಹೇಗೆ ವಿನ್ಯಾಸಗೊಳಿಸಿದ್ದೀರಿ ವಿವರಿಸಿ.",
        "q2": "'{title}' ನಲ್ಲಿ {primary} ಸಂಬಂಧಿಸಿದ ಒಂದು ದೋಷ ಅಥವಾ edge case ಅನ್ನು ಹೇಗೆ ಪತ್ತೆಹಚ್ಚಿ ಪರೀಕ್ಷಿಸಿ ಸರಿಪಡಿಸಿದಿರಿ ವಿವರಿಸಿ.",
        "q3": "'{title}' ಬಳಕೆ 10 ಪಟ್ಟು ಹೆಚ್ಚಾದರೆ {secondary} ನಲ್ಲಿ ಯಾವ ಅಡಚಣೆ ಉಂಟಾಗುತ್ತದೆ ಮತ್ತು ಯಾವ ತಾಂತ್ರಿಕ ಬದಲಾವಣೆ ಮಾಡುತ್ತೀರಿ?",
        "fu": "{focus_skill} ಕುರಿತು ಮುಂದಿನ ಪ್ರಶ್ನೆ: {missing} ಬಗ್ಗೆ '{title}' ಪ್ರಾಜೆಕ್ಟ್‌ನಿಂದ ಒಂದು ಸ್ಪಷ್ಟ ಉದಾಹರಣೆ ನೀಡಿ.",
    },
    "hi": {
        "q1": "'{title}' ({evidence_note}) प्रोजेक्ट में आपका व्यक्तिगत योगदान क्या था, और आपने {primary} की संरचना व डेटा फ़्लो कैसे डिज़ाइन किया?",
        "q2": "'{title}' में {primary} से जुड़ा कोई एक बग या edge case बताइए और आपने उसे कैसे टेस्ट और ठीक किया?",
        "q3": "यदि '{title}' का उपयोग 10 गुना बढ़ जाए, तो {secondary} में पहली बाधा क्या होगी और आप कौन सा इंजीनियरिंग ट्रेडऑफ़ चुनेंगे?",
        "fu": "{focus_skill} पर अनुवर्ती प्रश्न: '{title}' से {missing} के लिए एक ठोस इनपुट/आउटपुट या टेस्ट उदाहरण बताइए।",
    },
}


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def validate_safe_external_url(raw_url: str, *, allowed_hosts: set[str] | None = None) -> str:
    """
    Validate an external URL against SSRF vectors:
    - HTTP/HTTPS only, no userinfo (`user:pass@`), valid domain
    - Blocks localhost, `.local`/`.internal`, loopback, link-local (cloud metadata), and private IPv4/IPv6 ranges
    """
    url = (raw_url or "").strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"http", "https"} or not parsed.netloc:
        raise ValueError("Invalid URL; expected a valid http:// or https:// URL.")
    if parsed.username or parsed.password:
        raise ValueError("URL credentials are not permitted.")
    host = (parsed.hostname or "").strip().lower()
    if not host or host in {"localhost", "localhost.localdomain"} or host.endswith((".local", ".internal", ".arpa")):
        raise ValueError("Local or internal hostnames are blocked for security.")

    # Check IP literals immediately
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_multicast or ip.is_reserved or ip.is_unspecified:
            raise ValueError("Private, loopback, or metadata IP addresses are blocked.")
    except ValueError as exc:
        if "blocked" in str(exc):
            raise
        # Best-effort DNS check (gracefully skipped when DNS is unavailable in offline sandboxes)
        try:
            infos = socket.getaddrinfo(host, None)
            for info in infos:
                resolved = ipaddress.ip_address(info[4][0].split("%")[0])
                if resolved.is_private or resolved.is_loopback or resolved.is_link_local or resolved.is_reserved:
                    raise ValueError("Resolved IP falls in a restricted private/loopback range.")
        except OSError:
            pass

    if allowed_hosts and host not in allowed_hosts:
        raise ValueError(f"Host '{host}' is outside allowed external hosts: {', '.join(sorted(allowed_hosts))}.")
    return url


def _safe_fetch_json(api_url: str, *, headers: dict[str, str]) -> tuple[Any | None, str | None, str]:
    """Bounded HTTPS JSON fetch restricted to api.github.com with clear rate-limit & offline classification."""
    validate_safe_external_url(api_url, allowed_hosts={"api.github.com"})
    req = urllib.request.Request(api_url, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=5.0) as resp:
            raw = resp.read(_MAX_REMOTE_BYTES)
            return json.loads(raw.decode("utf-8")), None, "ok"
    except urllib.error.HTTPError as exc:
        if exc.code in {403, 429}:
            reset = exc.headers.get("X-RateLimit-Reset") if exc.headers else None
            return None, f"GitHub API rate limit or forbidden ({exc.code}, reset={reset}).", "rate_limited"
        if exc.code == 404:
            return None, "GitHub repository or user is private or unavailable (404).", "not_found_or_private"
        return None, f"GitHub API returned HTTP {exc.code}.", "api_error"
    except (urllib.error.URLError, TimeoutError, json.JSONDecodeError, ValueError) as exc:
        return None, str(exc), "unavailable_offline"


def _match_skills_in_text(text: str, skills_by_id: dict[str, dict[str, Any]]) -> list[str]:
    lowered = (text or "").lower()
    matched: list[str] = []
    for sid, sk in sorted(skills_by_id.items()):
        terms = [sk["name"].lower()] + [a.strip().lower() for a in (sk.get("aliases") or "").split(",") if a.strip()]
        terms.extend(a.lower() for a in SKILL_ALIASES.get(sid, {}).get("en", ()))
        if any(len(t) >= 2 and re.search(rf"(?<![a-z0-9_]){re.escape(t)}(?![a-z0-9_])", lowered) for t in terms):
            matched.append(sid)
    return matched


def _tokenize_tfidf(text: str) -> list[str]:
    return re.findall(r"[a-z0-9]{2,}", (text or "").lower())


def compute_tfidf_similarity(query_text: str, corpus_docs: list[str]) -> list[float]:
    """Compute TF-IDF + cosine similarity scores in O(n * m) across small learner evidence corpora."""
    if not query_text.strip() or not corpus_docs:
        return [0.0 for _ in corpus_docs]
    docs_tokens = [_tokenize_tfidf(d) for d in corpus_docs]
    q_tokens = _tokenize_tfidf(query_text)
    if not q_tokens:
        return [0.0 for _ in corpus_docs]

    n_docs = len(docs_tokens)
    df: Counter[str] = Counter()
    for toks in docs_tokens:
        df.update(set(toks))

    def vec(tokens: list[str]) -> dict[str, float]:
        tf = Counter(tokens)
        total = max(1, len(tokens))
        return {
            tok: (cnt / total) * (math.log((1 + n_docs) / (1 + df.get(tok, 0))) + 1.0)
            for tok, cnt in tf.items()
        }

    q_vec = vec(q_tokens)
    q_norm = math.sqrt(sum(v * v for v in q_vec.values())) or 1.0
    scores: list[float] = []
    for toks in docs_tokens:
        d_vec = vec(toks)
        d_norm = math.sqrt(sum(v * v for v in d_vec.values())) or 1.0
        dot = sum(q_vec.get(k, 0.0) * v for k, v in d_vec.items())
        scores.append(round(dot / (q_norm * d_norm), 3))
    return scores


def _evaluate_github_manifest(
    *,
    owner: str,
    repo: str | None,
    url: str,
    claimed_skills: list[str] | None,
    repo_manifest: dict[str, Any] | None,
    fetch_live: bool,
    external_consent_granted: bool,
    skills_by_id: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], str, str, float, list[str]]:
    if fetch_live and not external_consent_granted:
        raise PermissionError("Explicit external consent (external_consent_granted=true) is required before querying external GitHub accounts.")

    mode = "offline_manifest_check"
    live_data: Any = None
    live_files: list[str] = []
    live_languages: list[str] = []
    live_error: str | None = None
    live_status = "not_requested"

    headers = {"Accept": "application/vnd.github+json", "User-Agent": "BeyondBinary-2.0"}
    if fetch_live:
        api_url = f"https://api.github.com/repos/{owner}/{repo}" if repo else f"https://api.github.com/users/{owner}/repos?per_page=10&sort=updated"
        live_data, live_error, live_status = _safe_fetch_json(api_url, headers=headers)
        if live_data is not None:
            mode = "live_github_api"
            if repo:
                langs_obj, _, _ = _safe_fetch_json(f"https://api.github.com/repos/{owner}/{repo}/languages", headers=headers)
                if isinstance(langs_obj, dict):
                    live_languages.extend(str(k).lower() for k in langs_obj)
                contents_obj, _, _ = _safe_fetch_json(f"https://api.github.com/repos/{owner}/{repo}/contents", headers=headers)
                if isinstance(contents_obj, list):
                    live_files.extend(str(item.get("name", "")) for item in contents_obj[:40] if item.get("name"))

    detected_languages: list[str] = list(live_languages)
    signals: list[str] = []
    text_parts: list[str] = []

    if isinstance(live_data, dict):
        if live_data.get("language"):
            detected_languages.append(str(live_data["language"]).lower())
        text_parts.append(f"{live_data.get('name', '')} {live_data.get('description', '')} {' '.join(live_data.get('topics') or [])}")
        if int(live_data.get("size", 0)) > 0:
            signals.append("non_empty_repository")
    elif isinstance(live_data, list):
        for r in live_data[:10]:
            if r.get("language"):
                detected_languages.append(str(r["language"]).lower())
            text_parts.append(f"{r.get('name', '')} {r.get('description', '')}")
        if live_data:
            signals.append(f"public_repos_found:{len(live_data)}")

    manifest = dict(repo_manifest or {})
    for lang in manifest.get("languages") or []:
        detected_languages.append(str(lang).lower())

    files_list = [str(f).strip() for f in (list(manifest.get("files") or []) + live_files) if str(f).strip()]
    dependencies = [str(d).strip().lower() for d in (manifest.get("dependencies") or []) if str(d).strip()]
    readme_excerpt, _ = sanitize_untrusted_text(str(manifest.get("readme_excerpt", "")))
    summary_clean, _ = sanitize_untrusted_text(str(manifest.get("summary", "")))
    ownership_role = str(manifest.get("ownership_role") or "primary_maintainer").strip().lower()
    if ownership_role not in _VALID_OWNERSHIP_ROLES:
        ownership_role = "contributor"
    contributors_count = max(1, int(manifest.get("contributors_count") or 1))

    has_readme = bool(manifest.get("has_readme")) or any("readme" in f.lower() for f in files_list) or bool(readme_excerpt)
    test_files = [
        f for f in files_list
        if re.search(r"(?:^|/)(?:tests?|specs?)/|test_.*\.py$|_test\.py$|\.test\.[jt]sx?$|\.spec\.[jt]sx?$", f.lower())
    ]
    has_tests = bool(manifest.get("has_tests")) or bool(test_files)
    doc_files = [f for f in files_list if f.lower().endswith(".md") or "docs/" in f.lower()]

    if has_tests:
        signals.append("automated_tests_present")
    if has_readme:
        signals.append("readme_documentation_present")
    if dependencies:
        signals.append(f"dependencies_analyzed:{len(dependencies)}")
    if files_list:
        signals.append(f"repository_files_mapped:{len(files_list)}")
    if ownership_role in {"sole_author", "primary_maintainer"}:
        signals.append(f"ownership:{ownership_role}")

    text_parts.extend(files_list)
    text_parts.extend(dependencies)
    text_parts.extend([readme_excerpt, summary_clean])
    text_corpus = " ".join(p for p in text_parts if p)

    corroborated_skills: set[str] = set(_match_skills_in_text(text_corpus, skills_by_id))
    for lang in detected_languages:
        for sid in _LANGUAGE_TO_SKILLS.get(lang, []):
            if sid in skills_by_id:
                corroborated_skills.add(sid)
    for dep in dependencies:
        for sid in _DEPENDENCY_TO_SKILLS.get(dep, ()):
            if sid in skills_by_id:
                corroborated_skills.add(sid)

    requested_claims = [s for s in (claimed_skills or []) if s in skills_by_id]
    if not requested_claims:
        requested_claims = sorted(corroborated_skills)

    overlap = sorted(set(requested_claims) & corroborated_skills)
    lang_ratio = (len(overlap) / max(1, len(requested_claims))) if requested_claims else (1.0 if corroborated_skills else 0.0)
    complexity_tier = (
        "multi_layer"
        if (len(set(detected_languages)) >= 2 or len(dependencies) >= 3 or len(files_list) >= 4)
        else "intermediate"
        if (dependencies or files_list or len(detected_languages) >= 1)
        else "minimal"
    )
    ownership_factor = 1.0 if ownership_role in {"sole_author", "primary_maintainer"} else round(max(0.4, 1.0 / contributors_count), 2)

    weighted_breakdown = {
        "language_and_skill_alignment": round(0.35 * lang_ratio, 3),
        "automated_tests": 0.25 if has_tests else 0.0,
        "readme_and_documentation": 0.20 if (has_readme or doc_files) else 0.0,
        "dependency_and_structure": 0.10 if complexity_tier == "multi_layer" else (0.06 if complexity_tier == "intermediate" else 0.0),
        "ownership_contribution": round(0.10 * ownership_factor, 3),
    }
    weighted_score = round(min(1.0, sum(weighted_breakdown.values())), 3)

    if not requested_claims and not corroborated_skills:
        status = "unverified"
        score = 0.0
    elif requested_claims and len(overlap) == len(requested_claims) and signals:
        status = "verified"
        score = max(0.75, weighted_score)
    elif overlap or corroborated_skills:
        status = "partial"
        score = max(0.35, min(0.85, weighted_score))
    else:
        status = "contested"
        score = 0.1

    details = {
        "owner": owner,
        "repo": repo,
        "detected_languages": sorted(set(detected_languages)),
        "files_analyzed": files_list[:40],
        "test_files_detected": test_files[:20],
        "doc_files_detected": doc_files[:20],
        "dependencies": dependencies[:30],
        "complexity_tier": complexity_tier,
        "ownership_role": ownership_role,
        "contributors_count": contributors_count,
        "weighted_breakdown": weighted_breakdown,
        "popularity_ignored": True,
        "signals": signals,
        "corroborated_skills": sorted(corroborated_skills),
        "live_fetch_attempted": fetch_live,
        "live_fetch_status": live_status,
        "live_fetch_error": live_error,
        "editable_payload": {
            "github_url": url,
            "claimed_skills": requested_claims,
            "repo_manifest": {
                **manifest,
                "languages": sorted(set(manifest.get("languages") or detected_languages)),
                "files": manifest.get("files") or files_list,
                "dependencies": manifest.get("dependencies") or dependencies,
                "has_tests": has_tests,
                "has_readme": has_readme,
                "ownership_role": ownership_role,
                "contributors_count": contributors_count,
                "summary": summary_clean,
                "readme_excerpt": readme_excerpt,
            },
        },
        "note": "Repository structure, tests, docs, dependencies, and ownership analyzed. Popularity/commit counts alone never certify competence; practical Project Defence or assessment is required.",
    }
    return details, mode, status, round(score, 3), requested_claims


def verify_github_claim(
    conn: Connection,
    *,
    learner_id: str,
    github_url: str,
    claimed_skills: list[str] | None = None,
    repo_manifest: dict[str, Any] | None = None,
    fetch_live: bool = False,
    external_consent_granted: bool = False,
) -> dict[str, Any]:
    """
    Verify a GitHub profile or repository URL against claimed skills.
    Distinguishes live GitHub API checks from offline manifest analysis, validates SSRF rules,
    requires explicit consent for live external calls, and ignores popularity metrics alone.
    """
    url = validate_safe_external_url(github_url, allowed_hosts={"github.com", "www.github.com"})
    m = _GITHUB_URL_RE.match(url)
    if not m:
        raise ValueError("Invalid GitHub URL; expected https://github.com/<owner>[/<repo>].")
    owner, repo = m.group(1), m.group(2)

    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()
    }
    details, mode, status, score, requested_claims = _evaluate_github_manifest(
        owner=owner,
        repo=repo,
        url=url,
        claimed_skills=claimed_skills,
        repo_manifest=repo_manifest,
        fetch_live=fetch_live,
        external_consent_granted=external_consent_granted,
        skills_by_id=skills_by_id,
    )
    details["submitted_at"] = _now_iso()
    details["retry_count"] = 0

    art_id = f"ART-{uuid.uuid4().hex[:12]}"
    conn.execute(
        db.verification_artifacts.insert().values(
            id=art_id,
            learner_id=learner_id,
            artifact_type="github",
            title=f"GitHub: {owner}/{repo}" if repo else f"GitHub Profile: {owner}",
            source_url=url,
            claimed_skills=requested_claims,
            verification_status=status,
            verification_mode=mode,
            corroboration_score=score,
            details=details,
        )
    )
    return {
        "artifact_id": art_id,
        "learner_id": learner_id,
        "artifact_type": "github",
        "source_url": url,
        "verification_status": status,
        "verification_mode": mode,
        "corroboration_score": score,
        "claimed_skills": requested_claims,
        "corroborated_skills": details["corroborated_skills"],
        "details": details,
    }


def _evaluate_portfolio_payload(
    *,
    portfolio_url: str,
    project_summaries: list[str],
    projects: list[dict[str, Any]] | None,
    claimed_skills: list[str] | None,
    skills_by_id: dict[str, dict[str, Any]],
) -> tuple[dict[str, Any], str, float, list[str]]:
    primary_url = validate_safe_external_url(portfolio_url)
    parsed_primary = urlparse(primary_url)

    normalized_projects: list[dict[str, Any]] = []
    corpus_parts: list[str] = []
    skill_project_map: dict[str, list[str]] = defaultdict(list)

    for idx, proj in enumerate(projects or [], start=1):
        if not isinstance(proj, dict):
            continue
        p_title, _ = sanitize_untrusted_text(str(proj.get("title") or f"Project {idx}"))
        p_desc, _ = sanitize_untrusted_text(str(proj.get("description") or ""))
        dep_url = str(proj.get("deployed_url") or "").strip()
        repo_url = str(proj.get("repo_url") or "").strip()
        if dep_url:
            dep_url = validate_safe_external_url(dep_url)
        if repo_url:
            repo_url = validate_safe_external_url(repo_url, allowed_hosts={"github.com", "www.github.com", "gitlab.com"})
        screenshot_name = secure_filename(str(proj.get("screenshot_name") or ""))
        if screenshot_name and Path(screenshot_name).suffix.lower() not in _SAFE_SCREENSHOT_EXT:
            raise ValueError("Project screenshot/artifact must be PNG, JPG, WEBP, or PDF.")

        p_skills = _match_skills_in_text(f"{p_title} {p_desc}", skills_by_id)
        for req_s in proj.get("claimed_skills") or []:
            if req_s in skills_by_id and req_s not in p_skills:
                p_skills.append(req_s)
        for sid in p_skills:
            skill_project_map[sid].append(p_title)
        corpus_parts.append(f"{p_title} {p_desc}")
        normalized_projects.append({
            "title": p_title,
            "deployed_url": dep_url or None,
            "repo_url": repo_url or None,
            "description": p_desc,
            "screenshot_name": screenshot_name or None,
            "mapped_skills": sorted(set(p_skills)),
        })

    clean_summaries: list[str] = []
    for raw_s in project_summaries or []:
        s_clean, _ = sanitize_untrusted_text(str(raw_s))
        if s_clean:
            clean_summaries.append(s_clean)
            corpus_parts.append(s_clean)

    combined = " ".join(corpus_parts)
    matched = _match_skills_in_text(combined, skills_by_id)
    for sid in skill_project_map:
        if sid not in matched and sid in skills_by_id:
            matched.append(sid)
    matched = sorted(set(matched))

    requested = [s for s in (claimed_skills or matched) if s in skills_by_id]
    overlap = sorted(set(requested) & set(matched))
    project_count = max(len(normalized_projects), len(clean_summaries))
    deployed_count = sum(1 for p in normalized_projects if p.get("deployed_url") or p.get("screenshot_name"))

    if overlap and len(overlap) == len(requested) and project_count >= 1:
        status = "verified"
        score = round(min(0.95, 0.65 + 0.08 * project_count + 0.05 * deployed_count), 3)
    elif matched:
        status = "partial"
        score = round(min(0.7, 0.45 + 0.05 * deployed_count), 3)
    else:
        status = "unverified"
        score = 0.15

    details = {
        "domain": parsed_primary.netloc,
        "project_count": project_count,
        "deployed_or_visual_artifacts": deployed_count,
        "projects": normalized_projects,
        "project_summaries": clean_summaries,
        "skill_project_map": dict(skill_project_map),
        "corroborated_skills": matched,
        "editable_payload": {
            "portfolio_url": primary_url,
            "project_summaries": clean_summaries,
            "projects": normalized_projects,
            "claimed_skills": requested,
        },
        "verification_note": "Portfolio URL safety, deployed links, screenshots metadata, and skill alignment checked; practical defence recommended.",
    }
    return details, status, score, requested


def verify_portfolio_claim(
    conn: Connection,
    *,
    learner_id: str,
    portfolio_url: str,
    project_summaries: list[str],
    claimed_skills: list[str] | None = None,
    projects: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Validate portfolio/deployed URLs safely and map project descriptions & artifacts to skills."""
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()
    }
    details, status, score, requested = _evaluate_portfolio_payload(
        portfolio_url=portfolio_url,
        project_summaries=project_summaries,
        projects=projects,
        claimed_skills=claimed_skills,
        skills_by_id=skills_by_id,
    )
    details["submitted_at"] = _now_iso()
    details["retry_count"] = 0

    art_id = f"ART-{uuid.uuid4().hex[:12]}"
    conn.execute(
        db.verification_artifacts.insert().values(
            id=art_id,
            learner_id=learner_id,
            artifact_type="portfolio",
            title=f"Portfolio ({details['domain']})",
            source_url=portfolio_url.strip(),
            claimed_skills=requested,
            verification_status=status,
            verification_mode="url_metadata_check",
            corroboration_score=score,
            details=details,
        )
    )
    return {
        "artifact_id": art_id,
        "learner_id": learner_id,
        "artifact_type": "portfolio",
        "source_url": portfolio_url.strip(),
        "verification_status": status,
        "verification_mode": "url_metadata_check",
        "corroboration_score": score,
        "claimed_skills": requested,
        "corroborated_skills": details["corroborated_skills"],
        "details": details,
    }


def _evaluate_certificate_payload(
    conn: Connection,
    *,
    learner_id: str,
    title: str,
    issuer: str,
    skill_ids: list[str],
    credential_id: str | None,
    certificate_url: str | None,
    issue_date: str | None,
    expiry_date: str | None,
    uploaded_metadata: dict[str, Any] | None,
    trusted_keys: dict[str, str] | None,
    exclude_artifact_id: str | None = None,
) -> tuple[dict[str, Any], str, str, float, list[str]]:
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name)).mappings()
    }
    valid_skills = [s for s in (skill_ids or []) if s in skills_by_id]
    clean_title, _ = sanitize_untrusted_text(title)
    clean_issuer, _ = sanitize_untrusted_text(issuer)
    safe_url = validate_safe_external_url(certificate_url) if (certificate_url or "").strip() else None

    mode = "external_metadata_check"
    status = "pending"
    score = 0.2
    explainable_decision = (
        "Certificate uploaded/submitted as self-reported evidence. External certificates are NEVER marked independently verified without cryptographic signature or human reviewer verification."
    )

    canonical_digest = hashlib.sha256(
        f"{clean_issuer.lower()}:{clean_title.lower()}:{(credential_id or '').strip().lower()}:{(safe_url or '').lower()}".encode("utf-8")
    ).hexdigest()[:16]

    # Hash map / scan for duplicate certificates for the same learner
    existing_certs = [
        dict(r)
        for r in conn.execute(
            select(db.verification_artifacts).where(
                db.verification_artifacts.c.learner_id == learner_id,
                db.verification_artifacts.c.artifact_type == "certificate",
            )
        ).mappings()
    ]
    seen_by_cred: dict[str, str] = {}
    seen_by_digest: dict[str, str] = {}
    for row in existing_certs:
        if exclude_artifact_id and row["id"] == exclude_artifact_id:
            continue
        det = row.get("details") or {}
        if det.get("credential_id"):
            seen_by_cred[str(det["credential_id"]).strip().lower()] = row["id"]
        if det.get("digest"):
            seen_by_digest[str(det["digest"])] = row["id"]

    duplicate_id = None
    if credential_id and credential_id.strip().lower() in seen_by_cred:
        duplicate_id = seen_by_cred[credential_id.strip().lower()]
    elif canonical_digest in seen_by_digest:
        duplicate_id = seen_by_digest[canonical_digest]

    is_expired = False
    if expiry_date and re.fullmatch(r"\d{4}-\d{2}-\d{2}", expiry_date.strip()):
        today_str = datetime.now(timezone.utc).date().isoformat()
        is_expired = expiry_date.strip() < today_str

    details: dict[str, Any] = {
        "issuer": clean_issuer,
        "credential_id": credential_id,
        "issue_date": issue_date,
        "expiry_date": expiry_date,
        "digest": canonical_digest,
        "duplicate_detected": bool(duplicate_id),
        "duplicate_artifact_id": duplicate_id,
        "uploaded_metadata": uploaded_metadata,
        "editable_payload": {
            "title": clean_title,
            "issuer": clean_issuer,
            "skill_ids": valid_skills,
            "credential_id": credential_id,
            "certificate_url": safe_url,
            "issue_date": issue_date,
            "expiry_date": expiry_date,
        },
    }

    if credential_id and credential_id.startswith("CRED-"):
        row = conn.execute(select(db.credentials).where(db.credentials.c.id == credential_id)).mappings().one_or_none()
        if row is not None and trusted_keys is not None:
            submitted = {**dict(row["signed_payload"]), "signature": row["signature"]}
            res = verify_submitted_credential(conn, submitted, trusted_keys=trusted_keys)
            mode = "ed25519_passport"
            if res["valid"]:
                status = "verified"
                score = 1.0
                explainable_decision = "Cryptographically verified against Beyond Binary Ed25519 issuer registry."
                if row["skill_id"] not in valid_skills:
                    valid_skills.append(row["skill_id"])
            elif res.get("expired"):
                status = "expired"
                score = 0.0
                explainable_decision = "Ed25519 credential is cryptographically expired."
            else:
                status = "contested"
                score = 0.0
                explainable_decision = "Credential failed Ed25519 verification or is revoked."
            details["ed25519_verification"] = res
        else:
            status = "unverifiable"
            score = 0.0
            explainable_decision = "Submitted Beyond Binary credential ID was not found in the local registry."
    elif is_expired:
        status = "expired"
        score = 0.0
        explainable_decision = f"Certificate expired on {expiry_date}."
    elif safe_url and clean_issuer:
        parsed = urlparse(safe_url)
        status = "partial"
        score = 0.6
        details["certificate_domain"] = parsed.netloc
        explainable_decision = (
            f"External verification URL on {parsed.netloc} recorded with issuer metadata; awaiting manual reviewer or assessment corroboration."
        )
    elif uploaded_metadata or (credential_id and clean_issuer):
        status = "pending"
        score = 0.25
        explainable_decision = (
            "Certificate document metadata extracted and queued as 'pending' manual review. File upload alone never verifies competence."
        )
    else:
        status = "unverifiable"
        score = 0.1
        explainable_decision = "Neither an official verification URL, credential ID, nor uploaded certificate document was provided."

    details["explainable_decision"] = explainable_decision
    return details, mode, status, score, valid_skills


def verify_certificate_claim(
    conn: Connection,
    *,
    learner_id: str,
    title: str,
    issuer: str,
    skill_ids: list[str],
    credential_id: str | None = None,
    certificate_url: str | None = None,
    issue_date: str | None = None,
    expiry_date: str | None = None,
    uploaded_metadata: dict[str, Any] | None = None,
    trusted_keys: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Verify an Ed25519 Beyond Binary credential or record/classify an external certificate submission."""
    details, mode, status, score, valid_skills = _evaluate_certificate_payload(
        conn,
        learner_id=learner_id,
        title=title,
        issuer=issuer,
        skill_ids=skill_ids,
        credential_id=credential_id,
        certificate_url=certificate_url,
        issue_date=issue_date,
        expiry_date=expiry_date,
        uploaded_metadata=uploaded_metadata,
        trusted_keys=trusted_keys,
    )
    details["submitted_at"] = _now_iso()
    details["retry_count"] = 0

    art_id = f"ART-{uuid.uuid4().hex[:12]}"
    conn.execute(
        db.verification_artifacts.insert().values(
            id=art_id,
            learner_id=learner_id,
            artifact_type="certificate",
            title=title.strip(),
            source_url=details["editable_payload"]["certificate_url"],
            claimed_skills=valid_skills,
            verification_status=status,
            verification_mode=mode,
            corroboration_score=score,
            details=details,
        )
    )
    return {
        "artifact_id": art_id,
        "learner_id": learner_id,
        "artifact_type": "certificate",
        "title": title.strip(),
        "verification_status": status,
        "verification_mode": mode,
        "corroboration_score": score,
        "claimed_skills": valid_skills,
        "details": details,
    }


def update_artifact_submission(
    conn: Connection,
    *,
    artifact_id: str,
    learner_id: str,
    payload: dict[str, Any],
    trusted_keys: dict[str, str] | None = None,
) -> dict[str, Any]:
    """Allow an owning learner to edit and retry a GitHub, portfolio, or certificate verification artifact."""
    row = conn.execute(select(db.verification_artifacts).where(db.verification_artifacts.c.id == artifact_id)).mappings().one_or_none()
    if row is None:
        raise KeyError("Artifact not found.")
    if row["learner_id"] != learner_id:
        raise PermissionError("Cannot modify another learner's artifact.")

    art_type = row["artifact_type"]
    prev_details = dict(row.get("details") or {})
    retry_count = int(prev_details.get("retry_count", 0)) + 1
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category, db.skills.c.aliases)).mappings()
    }

    if art_type == "github":
        github_url = str(payload.get("github_url") or row["source_url"] or "")
        url = validate_safe_external_url(github_url, allowed_hosts={"github.com", "www.github.com"})
        m = _GITHUB_URL_RE.match(url)
        if not m:
            raise ValueError("Invalid GitHub URL.")
        owner, repo = m.group(1), m.group(2)
        details, mode, status, score, claimed = _evaluate_github_manifest(
            owner=owner,
            repo=repo,
            url=url,
            claimed_skills=payload.get("claimed_skills") or row.get("claimed_skills"),
            repo_manifest=payload.get("repo_manifest") or (prev_details.get("editable_payload") or {}).get("repo_manifest"),
            fetch_live=bool(payload.get("fetch_live", False)),
            external_consent_granted=bool(payload.get("external_consent_granted", False)),
            skills_by_id=skills_by_id,
        )
        title = f"GitHub: {owner}/{repo}" if repo else f"GitHub Profile: {owner}"
        source_url = url
    elif art_type == "portfolio":
        portfolio_url = str(payload.get("portfolio_url") or row["source_url"] or "")
        details, status, score, claimed = _evaluate_portfolio_payload(
            portfolio_url=portfolio_url,
            project_summaries=payload.get("project_summaries") or prev_details.get("project_summaries") or [],
            projects=payload.get("projects") or prev_details.get("projects"),
            claimed_skills=payload.get("claimed_skills") or row.get("claimed_skills"),
            skills_by_id=skills_by_id,
        )
        mode = "url_metadata_check"
        title = f"Portfolio ({details['domain']})"
        source_url = portfolio_url.strip()
    elif art_type == "certificate":
        prev_ed = prev_details.get("editable_payload") or {}
        title = str(payload.get("title") or row["title"]).strip()
        issuer = str(payload.get("issuer") or prev_details.get("issuer") or "").strip()
        if not title or not issuer:
            raise ValueError("title and issuer are required.")
        details, mode, status, score, claimed = _evaluate_certificate_payload(
            conn,
            learner_id=learner_id,
            title=title,
            issuer=issuer,
            skill_ids=payload.get("skill_ids") or row.get("claimed_skills") or [],
            credential_id=payload.get("credential_id", prev_ed.get("credential_id")),
            certificate_url=payload.get("certificate_url", prev_ed.get("certificate_url")),
            issue_date=payload.get("issue_date", prev_ed.get("issue_date")),
            expiry_date=payload.get("expiry_date", prev_ed.get("expiry_date")),
            uploaded_metadata=prev_details.get("uploaded_metadata"),
            trusted_keys=trusted_keys,
            exclude_artifact_id=artifact_id,
        )
        source_url = details["editable_payload"]["certificate_url"]
    else:
        raise ValueError(f"Unsupported artifact type '{art_type}'.")

    details["retry_count"] = retry_count
    details["submitted_at"] = prev_details.get("submitted_at") or _now_iso()
    details["updated_at"] = _now_iso()

    conn.execute(
        db.verification_artifacts.update()
        .where(db.verification_artifacts.c.id == artifact_id)
        .values(
            title=title,
            source_url=source_url,
            claimed_skills=claimed,
            verification_status=status,
            verification_mode=mode,
            corroboration_score=score,
            details=details,
        )
    )
    return {
        "artifact_id": artifact_id,
        "learner_id": learner_id,
        "artifact_type": art_type,
        "title": title,
        "source_url": source_url,
        "verification_status": status,
        "verification_mode": mode,
        "corroboration_score": score,
        "claimed_skills": claimed,
        "details": details,
    }


def review_artifact(
    conn: Connection,
    *,
    artifact_id: str,
    reviewer_id: str,
    decision: str,
    feedback: str,
) -> dict[str, Any]:
    """Record a manual human reviewer decision & feedback on a verification artifact."""
    dec = (decision or "").strip().lower()
    if dec not in _VALID_REVIEW_DECISIONS:
        raise ValueError(f"decision must be one of: {', '.join(sorted(_VALID_REVIEW_DECISIONS))}.")
    row = conn.execute(select(db.verification_artifacts).where(db.verification_artifacts.c.id == artifact_id)).mappings().one_or_none()
    if row is None:
        raise KeyError("Artifact not found.")

    details = dict(row.get("details") or {})
    clean_feedback, _ = sanitize_untrusted_text(feedback)
    details["human_review"] = {
        "reviewer_id": reviewer_id,
        "decision": dec,
        "feedback": clean_feedback,
        "reviewed_at": _now_iso(),
    }
    score_map = {"verified": 0.95, "pending": 0.25, "rejected": 0.0, "unverifiable": 0.05}
    conn.execute(
        db.verification_artifacts.update()
        .where(db.verification_artifacts.c.id == artifact_id)
        .values(
            verification_status=dec,
            corroboration_score=score_map[dec],
            details=details,
        )
    )
    return {
        "artifact_id": artifact_id,
        "learner_id": row["learner_id"],
        "verification_status": dec,
        "human_review": details["human_review"],
    }


def classify_learner_claims(conn: Connection, learner_id: str) -> dict[str, Any]:
    """Classify every claimed skill for a learner into clear self-reported vs corroborated vs verified states."""
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()
    }

    claimed_set = set(conn.scalars(select(db.claims.c.skill_id).where(db.claims.c.learner_id == learner_id)))
    latest_resume = conn.execute(
        select(db.resumes.c.id).where(db.resumes.c.learner_id == learner_id).order_by(db.resumes.c.created_at.desc()).limit(1)
    ).scalar_one_or_none()
    excerpts: dict[str, str] = {}
    match_types: dict[str, str] = {}
    if latest_resume:
        for r in conn.execute(
            select(db.resume_skills.c.skill_id, db.resume_skills.c.excerpt, db.resume_skills.c.match_type)
            .where(db.resume_skills.c.resume_id == latest_resume)
        ).mappings():
            claimed_set.add(r["skill_id"])
            excerpts[r["skill_id"]] = r["excerpt"]
            match_types[r["skill_id"]] = r["match_type"]

    ev_map = {
        r["skill_id"]: dict(r)
        for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()
    }
    artifacts = [
        dict(r)
        for r in conn.execute(
            select(db.verification_artifacts)
            .where(db.verification_artifacts.c.learner_id == learner_id)
            .order_by(db.verification_artifacts.c.created_at.desc())
        ).mappings()
    ]

    classified: list[dict[str, Any]] = []
    for sid in sorted(claimed_set | set(ev_map.keys())):
        if sid not in skills_by_id:
            continue
        ev = ev_map.get(sid)
        corrob_types = [
            a["artifact_type"]
            for a in artifacts
            if sid in (a.get("claimed_skills") or []) and a["verification_status"] in {"verified", "partial"}
        ]
        contested = any(
            sid in (a.get("claimed_skills") or []) and a["verification_status"] in {"contested", "rejected"}
            for a in artifacts
        )
        independently_verified = bool(ev and int(ev["estimated_level"]) >= 1)

        if independently_verified:
            cls = "verified_by_assessment"
            conf = float(ev["confidence"])
            evidence_tier = "independently_verified"
        elif contested:
            cls = "contested_claim"
            conf = 0.15
            evidence_tier = "contested"
        elif "github" in corrob_types:
            cls = "github_corroborated"
            conf = 0.65
            evidence_tier = "artifact_corroborated"
        elif "certificate" in corrob_types:
            cls = "certificate_corroborated"
            conf = 0.6
            evidence_tier = "artifact_corroborated"
        elif "portfolio" in corrob_types:
            cls = "portfolio_corroborated"
            conf = 0.55
            evidence_tier = "artifact_corroborated"
        else:
            cls = "unverified_claim"
            conf = 0.2
            evidence_tier = "self_reported"

        classified.append({
            "skill_id": sid,
            "skill_name": skills_by_id[sid]["name"],
            "category": skills_by_id[sid]["category"],
            "classification": cls,
            "evidence_tier": evidence_tier,
            "independently_verified": independently_verified,
            "self_reported": sid in claimed_set,
            "match_type": match_types.get(sid),
            "confidence": round(conf, 2),
            "assessed_level": int(ev["estimated_level"]) if ev else 0,
            "corroborations": sorted(set(corrob_types)),
            "resume_excerpt": excerpts.get(sid),
        })

    return {
        "learner_id": learner_id,
        "claims": classified,
        "artifacts": [
            {
                "artifact_id": a["id"],
                "artifact_type": a["artifact_type"],
                "title": a["title"],
                "source_url": a["source_url"],
                "verification_status": a["verification_status"],
                "verification_mode": a["verification_mode"],
                "corroboration_score": a["corroboration_score"],
                "claimed_skills": a["claimed_skills"],
                "details": a.get("details") or {},
                "created_at": a["created_at"].isoformat() if hasattr(a["created_at"], "isoformat") else str(a["created_at"]),
            }
            for a in artifacts
        ],
    }


def start_project_defence(
    conn: Connection,
    *,
    learner_id: str,
    project_title: str,
    project_summary: str,
    claimed_skills: list[str],
    artifact_id: str | None = None,
    language: str = "en",
) -> dict[str, Any]:
    """Generate targeted evidence-anchored defence questions for a submitted project & artifact."""
    lang = language if language in _DEFENCE_TEMPLATES else "en"
    tpl = _DEFENCE_TEMPLATES[lang]
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.aliases)).mappings()
    }

    evidence_terms: list[str] = []
    evidence_note = "submitted project summary"
    artifact_details: dict[str, Any] = {}
    if artifact_id:
        art = conn.execute(
            select(db.verification_artifacts).where(
                db.verification_artifacts.c.id == artifact_id,
                db.verification_artifacts.c.learner_id == learner_id,
            )
        ).mappings().one_or_none()
        if art is not None:
            artifact_details = dict(art.get("details") or {})
            langs = artifact_details.get("detected_languages") or []
            deps = artifact_details.get("dependencies") or []
            files = artifact_details.get("files_analyzed") or []
            evidence_note = ", ".join(filter(None, [
                art["title"],
                f"languages: {', '.join(langs[:3])}" if langs else "",
                f"deps: {', '.join(deps[:4])}" if deps else "",
                f"files: {', '.join(files[:3])}" if files else "",
            ]))
            evidence_terms.extend([str(x).lower() for x in (langs + deps + files)[:8]])

    valid_skills = [s for s in (claimed_skills or []) if s in skills_by_id]
    if not valid_skills:
        # Rank top matching skills using TF-IDF + cosine similarity against submitted project evidence
        corpus = [f"{sk['name']} {sk.get('aliases', '')}" for _, sk in sorted(skills_by_id.items())]
        sims = compute_tfidf_similarity(f"{project_title} {project_summary} {' '.join(evidence_terms)}", corpus)
        ranked = sorted(zip(sorted(skills_by_id.keys()), sims), key=lambda x: (-x[1], x[0]))
        valid_skills = [sid for sid, _ in ranked[:2]] or ["S01"]

    primary = skills_by_id[valid_skills[0]]["name"]
    secondary = skills_by_id[valid_skills[1]]["name"] if len(valid_skills) > 1 else "system design"
    clean_title, _ = sanitize_untrusted_text(project_title)
    clean_summary, _ = sanitize_untrusted_text(project_summary)

    questions = [
        {
            "question_id": "PDQ1",
            "skill_id": valid_skills[0],
            "focus": "architecture_and_individual_contribution",
            "prompt": tpl["q1"].format(title=clean_title, evidence_note=evidence_note, primary=primary),
            "expected_evidence": ["architecture", "data", "flow", "endpoint", "function", "built", "designed", *evidence_terms[:3]],
        },
        {
            "question_id": "PDQ2",
            "skill_id": valid_skills[0],
            "focus": "failure_mode_and_debugging",
            "prompt": tpl["q2"].format(title=clean_title, primary=primary),
            "expected_evidence": ["edge case", "error", "test", "bug", "validation", "fix"],
        },
        {
            "question_id": "PDQ3",
            "skill_id": valid_skills[1] if len(valid_skills) > 1 else valid_skills[0],
            "focus": "tradeoff_and_scaling",
            "prompt": tpl["q3"].format(title=clean_title, secondary=secondary),
            "expected_evidence": ["bottleneck", "index", "cache", "tradeoff", "latency", "query"],
        },
    ]

    defence_id = f"DEF-{uuid.uuid4().hex[:12]}"
    conn.execute(
        db.project_defences.insert().values(
            id=defence_id,
            learner_id=learner_id,
            artifact_id=artifact_id,
            project_title=clean_title,
            project_summary=clean_summary,
            claimed_skills=valid_skills,
            questions=questions,
            answers={},
            evaluation={"language": lang, "evidence_note": evidence_note, "ai_generated": True},
            status="in_progress",
            receipt_id=None,
        )
    )
    return {
        "defence_id": defence_id,
        "learner_id": learner_id,
        "artifact_id": artifact_id,
        "language": lang,
        "evidence_note": evidence_note,
        "project_title": clean_title,
        "claimed_skills": valid_skills,
        "status": "in_progress",
        "questions": [{k: q[k] for k in ("question_id", "skill_id", "focus", "prompt")} for q in questions],
    }


def follow_up_project_defence(
    conn: Connection,
    *,
    defence_id: str,
    learner_id: str,
    initial_answers: dict[str, str],
) -> dict[str, Any]:
    """Evaluate draft defence answers and generate an evidence-targeted contextual follow-up question."""
    row = conn.execute(select(db.project_defences).where(db.project_defences.c.id == defence_id)).mappings().one_or_none()
    if row is None or row["learner_id"] != learner_id:
        raise ValueError("Project defence session not found.")

    evaluator = get_evaluator()
    lang = (row.get("evaluation") or {}).get("language", "en")
    tpl = _DEFENCE_TEMPLATES[lang if lang in _DEFENCE_TEMPLATES else "en"]
    skills_by_id = {r["id"]: r["name"] for r in conn.execute(select(db.skills.c.id, db.skills.c.name)).mappings()}

    questions = list(row["questions"] or [])
    weakest_q = questions[0] if questions else {"question_id": "PDQ1", "skill_id": "S01", "prompt": row["project_title"], "expected_evidence": []}
    lowest_score = 99
    weakest_missing: list[str] = ["concrete test & edge-case handling"]

    for q in questions:
        qid = q["question_id"]
        ans = str((initial_answers or {}).get(qid, "")).strip()
        if not ans:
            weakest_q = q
            lowest_score = 0
            weakest_missing = q.get("expected_evidence", ["implementation detail"])[:2]
            break
        ev = evaluator.evaluate(
            prompt=q["prompt"],
            answer=ans,
            expected_evidence=q.get("expected_evidence") or [],
            difficulty=0.3,
            rubric={"0": "Missing", "2": "Partial", "3": "Solid", "4": "Strong engineering depth"},
            language="en",
            challenge_type="design",
        )
        if int(ev["score"]) < lowest_score:
            lowest_score = int(ev["score"])
            weakest_q = q
            weakest_missing = ev.get("missing_understanding") or ["architectural tradeoff or failure recovery"]

    followup_id = "PDQ_FOLLOWUP"
    focus_skill_name = skills_by_id.get(weakest_q["skill_id"], weakest_q["skill_id"])
    followup_q = {
        "question_id": followup_id,
        "skill_id": weakest_q["skill_id"],
        "focus": "contextual_evidence_followup",
        "prompt": tpl["fu"].format(
            focus_skill=focus_skill_name,
            missing=", ".join(weakest_missing[:2]),
            title=row["project_title"],
        ),
        "expected_evidence": list(weakest_missing[:4]) + ["input", "output", "test", "error"],
    }
    if not any(q["question_id"] == followup_id for q in questions):
        questions.append(followup_q)
    else:
        questions = [followup_q if q["question_id"] == followup_id else q for q in questions]

    conn.execute(
        db.project_defences.update()
        .where(db.project_defences.c.id == defence_id)
        .values(questions=questions, answers=initial_answers)
    )
    return {
        "defence_id": defence_id,
        "targeted_skill_id": weakest_q["skill_id"],
        "missing_evidence_identified": weakest_missing,
        "follow_up_question": {k: followup_q[k] for k in ("question_id", "skill_id", "focus", "prompt")},
    }


def submit_project_defence(
    conn: Connection,
    *,
    defence_id: str,
    learner_id: str,
    answers: dict[str, str],
) -> dict[str, Any]:
    """Evaluate Project Defence responses and mint an Evidence Receipt (AI report separated from human review)."""
    row = conn.execute(select(db.project_defences).where(db.project_defences.c.id == defence_id)).mappings().one_or_none()
    if row is None or row["learner_id"] != learner_id:
        raise ValueError("Project defence session not found.")

    evaluator = get_evaluator()
    questions = row["questions"] or []
    prev_eval = dict(row.get("evaluation") or {})
    per_question: list[dict[str, Any]] = []
    scores: list[int] = []
    claims_needing_evidence: list[dict[str, Any]] = []

    for q in questions:
        qid = q["question_id"]
        # Optional follow-up question only penalized if answered or if no answer is empty and it's a core question
        ans = str((answers or {}).get(qid, "")).strip()
        if qid == "PDQ_FOLLOWUP" and not ans:
            continue
        if not ans:
            per_question.append({"question_id": qid, "skill_id": q.get("skill_id"), "score": 0, "feedback": "No answer provided."})
            scores.append(0)
            claims_needing_evidence.append({"skill_id": q.get("skill_id"), "reason": f"Missing response to {qid}."})
            continue
        ev = evaluator.evaluate(
            prompt=q["prompt"],
            answer=ans,
            expected_evidence=q.get("expected_evidence") or [],
            difficulty=0.3,
            rubric={"0": "Missing", "2": "Partial", "3": "Solid", "4": "Strong engineering depth"},
            language="en",
            challenge_type="design",
        )
        per_question.append({
            "question_id": qid,
            "skill_id": q["skill_id"],
            "score": ev["score"],
            "confidence": ev["confidence"],
            "explanation": ev["explanation"],
            "strengths": ev.get("strengths", []),
            "missing_understanding": ev.get("missing_understanding", []),
        })
        scores.append(int(ev["score"]))
        if int(ev["score"]) < 2 or ev.get("missing_understanding"):
            claims_needing_evidence.append({
                "skill_id": q["skill_id"],
                "question_id": qid,
                "reason": "; ".join(ev.get("missing_understanding") or ["Further concrete implementation evidence requested."]),
            })

    avg_score = round(sum(scores) / max(1, len(scores)), 2)
    proficiency = max(0, min(4, int(round(avg_score))))
    confidence = round(min(0.95, 0.45 + 0.12 * avg_score), 3)
    primary_skill = (row["claimed_skills"] or ["S01"])[0]

    receipt = issue_evidence_receipt(
        conn,
        learner_id=learner_id,
        skill_id=primary_skill,
        source_type="project_defence",
        source_id=defence_id,
        prompt_text=f"Project Defence: {row['project_title']}",
        response_text=json.dumps(answers, sort_keys=True),
        proficiency_level=proficiency,
        confidence=confidence,
        rubric_breakdown={"per_question": per_question, "average_score": avg_score},
        evaluator_version=EVALUATOR_VERSION,
        explanation=f"Project defence '{row['project_title']}' evaluated across {len(per_question)} architectural, contribution, & debugging probes.",
        evidence_count=len(per_question),
    )

    evaluation = {
        "language": prev_eval.get("language", "en"),
        "evidence_note": prev_eval.get("evidence_note", "submitted project summary"),
        "ai_generated": True,
        "average_score": avg_score,
        "proficiency_level": proficiency,
        "confidence": confidence,
        "per_question": per_question,
        "claims_needing_evidence": claims_needing_evidence,
        "passed": avg_score >= 2.0,
        "human_review": prev_eval.get("human_review"),
    }
    conn.execute(
        db.project_defences.update()
        .where(db.project_defences.c.id == defence_id)
        .values(answers=answers, evaluation=evaluation, status="completed", receipt_id=receipt["receipt_id"])
    )
    return {
        "defence_id": defence_id,
        "status": "completed",
        "evaluation": evaluation,
        "receipt": receipt,
    }


def review_project_defence(
    conn: Connection,
    *,
    defence_id: str,
    reviewer_id: str,
    decision: str,
    notes: str,
) -> dict[str, Any]:
    """Attach a human reviewer decision separately from the AI-generated defence assessment."""
    dec = (decision or "").strip().lower()
    if dec not in {"confirmed", "more_evidence_requested", "overturned"}:
        raise ValueError("decision must be 'confirmed', 'more_evidence_requested', or 'overturned'.")
    row = conn.execute(select(db.project_defences).where(db.project_defences.c.id == defence_id)).mappings().one_or_none()
    if row is None:
        raise KeyError("Project defence session not found.")
    eval_obj = dict(row.get("evaluation") or {})
    clean_notes, _ = sanitize_untrusted_text(notes)
    eval_obj["human_review"] = {
        "reviewer_id": reviewer_id,
        "decision": dec,
        "notes": clean_notes,
        "reviewed_at": _now_iso(),
    }
    conn.execute(
        db.project_defences.update()
        .where(db.project_defences.c.id == defence_id)
        .values(evaluation=eval_obj)
    )
    return {"defence_id": defence_id, "learner_id": row["learner_id"], "human_review": eval_obj["human_review"]}


def list_project_defences(conn: Connection, learner_id: str) -> list[dict[str, Any]]:
    """Return full Project Defence session history (AI report separated from human review)."""
    rows = conn.execute(
        select(db.project_defences)
        .where(db.project_defences.c.learner_id == learner_id)
        .order_by(db.project_defences.c.created_at.desc())
    ).mappings()
    out: list[dict[str, Any]] = []
    for r in rows:
        ev = dict(r.get("evaluation") or {})
        out.append({
            "defence_id": r["id"],
            "learner_id": r["learner_id"],
            "artifact_id": r["artifact_id"],
            "project_title": r["project_title"],
            "project_summary": r["project_summary"],
            "claimed_skills": r["claimed_skills"],
            "status": r["status"],
            "receipt_id": r["receipt_id"],
            "questions": [{k: q[k] for k in ("question_id", "skill_id", "focus", "prompt") if k in q} for q in (r.get("questions") or [])],
            "answers": r.get("answers") or {},
            "ai_evaluation": {k: v for k, v in ev.items() if k != "human_review"},
            "human_review": ev.get("human_review"),
            "created_at": r["created_at"].isoformat() if hasattr(r["created_at"], "isoformat") else str(r["created_at"]),
        })
    return out


def get_claim_to_evidence_dashboard(conn: Connection, learner_id: str, *, role_id: str | None = None) -> dict[str, Any]:
    """
    Build the Unified Claim-to-Evidence Dashboard powered by:
    - Hash maps & sets: duplicate detection & alias/status classification
    - Inverted Index: O(1) lookup from skill_id & artifact_type -> artifact IDs
    - Claim-to-Skill-to-Evidence Directed Graph + DFS provenance traversal
    - TF-IDF + Cosine Similarity: artifact alignment against target role requirements
    - Min-Heap Priority Queue (`heapq`): outstanding verification tasks with explainable evidence reasons
    """
    classified_bundle = classify_learner_claims(conn, learner_id)
    claims = classified_bundle["claims"]
    artifacts = classified_bundle["artifacts"]
    defences = list_project_defences(conn, learner_id)

    learner_row = conn.execute(select(db.learners.c.target_role).where(db.learners.c.id == learner_id)).mappings().one_or_none()
    effective_role = role_id or (learner_row["target_role"] if learner_row else "J01")
    role_reqs = [
        dict(r)
        for r in conn.execute(
            select(db.requirements.c.skill_id, db.skills.c.name, db.requirements.c.min_level)
            .select_from(db.requirements.join(db.skills, db.requirements.c.skill_id == db.skills.c.id))
            .where(db.requirements.c.role_id == effective_role)
        ).mappings()
    ]
    req_skill_ids = {r["skill_id"] for r in role_reqs}
    role_query = " ".join(f"{r['name']} {r['skill_id']}" for r in role_reqs) or "python sql api testing"

    # 1. Inverted Index over verification artifacts + TF-IDF Cosine Similarity vs target role
    inverted_index_by_skill: dict[str, list[str]] = defaultdict(list)
    inverted_index_by_type: dict[str, list[str]] = defaultdict(list)
    art_docs = [
        f"{a['title']} {a['artifact_type']} {' '.join(a.get('claimed_skills') or [])} {json.dumps(a.get('details') or {})}"
        for a in artifacts
    ]
    tfidf_scores = compute_tfidf_similarity(role_query, art_docs)
    for a, sim in zip(artifacts, tfidf_scores):
        a["role_relevance_cosine"] = sim
        inverted_index_by_type[a["artifact_type"]].append(a["artifact_id"])
        for sid in a.get("claimed_skills") or []:
            inverted_index_by_skill[sid].append(a["artifact_id"])

    # 2. Evidence Receipts & Proof Freshness
    receipts = [
        dict(r)
        for r in conn.execute(
            select(db.evidence_receipts)
            .where(db.evidence_receipts.c.learner_id == learner_id)
            .order_by(db.evidence_receipts.c.created_at.desc())
        ).mappings()
    ]
    skill_evidence = {
        r["skill_id"]: dict(r)
        for r in conn.execute(select(db.learner_skills).where(db.learner_skills.c.learner_id == learner_id)).mappings()
    }
    skills_by_id = {
        r["id"]: dict(r)
        for r in conn.execute(select(db.skills.c.id, db.skills.c.name, db.skills.c.category)).mappings()
    }
    creds = [
        dict(r)
        for r in conn.execute(
            select(db.credentials, db.verification.c.revoked)
            .select_from(db.credentials.join(db.verification, db.credentials.c.id == db.verification.c.credential_id))
            .where(db.credentials.c.learner_id == learner_id)
        ).mappings()
    ]
    creds_by_skill: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for c in creds:
        creds_by_skill[c["skill_id"]].append(c)
    freshness = prioritize_freshness_queue(
        skill_evidence,
        required_skill_ids=req_skill_ids,
        credentials_by_skill=creds_by_skill,
        skills_by_id=skills_by_id,
    )

    # 3. Directed Claim-to-Skill-to-Evidence Graph + Iterative DFS Traversal
    adj: dict[str, list[str]] = defaultdict(list)
    for cl in claims:
        sid = cl["skill_id"]
        if cl["self_reported"]:
            adj[f"RESUME:{sid}"].append(f"SKILL:{sid}")
        for aid in inverted_index_by_skill.get(sid, []):
            adj[f"ART:{aid}"].append(f"SKILL:{sid}")
    for rc in receipts:
        if rc.get("skill_id"):
            adj[f"SKILL:{rc['skill_id']}"].append(f"RCP:{rc['id']}")
    for c in creds:
        if not c.get("revoked"):
            adj[f"SKILL:{c['skill_id']}"].append(f"CRED:{c['id']}")
            adj[f"CRED:{c['id']}"].append(f"ROLE:{effective_role}")

    provenance_chains: list[dict[str, Any]] = []
    for cl in claims[:15]:
        sid = cl["skill_id"]
        start_nodes = [f"ART:{aid}" for aid in inverted_index_by_skill.get(sid, [])]
        if cl["self_reported"]:
            start_nodes.append(f"RESUME:{sid}")
        visited: set[str] = set()
        stack = list(start_nodes)
        reached: list[str] = []
        while stack:
            cur = stack.pop()
            if cur in visited:
                continue
            visited.add(cur)
            reached.append(cur)
            for nxt in adj.get(cur, []):
                if nxt not in visited:
                    stack.append(nxt)
        provenance_chains.append({
            "skill_id": sid,
            "skill_name": cl["skill_name"],
            "classification": cl["classification"],
            "dfs_nodes": reached,
            "has_receipt": any(n.startswith("RCP:") for n in reached),
            "has_passport_credential": any(n.startswith("CRED:") for n in reached),
        })

    # 4. Priority Queue (Min-Heap) of Outstanding Verification Tasks with supporting evidence
    pq: list[tuple[int, int, str, dict[str, Any]]] = []
    seq = 0
    for a in artifacts:
        if a["verification_status"] in {"expired", "contested", "rejected", "unverifiable"}:
            seq += 1
            heapq.heappush(pq, (
                0,
                seq,
                a["artifact_id"],
                {
                    "task_id": f"TASK-{a['artifact_id']}",
                    "priority": "urgent",
                    "category": f"artifact_{a['verification_status']}",
                    "title": f"Resolve {a['artifact_type']} '{a['title']}' ({a['verification_status']})",
                    "supporting_evidence": (a.get("details") or {}).get("explainable_decision") or "Artifact requires edit/retry or reviewer clarification.",
                    "route": "/journey",
                    "artifact_id": a["artifact_id"],
                },
            ))
        elif a["verification_status"] == "pending":
            seq += 1
            heapq.heappush(pq, (
                1,
                seq,
                a["artifact_id"],
                {
                    "task_id": f"TASK-{a['artifact_id']}",
                    "priority": "high",
                    "category": "pending_verification",
                    "title": f"Corroborate pending {a['artifact_type']} '{a['title']}'",
                    "supporting_evidence": "Submitted artifact is awaiting external verification or Project Defence.",
                    "route": "/journey",
                    "artifact_id": a["artifact_id"],
                },
            ))

    for d in defences:
        if d["status"] == "in_progress":
            seq += 1
            heapq.heappush(pq, (
                1,
                seq,
                d["defence_id"],
                {
                    "task_id": f"TASK-{d['defence_id']}",
                    "priority": "high",
                    "category": "incomplete_project_defence",
                    "title": f"Complete Project Defence for '{d['project_title']}'",
                    "supporting_evidence": f"Defence started for skills {', '.join(d['claimed_skills'])} but no receipt has been minted yet.",
                    "route": "/journey",
                },
            ))

    for cl in claims:
        if cl["classification"] == "unverified_claim":
            is_req = cl["skill_id"] in req_skill_ids
            seq += 1
            heapq.heappush(pq, (
                1 if is_req else 2,
                seq,
                cl["skill_id"],
                {
                    "task_id": f"TASK-CLM-{cl['skill_id']}",
                    "priority": "high" if is_req else "medium",
                    "category": "unverified_resume_claim",
                    "title": f"Verify {cl['skill_name']} ({cl['skill_id']}) beyond self-report",
                    "supporting_evidence": (
                        f"Extracted from resume excerpt ({cl.get('resume_excerpt') or 'resume_claimed'})"
                        + (f" and required by target role {effective_role}." if is_req else ".")
                    ),
                    "route": "/assessment",
                    "skill_id": cl["skill_id"],
                },
            ))

    for f_item in freshness.get("priority_queue", []):
        if f_item.get("needs_reassessment"):
            seq += 1
            heapq.heappush(pq, (
                2,
                seq,
                f_item["skill_id"],
                {
                    "task_id": f"TASK-FRESH-{f_item['skill_id']}",
                    "priority": "medium",
                    "category": "proof_freshness_decay",
                    "title": f"Refresh {f_item['skill_name']} ({f_item['status']})",
                    "supporting_evidence": f"Freshness score {f_item['freshness_score']} ({f_item['days_since_verified']}d since verified).",
                    "route": "/assessment",
                    "skill_id": f_item["skill_id"],
                },
            ))

    outstanding_tasks: list[dict[str, Any]] = []
    while pq and len(outstanding_tasks) < 8:
        outstanding_tasks.append(heapq.heappop(pq)[3])

    latest_resume_row = conn.execute(
        select(db.resumes.c.id, db.resumes.c.overall_score, db.resumes.c.extracted_info, db.resumes.c.source_type)
        .where(db.resumes.c.learner_id == learner_id)
        .order_by(db.resumes.c.created_at.desc())
        .limit(1)
    ).mappings().one_or_none()

    return {
        "learner_id": learner_id,
        "target_role_id": effective_role,
        "latest_resume": dict(latest_resume_row) if latest_resume_row else None,
        "claims": claims,
        "artifacts": artifacts,
        "project_defences": defences,
        "outstanding_tasks": outstanding_tasks,
        "freshness": freshness,
        "receipts_count": len(receipts),
        "active_credentials_count": sum(1 for c in creds if not c.get("revoked")),
        "inverted_index": {
            "by_skill": dict(inverted_index_by_skill),
            "by_type": dict(inverted_index_by_type),
        },
        "provenance_graph": {
            "chains": provenance_chains,
            "links": {
                "proof_graph": "/proof-graph",
                "passport": "/passport",
                "assessment": "/assessment",
                "roadmap": "/roadmap",
                "assistant": "/assistant",
            },
        },
    }
