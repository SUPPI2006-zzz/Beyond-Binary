import re
from flask import Blueprint, current_app, request
from sqlalchemy import select
from werkzeug.exceptions import BadRequest, NotFound
from backend.models import schema as db

api = Blueprint("catalog", __name__, url_prefix="/api")
PUBLIC = {
    "learners": (db.learners, ("id", "target_role"), r"L[0-9]{3}"),
    "skills": (db.skills, ("id", "name", "category", "aliases"), r"S[0-9]{2}"),
    "roles": (db.roles, ("id", "title", "description"), r"J[0-9]{2}"),
    "resources": (db.resources, ("id", "title", "skill_id", "language", "kind", "minutes",
                                 "teaches_up_to_level", "data_use", "cost", "fictional"), None),
}


def engine():
    return current_app.extensions["database"]


@api.get("/health")
def health():
    if request.args:
        raise BadRequest()
    with engine().connect() as conn:
        conn.execute(select(1))
    return {"data": {"status": "ok"}}


def catalog(collection, identifier=None):
    table, columns, pattern = PUBLIC[collection]
    query = select(*(table.c[name] for name in columns))
    if collection == "learners":
        query = query.where(table.c.is_mock.is_(True))
    with engine().connect() as conn:
        if identifier is None:
            if set(request.args) - {"limit", "offset"}:
                raise BadRequest()
            def number(key, default, low, high):
                raw = request.args.get(key, default)
                if len(request.args.getlist(key)) > 1 or not re.fullmatch(r"[0-9]{1,9}", raw):
                    raise BadRequest()
                value = int(raw)
                if not low <= value <= high:
                    raise BadRequest()
                return value
            limit = number("limit", "25", 1, 100)
            offset = number("offset", "0", 0, 999999999)
            rows = conn.execute(query.order_by(table.c.id).limit(limit + 1).offset(offset)).mappings().all()
            return {"data": [dict(r) for r in rows[:limit]],
                    "meta": {"limit": limit, "offset": offset, "has_more": len(rows) > limit}}
        if request.args or not re.fullmatch(pattern, identifier):
            raise BadRequest()
        row = conn.execute(query.where(table.c.id == identifier)).mappings().one_or_none()
        if row is None:
            raise NotFound()
        result = dict(row)
        if collection == "roles":
            req = db.requirements.c
            result["required_skills"] = [dict(r) for r in conn.execute(
                select(req.skill_id, req.min_level).where(req.role_id == identifier).order_by(req.skill_id)).mappings()]
        elif collection == "skills":
            edge = db.prereqs.c
            result["prerequisites"] = list(conn.scalars(select(edge.requires).where(
                edge.skill_id == identifier).order_by(edge.requires)))
        elif collection == "learners":
            claim = db.claims.c
            result["claimed_skills"] = list(conn.scalars(select(claim.skill_id).where(
                claim.learner_id == identifier).order_by(claim.skill_id)))
        return {"data": result}


for name, (_, _, pattern) in PUBLIC.items():
    api.add_url_rule("/" + name, name, catalog, defaults={"collection": name})
    if pattern:
        api.add_url_rule("/" + name + "/<identifier>", name + "_detail", catalog, defaults={"collection": name})
