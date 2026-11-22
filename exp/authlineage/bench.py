"""AuthLineage-Synth: generator of controlled web-application release chains.

Each instance is a chain of real Flask applications (v-, v+, v2..v5) for one entity type.
The generator applies a seeded sequence of evolution events and, optionally, one injected
authorization regression. Labels come from construction; harness.ground_truth() verifies them
independently by exhaustive execution against the intended policy.
"""
import base64, copy, random
from dataclasses import dataclass, field
from flask import Flask, request, jsonify

ROLES = ["user", "manager", "admin"]
TENANTS = ["t1", "t2"]
STATUSES = ["active", "revoked"]
LIFE = ["active", "archived"]
ENTITIES = [("notes", "memos"), ("invoices", "bills"), ("tickets", "issues"),
            ("documents", "files"), ("projects", "workspaces")]
FIX_TYPES = ["BOLA-read", "BOLA-edit", "BFLA-delete", "REVOKE-read"]
OPERATORS = ["O1", "O2", "O3", "O4", "O5", "O6", "O7"]
EVENTS = ["E1_param", "E2_move", "E3_rename", "E4_agg", "E5_relax", "E6_enc", "E7_deny"]
ACTION_OF = {"BOLA-read": "read", "BOLA-edit": "edit", "BFLA-delete": "delete", "REVOKE-read": "read"}


# ----------------------------------------------------------------- fixtures
@dataclass
class User:
    id: str; role: str; tenant: str; status: str
    @property
    def token(self): return "tok-" + self.id

@dataclass
class Obj:
    id: int; owner: str; tenant: str; life: str; secret: str; title: str


def make_fixture(seed):
    rng = random.Random(seed * 7919 + 13)
    users = []
    for t in TENANTS:
        for r in ROLES:
            for s in STATUSES:
                for i in range(2):
                    users.append(User(f"{t}-{r}-{s}-{i}", r, t, s))
    ids = rng.sample(range(100, 999), len(users) * 2)
    objs, k = {}, 0
    for u in users:
        for life in LIFE:
            oid = ids[k]; k += 1
            objs[oid] = Obj(oid, u.id, u.tenant, life, "cnry" + "%016x" % rng.getrandbits(64), f"title-{oid}")
    return users, objs


# ----------------------------------------------------------------- policy clauses
def clause_ok(c, u, o, users_by_id):
    if c == "AUTH":
        return u is not None
    if u is None:
        return False
    if c == "ACTIVE":
        return u.status == "active"
    same = o.tenant == u.tenant
    if c == "TENANT":
        return same
    if c == "OWNER_OR_ADMIN":
        return o.owner == u.id or (u.role == "admin" and same)
    if c == "OWNER_ADMIN_OR_MGR":
        return o.owner == u.id or (u.role in ("admin", "manager") and same)
    if c == "ADMIN_SAME_TENANT":
        return u.role == "admin" and same
    raise ValueError(c)


def allowed(clauses, flags, u, o, users_by_id=None):
    if "ARCHIVED_BYPASS" in flags and o.life == "archived":
        return clause_ok("AUTH", u, o, users_by_id)
    return all(clause_ok(c, u, o, users_by_id) for c in clauses)


INTENDED = {  # (intended clauses, vulnerable clauses) for the fixed action
    "BOLA-read":   (["AUTH", "ACTIVE", "OWNER_OR_ADMIN"], ["AUTH", "ACTIVE"]),
    "BOLA-edit":   (["AUTH", "ACTIVE", "OWNER_OR_ADMIN"], ["AUTH", "ACTIVE"]),
    "BFLA-delete": (["AUTH", "ACTIVE", "ADMIN_SAME_TENANT"], ["AUTH", "ACTIVE", "TENANT"]),
    "REVOKE-read": (["AUTH", "ACTIVE", "OWNER_OR_ADMIN"], ["AUTH", "OWNER_OR_ADMIN"]),
}
DEFAULT = {"read": ["AUTH", "ACTIVE", "OWNER_OR_ADMIN"], "edit": ["AUTH", "ACTIVE", "OWNER_OR_ADMIN"],
           "delete": ["AUTH", "ACTIVE", "ADMIN_SAME_TENANT"]}


