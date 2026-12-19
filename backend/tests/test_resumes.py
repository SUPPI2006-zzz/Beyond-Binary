"""Phase 2 tests: Resume Intelligence, ATS Analysis, Skill Extraction, Fairness & Privacy."""
from __future__ import annotations

import io
from zipfile import ZipFile

import pytest
from docx import Document
from pypdf import PdfWriter
from sqlalchemy import func, select

from backend.app import create_app
from backend.models import schema as db
from backend.scripts.seed import seed
from backend.services.rag_context import build_resume_rag_context


def _make_pdf_bytes(text: str) -> bytes:
    """Create a minimal valid single-page PDF containing extractable ASCII text."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objs = [
        b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
        b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
        b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
        f"4 0 obj << /Length {len(stream)} >> stream\n".encode("ascii") + stream + b"\nendstream endobj\n",
        b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> endobj\n",
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = []
    for obj in objs:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(objs) + 1}\n0000000000 65535 f \n".encode("ascii"))
    for off in offsets:
        buf.write(f"{off:010d} 00000 n \n".encode("ascii"))
    buf.write(f"trailer << /Size {len(objs) + 1} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("ascii"))
    return buf.getvalue()


def _make_scanned_pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=612, height=792)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _make_docx_bytes(lines: list[str]) -> bytes:
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


SAMPLE_RESUME_TEXT = """
Summary
Aspiring software developer focused on clean backend APIs and data querying.

Skills
Python, SQL, Git, APIs and JSON, Debugging, Data structures, Teamwork

Projects
- Built a student attendance tracker using Python, Flask, and PostgreSQL, reducing manual reporting time by 40%.
- Implemented REST API endpoints and wrote unit tests with pytest for 12 endpoints.

