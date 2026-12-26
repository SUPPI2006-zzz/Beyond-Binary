"""Taxonomy-driven resume information and skill extraction (English & Kannada)."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

# Bilingual and technical alias mappings keyed by organizer skill ID (S01..S32).
SKILL_ALIASES: dict[str, dict[str, tuple[str, ...]]] = {
    "S01": {
        "en": ("python", "python3", "flask", "django", "fastapi"),
        "kn": ("ಪೈಥಾನ್",),
    },
    "S02": {
        "en": ("javascript", "js", "ecmascript", "es6", "node.js", "nodejs"),
        "kn": ("ಜಾವಾಸ್ಕ್ರಿಪ್ಟ್",),
    },
    "S03": {
        "en": ("html and css", "html/css", "html", "css", "html5", "css3"),
        "kn": ("ಎಚ್‌ಟಿಎಂಎಲ್", "ಸಿಎಸ್‌ಎಸ್"),
    },
    "S04": {
        "en": ("git and version control", "git", "github", "gitlab", "version control"),
        "kn": ("ಗಿಟ್", "ಆವೃತ್ತಿ ನಿಯಂತ್ರಣ"),
    },
    "S05": {
        "en": ("sql", "databases", "database", "mysql", "postgresql", "postgres", "sqlite", "rdbms"),
        "kn": ("ಎಸ್‌ಕ್ಯೂಎಲ್", "ಡೇಟಾಬೇಸ್"),
    },
    "S06": {
        "en": ("data structures", "dsa", "data structures and algorithms", "algorithms", "linked list", "binary tree", "hash map"),
        "kn": ("ಡೇಟಾ ಸ್ಟ್ರಕ್ಚರ್ಸ್", "ದತ್ತಾಂಶ ರಚನೆಗಳು"),
    },
    "S07": {
        "en": ("debugging", "debug", "bug fixing", "pdb"),
        "kn": ("ಡೀಬಗ್ಗಿಂಗ್", "ದೋಷ ನಿವಾರಣೆ"),
    },
    "S08": {
        "en": ("apis and json", "rest api", "restful api", "restful", "api", "apis", "json"),
        "kn": ("ಎಪಿಐ", "ಜೆಸನ್"),
    },
    "S09": {
        "en": ("software testing", "unit testing", "pytest", "unittest", "qa testing", "manual testing", "automated testing", "selenium"),
        "kn": ("ಸಾಫ್ಟ್‌ವೇರ್ ಟೆಸ್ಟಿಂಗ್", "ತಂತ್ರಾಂಶ ಪರೀಕ್ಷೆ"),
    },
    "S10": {
        "en": ("excel and spreadsheets", "excel", "ms excel", "spreadsheets", "spreadsheet", "google sheets", "pivot tables", "vlookup"),
        "kn": ("ಎಕ್ಸೆಲ್", "ಸ್ಪ್ರೆಡ್‌ಶೀಟ್"),
    },
    "S11": {
        "en": ("statistics basics", "statistics", "probability", "statistical analysis", "hypothesis testing"),
        "kn": ("ಸಂಖ್ಯಾಶಾಸ್ತ್ರ",),
    },
    "S12": {
        "en": ("data cleaning", "data wrangling", "data preprocessing", "etl"),
        "kn": ("ಡೇಟಾ ಕ್ಲೀನಿಂಗ್", "ದತ್ತಾಂಶ ಶುದ್ಧೀಕರಣ"),
    },
    "S13": {
        "en": ("data visualisation", "data visualization", "matplotlib", "seaborn", "plotly", "power bi", "tableau"),
        "kn": ("ಡೇಟಾ ವಿಶುವಲೈಸೇಶನ್", "ದತ್ತಾಂಶ ದೃಶ್ಯೀಕರಣ"),
    },
    "S14": {
        "en": ("pandas", "dataframes", "dataframe"),
        "kn": ("ಪಾಂಡಾಸ್",),
    },
    "S15": {
        "en": ("machine learning basics", "machine learning", "scikit-learn", "sklearn"),
        "kn": ("ಮೆಷಿನ್ ಲರ್ನಿಂಗ್", "ಯಂತ್ರ ಕಲಿಕೆ"),
    },
    "S16": {
        "en": ("written communication", "email writing", "technical writing", "report writing", "documentation"),
        "kn": ("ಲಿಖಿತ ಸಂವಹನ", "ಇಮೇಲ್ ಬರವಣಿಗೆ"),
    },
    "S17": {
        "en": ("explaining ideas clearly", "presentation", "presentations", "stakeholder communication"),
        "kn": ("ವಿಚಾರಗಳನ್ನು ಸ್ಪಷ್ಟವಾಗಿ ವಿವರಿಸುವುದು", "ಪ್ರಸ್ತುತಿ"),
    },
    "S18": {
        "en": ("teamwork", "team player", "collaboration", "cross-functional"),
        "kn": ("ತಂಡದ ಕೆಲಸ", "ಸಹಕಾರ"),
    },
    "S19": {
        "en": ("time management", "deadlines", "prioritization"),
        "kn": ("ಸಮಯ ನಿರ್ವಹಣೆ",),
    },
    "S20": {
        "en": ("networking basics", "networking", "tcp/ip", "dns", "dhcp", "osi model", "lan", "wan"),
        "kn": ("ನೆಟ್‌ವರ್ಕಿಂಗ್", "ಜಾಲಬಂಧ"),
    },
    "S21": {
        "en": ("linux basics", "linux", "ubuntu", "bash", "shell scripting", "command line"),
        "kn": ("ಲಿನಕ್ಸ್",),
    },
    "S22": {
        "en": ("cloud basics", "cloud computing", "aws", "azure", "gcp", "docker"),
        "kn": ("ಕ್ಲೌಡ್",),
    },
    "S23": {
        "en": ("troubleshooting", "hardware troubleshooting", "it support", "diagnostics"),
        "kn": ("ಟ್ರಬಲ್‌ಶೂಟಿಂಗ್", "ತಾಂತ್ರಿಕ ಸಮಸ್ಯೆ ಪರಿಹಾರ"),
    },
    "S24": {
        "en": ("customer handling", "customer support", "customer service", "client support", "helpdesk"),
        "kn": ("ಗ್ರಾಹಕ ಸೇವೆ", "ಗ್ರಾಹಕ ನಿರ್ವಹಣೆ"),
    },
    "S25": {
        "en": ("ticketing tools", "ticketing", "jira", "zendesk", "freshdesk", "servicenow", "issue tracking"),
        "kn": ("ಟಿಕೆಟಿಂಗ್ ಟೂಲ್ಸ್",),
    },
    "S26": {
        "en": ("requirement gathering", "requirements gathering", "elicitation", "user stories", "brd"),
        "kn": ("ಅವಶ್ಯಕತೆ ಸಂಗ್ರಹಣೆ",),
    },
    "S27": {
        "en": ("process mapping", "workflow", "flowchart", "bpmn", "process flow"),
        "kn": ("ಪ್ರಕ್ರಿಯೆ ನಕ್ಷೆ",),
    },
    "S28": {
        "en": ("backend development", "backend", "back-end", "server-side"),
        "kn": ("ಬ್ಯಾಕ್‌ಎಂಡ್",),
    },
    "S29": {
        "en": ("frontend development", "frontend", "front-end", "ui development", "responsive design"),
        "kn": ("ಫ್ರಂಟ್‌ಎಂಡ್",),
    },
    "S30": {
        "en": ("test case design", "test case", "test cases", "test plan", "bug report", "bug reporting", "test scenarios"),
        "kn": ("ಟೆಸ್ಟ್ ಕೇಸ್ ವಿನ್ಯಾಸ", "ಪರೀಕ್ಷಾ ಪ್ರಕರಣ"),
    },
    "S31": {
        "en": ("attention to detail", "detail-oriented", "detail oriented"),
        "kn": ("ವಿವರಗಳಿಗೆ ಗಮನ",),
    },
    "S32": {
        "en": ("problem solving", "problem-solving", "analytical thinking", "critical thinking"),
        "kn": ("ಸಮಸ್ಯೆ ಪರಿಹಾರ",),
    },
}

# Context-aware patterns: only match when a supporting technical context is present.
CONTEXT_PATTERNS: dict[str, tuple[re.Pattern[str], str]] = {
    "S01": (
        re.compile(r"(?<![A-Za-z0-9_])\.py(?![A-Za-z0-9_])", re.IGNORECASE),
        "context",
    ),
    "S08": (
        re.compile(r"(?<![A-Za-z0-9_])(?:http\s+endpoints?|swagger|openapi|postman)(?![A-Za-z0-9_])", re.IGNORECASE),
        "context",
    ),
}

SECTION_HEADERS: dict[str, tuple[str, ...]] = {
    "summary": ("summary", "professional summary", "profile", "objective", "about", "ಸಾರಾಂಶ", "ಪರಿಚಯ"),
    "skills": ("skills", "technical skills", "core competencies", "technologies", "tools", "ಕೌಶಲ್ಯಗಳು", "ತಾಂತ್ರಿಕ ಕೌಶಲ್ಯಗಳು"),
    "projects": ("projects", "academic projects", "personal projects", "key projects", "ಪ್ರಾಜೆಕ್ಟ್‌ಗಳು", "ಯೋಜನೆಗಳು"),
    "work_experience": ("experience", "work experience", "employment", "professional experience", "ಅನುಭವ", "ಕೆಲಸದ ಅನುಭವ"),
    "internships": ("internship", "internships", "training", "ಇಂಟರ್ನ್‌ಶಿಪ್", "ತರಬೇತಿ"),
    "certifications": ("certifications", "certificates", "licenses", "ಪ್ರಮಾಣಪತ್ರಗಳು"),
    "education": ("education", "academic background", "qualifications", "ಶಿಕ್ಷಣ", "ವಿದ್ಯಾರ್ಹತೆ"),
    "accomplishments": ("accomplishments", "achievements", "awards", "honors", "ಸಾಧನೆಗಳು", "ಪ್ರಶಸ್ತಿಗಳು"),
}

_EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")
_PHONE_RE = re.compile(r"(?:\+?\d[\d\s\-()]{7,}\d)")
_URL_RE = re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE)


def redact_pii(text: str) -> str:
    """Remove common PII (emails, phone numbers, URLs) from stored excerpts."""
    cleaned = _EMAIL_RE.sub("[email]", text)
    cleaned = _PHONE_RE.sub("[phone]", cleaned)
    cleaned = _URL_RE.sub("[url]", cleaned)
    return cleaned


def _compile_term_pattern(term: str, is_non_ascii: bool) -> re.Pattern[str]:
    escaped = re.escape(term.strip())
    if is_non_ascii:
        return re.compile(
            rf"(?:^|[\s,.;:!?()\[\]/|\"'“”‘’\-]){escaped}(?=$|[\s,.;:!?()\[\]/|\"'“”‘’\-])",
            re.IGNORECASE,
        )
    return re.compile(rf"(?<![A-Za-z0-9_]){escaped}(?![A-Za-z0-9_])", re.IGNORECASE)


def _extract_snippet(text: str, start: int, end: int, radius: int = 55) -> str:
    lo = max(0, start - radius)
    hi = min(len(text), end + radius)
    snippet = text[lo:hi].replace("\n", " ").strip()
    snippet = redact_pii(snippet)
    if lo > 0:
        snippet = "..." + snippet
    if hi < len(text):
        snippet = snippet + "..."
    return snippet


def _detect_section(line: str) -> str | None:
    stripped = line.strip().rstrip(":").strip().lower()
    if len(stripped) > 50:
        return None
    for section, headers in SECTION_HEADERS.items():
        if stripped in headers:
            return section
    return None


def extract_sections(text: str) -> dict[str, list[str]]:
    """Split resume text into structured, non-PII sections."""
    sections: dict[str, list[str]] = {k: [] for k in SECTION_HEADERS}
    current: str | None = None
    for raw_line in text.split("\n"):
        line = raw_line.strip()
        if not line:
            continue
        header = _detect_section(line)
        if header is not None:
            current = header
            continue
        if current is not None:
            sections[current].append(redact_pii(line))
    return sections


@dataclass(frozen=True)
class ExtractedSkill:
    skill_id: str
    name: str
    category: str
    status: str
    match_type: str
    matched_term: str
    excerpt: str
    confidence: float = 0.78
    matched_aliases: tuple[str, ...] = ()
    self_reported: bool = True
    independently_verified: bool = False


@dataclass
class ExtractionResult:
    skills: list[ExtractedSkill] = field(default_factory=list)
    skill_ids: set[str] = field(default_factory=set)
    structured_info: dict = field(default_factory=dict)
    sections_raw: dict[str, list[str]] = field(default_factory=dict)
    word_count: int = 0
    bullet_count: int = 0


_CONFIDENCE_BY_MATCH = {
    "exact": 0.85,
    "bilingual": 0.82,
    "alias": 0.78,
    "context": 0.65,
}


def extract_resume_info(text: str, taxonomy_rows: list[dict]) -> ExtractionResult:
    """
    Extract normalized skills and structured sections from resume text.

    Uses hash maps and sets for O(1) taxonomy lookup, alias synonym normalization,
    and duplicate skill detection/collapse.
    Every extracted skill is labeled 'resume_claimed' (self-reported, never verified).
    """
    taxonomy_map: dict[str, dict] = {row["id"]: row for row in taxonomy_rows}
    seen_ids: set[str] = set()
    extracted: list[ExtractedSkill] = []
    aliases_by_skill: dict[str, list[str]] = {}
    duplicates_collapsed: dict[str, list[str]] = {}

    for skill_id in sorted(taxonomy_map):
        row = taxonomy_map[skill_id]
        name = row["name"]
        db_aliases = [a.strip() for a in (row.get("aliases") or "").split(",") if a.strip()]
        extra = SKILL_ALIASES.get(skill_id, {})

        candidates: list[tuple[str, str, bool]] = []
        candidates.append((name, "exact", False))
        for a in db_aliases:
            if a.lower() != name.lower():
                candidates.append((a, "alias", not a.isascii()))
        for a in extra.get("en", ()):
            if a.lower() != name.lower():
                candidates.append((a, "alias", False))
        for a in extra.get("kn", ()):
            candidates.append((a, "bilingual", True))

        matched_terms_for_skill: list[str] = []
        primary_match: tuple[str, str, str] | None = None
        seen_terms_lower: set[str] = set()

        for term, match_type, non_ascii in candidates:
            t_low = term.strip().lower()
            if not t_low or t_low in seen_terms_lower:
                continue
            seen_terms_lower.add(t_low)
            pattern = _compile_term_pattern(term, non_ascii)
            m = pattern.search(text)
            if m:
                matched_terms_for_skill.append(m.group(0))
                if primary_match is None:
                    primary_match = (match_type, term, _extract_snippet(text, m.start(), m.end()))

        if primary_match is None and skill_id in CONTEXT_PATTERNS:
            ctx_pat, match_type = CONTEXT_PATTERNS[skill_id]
            m = ctx_pat.search(text)
            if m:
                matched_terms_for_skill.append(m.group(0))
                primary_match = (match_type, m.group(0), _extract_snippet(text, m.start(), m.end()))

        if primary_match is not None and skill_id not in seen_ids:
            seen_ids.add(skill_id)
            aliases_by_skill[skill_id] = matched_terms_for_skill
            if len(matched_terms_for_skill) > 1:
                duplicates_collapsed[skill_id] = matched_terms_for_skill
            m_type, m_term, excerpt = primary_match
            extracted.append(
                ExtractedSkill(
                    skill_id=skill_id,
                    name=name,
                    category=row["category"],
                    status="resume_claimed",
                    match_type=m_type,
                    matched_term=m_term,
                    excerpt=excerpt,
                    confidence=_CONFIDENCE_BY_MATCH.get(m_type, 0.72),
                    matched_aliases=tuple(matched_terms_for_skill),
                    self_reported=True,
                    independently_verified=False,
                )
            )

    sections = extract_sections(text)
    programming_languages = [s.name for s in extracted if s.skill_id in {"S01", "S02", "S03", "S05"}]
    tools_technologies = [s.name for s in extracted if s.category in {"Tools", "Web", "Data", "IT", "Quality"} and s.skill_id not in {"S01", "S02", "S03", "S05"}]
    technical_skills = [s.name for s in extracted if s.category != "Communication"]

    lines = [ln.strip() for ln in text.split("\n") if ln.strip()]
    bullet_count = sum(1 for ln in lines if ln.startswith(("-", "*", "•", "–")))
    word_count = len(text.split())

    structured_info = {
        "technical_skills": technical_skills,
        "programming_languages": programming_languages,
        "tools_technologies": tools_technologies,
        "projects": sections["projects"][:10],
        "work_experience": sections["work_experience"][:10],
        "internships": sections["internships"][:10],
        "certifications": sections["certifications"][:10],
        "education": sections["education"][:8],
        "accomplishments": sections["accomplishments"][:10],
        "summary": " ".join(sections["summary"][:4]),
        "sections_detected": sorted([k for k, v in sections.items() if v]),
        "word_count": word_count,
        "bullet_count": bullet_count,
        "duplicates_collapsed": duplicates_collapsed,
        "duplicate_mentions_collapsed_count": sum(len(v) - 1 for v in duplicates_collapsed.values()),
        "evidence_distinction": "All resume-extracted skills are self_reported ('resume_claimed') until verified by practical assessment or Project Defence.",
    }

    return ExtractionResult(
        skills=extracted,
        skill_ids=seen_ids,
        structured_info=structured_info,
        sections_raw=sections,
        word_count=word_count,
        bullet_count=bullet_count,
    )