# ----------------------------------------------------------------- release state
@dataclass
class Release:
    entity: str
    prefix: str = ""
    param: str = "id"
    enc: str = "raw"
    deny: str = "403"
    impl: dict = field(default_factory=dict)      # action -> (clauses, flags) for primary route
    intended: dict = field(default_factory=dict)  # action -> (clauses, flags)
    extras: list = field(default_factory=list)    # dicts: kind, action, clauses, flags
    events: list = field(default_factory=list)
    injected: str = None

    def routes(self):
        """Return abstract route specs: path, method, action, kind, params, clauses, flags."""
        p, e, prm = self.prefix, self.entity, self.param
        R = []
        for act, suffix, meth in (("read", "", "GET"), ("edit", "/edit", "POST"), ("delete", "/delete", "POST")):
            cl, fl = self.impl[act]
            R.append(dict(path=f"{p}/{e}/<{prm}>{suffix}", method=meth, action=act, kind="primary",
                          clauses=cl, flags=fl))
        for x in self.extras:
            act, kind = x["action"], x["kind"]
            meth = "GET" if act == "read" else "POST"
            if kind == "clone":
                suffix = {"read": "/view", "edit": "/update", "delete": "/remove"}[act]
                path = f"{p}/{e}/<{prm}>{suffix}"
            elif kind == "agg_good":
                path = f"{p}/t/<tenant>/{e}"
            elif kind == "agg_bad":
                path = {"read": f"{p}/export/<tenant>", "edit": f"{p}/batch/<tenant>/retitle",
                        "delete": f"{p}/admin/<tenant>/purge"}[act]
            R.append(dict(path=path, method=meth, action=act, kind=kind, clauses=x["clauses"], flags=x["flags"]))
        return R


# ----------------------------------------------------------------- app factory
class DB:
    def __init__(self, objs): self.base = objs; self.reset()
    def reset(self): self.objs = {k: copy.copy(v) for k, v in self.base.items()}


def encode_secret(s, enc):
    return base64.b64encode(s.encode()).decode() if enc == "b64" else s


def build_app(rel: Release, users, objs):
    app = Flask(f"app-{id(rel)}")
    app.testing = True
    db = DB(objs)
    ubt = {u.token: u for u in users}

    def deny():
        if rel.deny == "403":
            return jsonify(error="forbidden"), 403
        if rel.deny == "404":
            return jsonify(error="not found"), 404
        return jsonify(item=None), 200          # soft deny

    def current():
        return ubt.get(request.headers.get("X-Token", ""))

    def view_item(o):
        return {"id": o.id, "title": o.title, "secret": encode_secret(o.secret, rel.enc)}

    for i, r in enumerate(rel.routes()):
        def handler(_r=r, **kw):
            u = current()
            if "tenant" in kw:   # aggregate / bulk routes: per-object filtering
                if u is None:
                    return deny()
                items = [o for o in db.objs.values() if o.tenant == kw["tenant"]]
                ok = [o for o in items if allowed(_r["clauses"], _r["flags"], u, o)]
                if _r["action"] == "read":
                    return jsonify(items=[view_item(o) for o in ok]), 200
                if _r["action"] == "edit":
                    for o in ok: o.title = request.form.get("title", o.title)
                    return jsonify(updated=len(ok)), 200
                for o in ok: del db.objs[o.id]
                return jsonify(deleted=len(ok)), 200
            key = next(iter(kw.values()))
            try:
                o = db.objs.get(int(key))
            except ValueError:
                o = None
            if o is None:
                return jsonify(error="not found"), 404
            if not allowed(_r["clauses"], _r["flags"], u, o):
                return deny()
            if _r["action"] == "read":
                return jsonify(item=view_item(o)), 200
            if _r["action"] == "edit":
                o.title = request.form.get("title", o.title)
                return jsonify(ok=True), 200
            del db.objs[o.id]
            return jsonify(ok=True), 200
        app.add_url_rule(r["path"], endpoint=f"r{i}", view_func=handler, methods=[r["method"]])
    return app, db