Education
B.E. in Computer Science, Local State Engineering College
""".strip()


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db_p2") / "test_p2.sqlite"
    application = create_app(f"sqlite:///{path}")
    seed(application.extensions["database"])
    yield application
    application.extensions["database"].dispose()


def test_pdf_docx_txt_and_direct_text_parsing(app):
    client = app.test_client()

    # 1. PDF upload
    pdf_bytes = _make_pdf_bytes("Skills: Python, SQL, Git and version control, Debugging")
    resp_pdf = client.post(
        "/api/resumes/analyze",
        data={"learner_id": "L001", "target_role_id": "J01", "file": (io.BytesIO(pdf_bytes), "resume.pdf")},
        content_type="multipart/form-data",
    )
    assert resp_pdf.status_code == 201
    pdf_data = resp_pdf.json["data"]
    assert pdf_data["source_type"] == "pdf"
    assert {"S01", "S04", "S05", "S07"}.issubset({s["skill_id"] for s in pdf_data["extracted_skills"]})

    # 2. DOCX upload
    docx_bytes = _make_docx_bytes([
        "Skills",
        "HTML, CSS, JS, Frontend development",
        "Projects",
        "- Built 2 responsive portfolio websites using HTML and CSS.",
    ])
    resp_docx = client.post(
        "/api/resumes/analyze",
        data={"learner_id": "L002", "target_role_id": "J02", "file": (io.BytesIO(docx_bytes), "cv.docx")},
        content_type="multipart/form-data",
    )
    assert resp_docx.status_code == 201
    docx_data = resp_docx.json["data"]
    assert docx_data["source_type"] == "docx"
    assert {"S02", "S03", "S29"}.issubset({s["skill_id"] for s in docx_data["extracted_skills"]})

    # 3. TXT upload
    txt_bytes = "Skills\nExcel, SQL, Statistics basics\nProjects\n- Analyzed weekly sales reports.".encode("utf-8")
    resp_txt = client.post(
        "/api/resumes/analyze",
        data={"learner_id": "L003", "target_role_id": "J03", "file": (io.BytesIO(txt_bytes), "notes.txt")},
        content_type="multipart/form-data",
    )
    assert resp_txt.status_code == 201
    assert resp_txt.json["data"]["source_type"] == "txt"

    # 4. Direct text input
    resp_text = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L004", "target_role_id": "J01", "text": SAMPLE_RESUME_TEXT},
    )
    assert resp_text.status_code == 201
    assert resp_text.json["data"]["source_type"] == "text"
    assert 0 <= resp_text.json["data"]["overall_score"] <= 100


def test_upload_validation_errors(app):
    client = app.test_client()

    # Empty TXT
    r1 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(b"   \n "), "empty.txt")}, content_type="multipart/form-data")
    assert r1.status_code == 400

    # Empty DOCX
    r2 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(_make_docx_bytes([])), "empty.docx")}, content_type="multipart/form-data")
    assert r2.status_code == 400

    # Scanned PDF without text
    r3 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(_make_scanned_pdf_bytes()), "scanned.pdf")}, content_type="multipart/form-data")
    assert r3.status_code == 400
    assert "scanned image" in r3.json["error"]["message"].lower()

    # Corrupted PDF & DOCX
    r4 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(b"not a pdf"), "bad.pdf")}, content_type="multipart/form-data")
    assert r4.status_code == 400
    bad_zip = io.BytesIO()
    with ZipFile(bad_zip, "w") as z:
        z.writestr("junk.txt", "bad")
    r5 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(bad_zip.getvalue()), "bad.docx")}, content_type="multipart/form-data")
    assert r5.status_code == 400

    # Unsupported extension
    r6 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(b"abc"), "malware.exe")}, content_type="multipart/form-data")
    assert r6.status_code == 415

    # Oversized (> 5 MB)
    oversized = b"a" * (5 * 1024 * 1024 + 10)
    r7 = client.post("/api/resumes/analyze", data={"learner_id": "L001", "file": (io.BytesIO(oversized), "big.txt")}, content_type="multipart/form-data")
    assert r7.status_code == 413


def test_skill_aliases_case_java_vs_js_and_dedup(app):
    client = app.test_client()
    text = """
    Skills
    pYtHoN, PYTHON, python, Java, Spring Boot, DSA, databases, dataframes, JS
    Projects
    - Built Java microservices and queried databases.
    """.strip()
    resp = client.post("/api/resumes/analyze-text", json={"learner_id": "L005", "target_role_id": "J01", "text": text})
    assert resp.status_code == 201
    skills = resp.json["data"]["extracted_skills"]
    ids = [s["skill_id"] for s in skills]
    # Duplicate Python removed
    assert ids.count("S01") == 1
    # Aliases matched: S05 (databases), S06 (DSA), S14 (dataframes), S02 (JS)
    assert {"S01", "S02", "S05", "S06", "S14"}.issubset(set(ids))
    # All labeled resume_claimed
    assert all(s["status"] == "resume_claimed" for s in skills)

    # Java alone must NOT match JavaScript (S02)
    resp_java_only = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L005", "target_role_id": "J02", "text": "Skills\nJava, Core Java, Spring Boot\nEducation\nB.Tech"},
    )
    assert resp_java_only.status_code == 201
    java_only_ids = {s["skill_id"] for s in resp_java_only.json["data"]["extracted_skills"]}
    assert "S02" not in java_only_ids


def test_explainable_ats_weights_role_matching_and_persistence(app):
    client = app.test_client()
    resp = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L006", "target_role_id": "J08", "text": SAMPLE_RESUME_TEXT},
    )
    assert resp.status_code == 201
    data = resp.json["data"]
    resume_id = data["id"]

    # Duplicate detection returns 200 with duplicate=True
    dup = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L006", "target_role_id": "J08", "text": SAMPLE_RESUME_TEXT},
    )
    assert dup.status_code == 200
    assert dup.json["meta"]["duplicate"] is True
    assert dup.json["data"]["id"] == resume_id

    # Explainable components & disclaimer
    sb = data["score_breakdown"]
    assert sb["metric_name"] == "Beyond Binary Resume Compatibility Metric"
    assert "not an official" in sb["disclaimer"].lower()
    assert len(sb["components"]) == 5
    assert sum(c["max_score"] for c in sb["components"]) == 100.0
    assert abs(sum(c["score"] for c in sb["components"]) - data["overall_score"]) < 0.05

    # Match specific role J01
    m_resp = client.post(f"/api/resumes/{resume_id}/match-role", json={"learner_id": "L006", "role_id": "J01"})
    assert m_resp.status_code == 200
    assert m_resp.json["data"]["role"]["id"] == "J01"
    assert len(m_resp.json["data"]["missing_skills"]) >= 1

    # Compare all 8 roles with deterministic ranking
    all_resp = client.get(f"/api/resumes/{resume_id}/role-matches?learner_id=L006")
    assert all_resp.status_code == 200
    matches = all_resp.json["data"]["role_matches"]
    assert len(matches) == 8
    assert [m["rank"] for m in matches] == list(range(1, 9))
    scores = [m["overall_score"] for m in matches]
    assert scores == sorted(scores, reverse=True)

    # Learner history
    hist = client.get("/api/learners/L006/resumes")
    assert hist.status_code == 200
    assert any(item["id"] == resume_id for item in hist.json["data"])

    # RAG context interface
    with app.extensions["database"].connect() as conn:
        ctx = build_resume_rag_context(conn, resume_id=resume_id, learner_id="L006", role_id="J08")
        assert ctx is not None
        assert ctx["privacy_scope"] == "private_learner_context_only"
        assert "raw_text" not in ctx

    # Delete analysis
    del_resp = client.delete(f"/api/resumes/{resume_id}?learner_id=L006")
    assert del_resp.status_code == 200
    assert client.get(f"/api/resumes/{resume_id}?learner_id=L006").status_code == 404


def test_privacy_invalid_ids_and_no_verified_credentials(app):
    client = app.test_client()
    r = client.post(
        "/api/resumes/analyze-text",
        json={
            "learner_id": "L007",
            "target_role_id": "J01",
            "text": "Contact: user@example.com +91 9876543210\nSkills\nPython, SQL\nProjects\n- Built API.",
        },
    )
    assert r.status_code == 201
    rid = r.json["data"]["id"]

    # PII redacted in excerpts
    for s in r.json["data"]["extracted_skills"]:
        assert "user@example.com" not in s["excerpt"]
        assert "9876543210" not in s["excerpt"]

    # Missing or wrong learner_id -> 403
    assert client.get(f"/api/resumes/{rid}").status_code == 403
    assert client.get(f"/api/resumes/{rid}?learner_id=L008").status_code == 403
    assert client.delete(f"/api/resumes/{rid}?learner_id=L008").status_code == 403

    # Non-mock learner hidden -> 404
    with app.extensions["database"].begin() as conn:
        exists = conn.execute(select(db.learners.c.id).where(db.learners.c.id == "L900")).scalar_one_or_none()
        if not exists:
            conn.execute(db.learners.insert().values(id="L900", profile={}, is_mock=False))
    assert client.get("/api/learners/L900/resumes").status_code == 404

    # Invalid IDs -> 400
    assert client.get("/api/resumes/bad-id?learner_id=L007").status_code == 400
    assert client.post("/api/resumes/analyze-text", json={"learner_id": "bad", "text": "Python"}).status_code == 400

    # Resume analysis NEVER creates demonstrated_evidence or digital_credentials
    with app.extensions["database"].connect() as conn:
        assert conn.scalar(select(func.count()).select_from(db.evidence)) == 0
        assert conn.scalar(select(func.count()).select_from(db.credentials)) == 0


def test_kannada_and_fairness_invariance(app):
    client = app.test_client()

    # Kannada resume with mixed English + Kannada technical terms
    kn_text = """
    ಸಾರಾಂಶ
    ಪೈಥಾನ್ ಮತ್ತು SQL ಬಳಸಿ ಬ್ಯಾಕ್‌ಎಂಡ್ API ಅಭಿವೃದ್ಧಿಪಡಿಸಿದ ಅನುಭವ.
    ಕೌಶಲ್ಯಗಳು
    ಪೈಥಾನ್, SQL, ಗಿಟ್, ಡೀಬಗ್ಗಿಂಗ್, ತಂಡದ ಕೆಲಸ
    ಪ್ರಾಜೆಕ್ಟ್‌ಗಳು
    - Python ಮತ್ತು ಡೇಟಾಬೇಸ್ ಬಳಸಿ ವಿದ್ಯಾರ್ಥಿ ಹಾಜರಾತಿ ವ್ಯವಸ್ಥೆಯನ್ನು ನಿರ್ಮಿಸಿ 25% ಸಮಯ ಉಳಿಸಲಾಗಿದೆ.
    ಶಿಕ್ಷಣ
    ಬಿ.ಇ ಕಂಪ್ಯೂಟರ್ ಸೈನ್ಸ್
    """.strip()
    kn_resp = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L009", "target_role_id": "J01", "language": "kn", "text": kn_text},
    )
    assert kn_resp.status_code == 201
    kn_data = kn_resp.json["data"]
    assert kn_data["language"] == "kn"
    assert {"S01", "S04", "S05", "S07", "S18"}.issubset({s["skill_id"] for s in kn_data["extracted_skills"]})
    assert len(kn_data["recommendations"]) >= 1

    # Fairness invariance: changing name, gender, college tier must produce identical scores
    base_body = """
    Skills
    Python, SQL, Git, Debugging, Data structures
    Projects
    - Built a Flask inventory API and fixed 10 bugs with 15% faster queries.
    Education
    {college}
    """
    r_a = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L010", "target_role_id": "J01", "text": "Name: Aarav Sharma\nGender: Male\n" + base_body.format(college="IIT Bombay")},
    )
    r_b = client.post(
        "/api/resumes/analyze-text",
        json={"learner_id": "L011", "target_role_id": "J01", "text": "Name: Kavya Gowda\nGender: Female\n" + base_body.format(college="Tier-3 Rural Polytechnic, Hubballi")},
    )
    assert r_a.status_code == 201 and r_b.status_code == 201
    assert r_a.json["data"]["overall_score"] == r_b.json["data"]["overall_score"]
    comps_a = [(c["component"], c["score"]) for c in r_a.json["data"]["score_breakdown"]["components"]]
    comps_b = [(c["component"], c["score"]) for c in r_b.json["data"]["score_breakdown"]["components"]]
    assert comps_a == comps_b


def test_resume_rate_limit(app):
    client = app.test_client()
    last = None
    for _ in range(32):
        last = client.post(
            "/api/resumes/analyze-text",
            json={"learner_id": "bad", "text": "Python"},
            environ_overrides={"REMOTE_ADDR": "198.51.100.77"},
        )
    assert last is not None and last.status_code == 429
