"""Import the original organizer kit once, in one transaction."""
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from zipfile import ZipFile

from sqlalchemy import select

from backend.config import KIT, database_url
from backend.models import schema as db

FILES = ("skills/taxonomy.csv", "skills/levels.md", "jobs/roles.json", "learners/learners.csv",
         "learners/learners.json", "learners/past_attempts.csv", "items/item_bank.csv",
         "answers/prompts.json", "answers/sample_answers.csv", "answers/scoring_guide.md",
         "resources/free_resources.csv", "employers/recruiter_queries.json", "fairness/probe_pairs.csv",
         "README.txt", "fairness/README.txt")


def extract(archive, root=KIT):
    # Only read exact known member names. Archive paths never become destination paths.
    with ZipFile(archive) as bundle:
        expected = {"ps3_mock_kit/" + name for name in FILES}
        members = [entry for entry in bundle.infolist() if not entry.is_dir()]
        if Counter(entry.filename for entry in members) != Counter(list(expected)):
            raise ValueError("Unexpected organizer archive layout")
        if sum(entry.file_size for entry in members) > 16 * 1024 * 1024:
            raise ValueError("Archive exceeds the mock kit size limit")
        for name in FILES:
            content = bundle.read("ps3_mock_kit/" + name)
            dest = root / name
            if dest.exists() and dest.read_bytes() != content:
                raise ValueError(f"Existing original differs: {name}")
            dest.parent.mkdir(parents=True, exist_ok=True)
            if not dest.exists():
                dest.write_bytes(content)


def load(conn, root):
    def rows(name):
        with (root / name).open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def objects(name):
        return json.loads((root / name).read_text(encoding="utf-8-sig"))

    def add(table, id, **fields):
        conn.execute(table.insert().values(id=id, **fields))

    taxonomy = rows(FILES[0])
    for row in taxonomy:
        add(db.skills, row["skill_id"], name=row["skill"], category=row["category"], aliases=row["also_called"])
    for row in taxonomy:
        for required in row["prerequisites"].split():
            skill = row["skill_id"]
            add(db.prereqs, f"{skill}:{required}", skill_id=skill, requires=required)
    for role in objects("jobs/roles.json"):
        rid = role["role_id"]
        add(db.roles, rid, title=role["title"], description=role["jd_text"])
        for req in role["required_skills"]:
            add(db.requirements, rid + ":" + req["skill_id"], role_id=rid, **req)
    mirror = {r["learner_id"]: r for r in rows("learners/learners.csv")}
    for learner in objects("learners/learners.json"):
        lid = learner["learner_id"]
        if any(str(learner[k]) != v for k, v in mirror.pop(lid).items()):
            raise ValueError(f"Learner CSV/JSON mismatch at {lid}")
        add(db.learners, lid, target_role=learner["target_role"], is_mock=True,
            profile={k:v for k,v in learner.items() if k not in ("learner_id", "target_role", "claimed_skills")})
        for skill in learner["claimed_skills"]:
            add(db.claims, lid + ":" + skill, learner_id=lid, skill_id=skill)
    if mirror:
        raise ValueError("Unmatched learner CSV records")
    for r in rows("items/item_bank.csv"):
        add(db.questions, r["item_id"], skill_id=r["skill_id"], kind=r["type"], prompt=r["prompt"],
            answer_key=r["answer_key"], difficulty=float(r["difficulty"]))
    for i, r in enumerate(rows("learners/past_attempts.csv"), 1):
        add(db.historical, str(i), learner_id=r["learner_id"], item_id=r["item_id"],
            correct={"0":False,"1":True}[r["correct"]], seconds_taken=int(r["seconds_taken"]))
    for key, prompt in objects("answers/prompts.json").items():
        add(db.prompts, key, prompt=prompt)
    for r in rows("answers/sample_answers.csv"):
        add(db.answers, r["answer_id"], prompt_id=r["prompt_id"], language=r["language"],
            human_score=int(r["human_score_0_to_4"]), answer_text=r["answer_text"])
    for r in rows("resources/free_resources.csv"):
        if r["note"].lower() != "fictional" or r["cost"].lower() != "free":
            raise ValueError("Unexpected resource provenance or cost")
        add(db.resources, r["resource_id"], skill_id=r["skill_id"], title=r["title"], language=r["language"],
            kind=r["type"], minutes=int(r["minutes"]), teaches_up_to_level=int(r["teaches_up_to_level"]),
            data_use=r["data_use"], cost=r["cost"], fictional=True)
    for r in objects("employers/recruiter_queries.json"):
        add(db.queries, r["query_id"], need=r["need"])
    for i,r in enumerate(rows("fairness/probe_pairs.csv"), 1):
        add(db.probes, str(i), probe_set=r.pop("probe_set"), answer_text=r.pop("answer_text"), profile=r)
    for name in ("skills/levels.md", "answers/scoring_guide.md", "README.txt", "fairness/README.txt"):
        add(db.guides, name, body=(root / name).read_text(encoding="utf-8-sig"))


def seed(engine, root=KIT):
    digest = hashlib.sha256(b"".join(hashlib.sha256((root / n).read_bytes()).digest() for n in FILES)).hexdigest()
    db.metadata.create_all(engine)
    with engine.begin() as conn:
        previous = conn.scalar(select(db.imports.c.digest).where(db.imports.c.id == "ps3"))
        if previous == digest:
            return False
        if previous:
            raise ValueError("Kit changed since import. Review before migrating.")
        conn.execute(db.imports.insert().values(id="ps3", digest=digest))
        load(conn, root)
    return True


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path)
    args = parser.parse_args()
    if args.archive:
        extract(args.archive)
    print("Imported PS3 kit" if seed(db.connect(database_url())) else "PS3 kit already imported")