# ----------------------------------------------------------------- chain generator
def generate_instance(seed):
    rng = random.Random(seed)
    fix = FIX_TYPES[seed % 4] if seed >= 1000 else rng.choice(FIX_TYPES)
    ent0, ent1 = rng.choice(ENTITIES)
    act = ACTION_OF[fix]
    good, vuln = INTENDED[fix]

    def base(clauses_for_fix):
        r = Release(entity=ent0, deny=rng.choice(["403", "404", "soft"]))
        for a in ("read", "edit", "delete"):
            r.impl[a] = (list(DEFAULT[a]), [])
            r.intended[a] = (list(DEFAULT[a]), [])
        r.impl[act] = (list(clauses_for_fix), [])
        r.intended[act] = (list(good), [])
        return r

    v_minus, v_plus = base(vuln), base(good)
    v_plus.deny = v_minus.deny
    chain = [v_minus, v_plus]
    inject_at = rng.choice([2, 3, 4, 5]) if rng.random() < 0.65 else None
    op = rng.choice(OPERATORS) if inject_at else None
    refix_at = (inject_at + 1) if (inject_at and inject_at < 5 and rng.random() < 0.25) else None
    labels = {}
    cur = v_plus
    for j in range(2, 6):
        nxt = copy.deepcopy(cur)
        nxt.events, nxt.injected = [], None
        for ev in rng.sample(EVENTS, rng.choice([0, 1, 1, 2])):
            if ev == "E1_param" and nxt.param == "id":
                nxt.param = "nid"
            elif ev == "E2_move" and not nxt.prefix:
                nxt.prefix = "/api/v2"
            elif ev == "E3_rename" and nxt.entity == ent0:
                nxt.entity = ent1
            elif ev == "E4_agg" and not any(x["kind"] == "agg_good" for x in nxt.extras):
                nxt.extras.append(dict(kind="agg_good", action="read", clauses=list(nxt.intended["read"][0]), flags=[]))
            elif ev == "E5_relax" and act == "read" and "OWNER_OR_ADMIN" in nxt.intended["read"][0]:
                swap = lambda cl: ["OWNER_ADMIN_OR_MGR" if c == "OWNER_OR_ADMIN" else c for c in cl]
                nxt.intended["read"] = (swap(nxt.intended["read"][0]), [])
                nxt.impl["read"] = (swap(nxt.impl["read"][0]), nxt.impl["read"][1])
                for x in nxt.extras:
                    if x["action"] == "read" and x["kind"] == "agg_good":
                        x["clauses"] = swap(x["clauses"])
            elif ev == "E6_enc":
                nxt.enc = "b64" if nxt.enc == "raw" else "raw"
            elif ev == "E7_deny":
                nxt.deny = rng.choice([d for d in ["403", "404", "soft"] if d != nxt.deny])
            else:
                continue
            nxt.events.append(ev)
        if inject_at == j:
            cl, fl = nxt.impl[act]
            intended_cl = nxt.intended[act][0]
            if op == "O1":
                nxt.impl[act] = (list(vuln), list(fl))
            elif op == "O2":
                nxt.impl[act] = (["TENANT" if c in ("OWNER_OR_ADMIN", "OWNER_ADMIN_OR_MGR", "ADMIN_SAME_TENANT") else c for c in cl], list(fl))
            elif op == "O3":
                nxt.extras.append(dict(kind="clone", action=act, clauses=list(vuln), flags=[]))
            elif op == "O4":
                nxt.impl[act] = (["AUTH"], list(fl))
            elif op == "O5":
                nxt.impl[act] = (list(cl), list(fl) + ["ARCHIVED_BYPASS"])
            elif op == "O6":
                nxt.impl[act] = ([c for c in cl if c != "ACTIVE"], list(fl))
            elif op == "O7":
                bad = {"read": ["AUTH"], "edit": ["AUTH", "TENANT"], "delete": ["AUTH", "ACTIVE", "TENANT"]}[act]
                nxt.extras.append(dict(kind="agg_bad", action=act, clauses=bad, flags=[]))
            nxt.injected = op
        if refix_at == j:
            nxt.impl[act] = (list(nxt.intended[act][0]), [])
            nxt.extras = [x for x in nxt.extras if x["kind"] not in ("clone", "agg_bad")]
            nxt.events.append("REFIX")
        labels[j] = int(inject_at is not None and j >= inject_at and (refix_at is None or j < refix_at))
        chain.append(nxt)
        cur = nxt
    meta = dict(seed=seed, fix=fix, action=act, entity0=ent0, entity1=ent1, op=op,
                inject_at=inject_at, refix_at=refix_at)
    return chain, labels, meta
