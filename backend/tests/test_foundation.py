import shutil
from zipfile import ZipFile

import pytest
from sqlalchemy import func, inspect, select
from sqlalchemy.exc import IntegrityError
from backend.app import create_app
from backend.config import KIT
from backend.models import schema as db
from backend.scripts.seed import extract, seed


@pytest.fixture(scope="module")
def app(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "test.sqlite"
    app = create_app(f"sqlite:///{path}")
    yield app
    app.extensions["database"].dispose()


@pytest.fixture(scope="module")
def seeded(app):
    engine = app.extensions["database"]
    assert seed(engine)
    assert not seed(engine)
    return engine


def test_initialization(app):
    assert set(inspect(app.extensions["database"]).get_table_names()) == set(db.metadata.tables)


def test_real_kit_counts(seeded):
    counts = {db.skills:32, db.roles:8, db.learners:120, db.historical:1680, db.questions:40,
              db.prompts:3, db.answers:22, db.resources:60, db.queries:6, db.probes:20,
              db.evidence:0, db.credentials:0, db.guides:4, db.imports:1}
    with seeded.connect() as c:
        for table, expected in counts.items():
            assert c.scalar(select(func.count()).select_from(table)) == expected, table.name
        assert c.scalar(select(func.count(func.distinct(db.probes.c.probe_set)))) == 5
        assert all(n == 1 for n in c.scalars(select(func.count(func.distinct(db.probes.c.answer_text))).group_by(db.probes.c.probe_set)))


@pytest.mark.parametrize("skill", ["S01", "missing"])
def test_unique_and_foreign_keys(seeded, skill):
    with pytest.raises(IntegrityError), seeded.begin() as c:
        c.execute(db.requirements.insert().values(id="test", role_id="J01", skill_id=skill, min_level=2))


def test_failed_import_rolls_back(tmp_path):
    root = tmp_path / "kit"
    shutil.copytree(KIT, root)
    path = root / "items/item_bank.csv"
    path.write_text(path.read_text(encoding="utf8").replace("S01", "absent"), encoding="utf8")
    engine = db.connect("sqlite://")
    with pytest.raises(IntegrityError):
        seed(engine, root)
    with engine.connect() as c:
        assert c.scalar(select(func.count()).select_from(db.skills)) == 0
        assert c.scalar(select(func.count()).select_from(db.imports)) == 0


def test_archive_paths(tmp_path):
    archive = tmp_path / "bad.zip"
    with ZipFile(archive, "w") as z:
        z.writestr("../outside.txt", "invalid")
    with pytest.raises(ValueError):
        extract(archive, tmp_path / "kit")
    assert not (tmp_path / "outside.txt").exists()


@pytest.mark.parametrize("name,id,fields,detail", [
    ("learners","L001",{"id","target_role"},"claimed_skills"),
    ("roles","J01",{"id","title","description"},"required_skills"),
    ("skills","S01",{"id","name","category","aliases"},"prerequisites"),
    ("resources","R001",{"id","skill_id","title","language","kind","minutes","teaches_up_to_level","data_use","cost","fictional"},None)])
def test_catalog(app, seeded, name, id, fields, detail):
    client = app.test_client()
    url = "/api/" + name
    response = client.get(url + "?limit=1")
    assert response.status_code == 200
    data = response.json
    assert data["meta"] == {"limit":1,"offset":0,"has_more":True}
    row, = data["data"]
    assert row["id"] == id and set(row) == fields
    assert client.get(url + "?limit=1&offset=1").json["data"][0]["id"] != id
    if detail:
        result = client.get(url + "/" + id)
        assert result.status_code == 200 and set(result.json["data"]) == fields | {detail}
    else:
        assert row["fictional"] is True


def test_private_profile_hidden(app, seeded):
    with seeded.begin() as c:
        c.execute(db.learners.insert().values(id="L000", profile={}, is_mock=False))
    client = app.test_client()
    assert client.get("/api/learners/L000").status_code == 404
    assert client.get("/api/learners?limit=1").json["data"][0]["id"] == "L001"


@pytest.mark.parametrize("path,status", [
    ("skills/S99",404),("roles/J99",404),("learners/L999",404),("skills/1",400),
    ("roles/bad",400),("learners/bad",400),("resources?limit=101",400),
    ("learners?offset=-1",400),("roles?limit=2&limit=3",400),("skills?key=x",400),
    ("assessment_questions",404),("answers/sample_answers.csv",404),
    ("../data/original/ps3_mock_kit/items/item_bank.csv",404)])
def test_errors(app, seeded, path, status):
    result = app.test_client().get("/api/" + path)
    assert result.status_code == status and result.json["error"]["code"] == status


def test_health_and_headers(app):
    client = app.test_client()
    for origin, permitted in [("http://localhost:5173", True),("https://example.invalid",False)]:
        resp = client.get("/api/health", headers={"Origin":origin})
        assert resp.json == {"data":{"status":"ok"}}
        assert (resp.headers.get("Access-Control-Allow-Origin") == origin) == permitted
    assert client.post("/api/skills").status_code == 405


def test_rate_limit(app):
    client = app.test_client()
    for _ in range(121):
        result = client.get("/api/health", environ_overrides={"REMOTE_ADDR":"192.0.2.9"})
    assert result.status_code == 429 and result.json["error"]["code"] == 429
