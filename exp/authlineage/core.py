"""AuthLineage prototype: effect oracle, invariant synthesis, transport (signature / static /
canary-guided), checking, and the baselines. Black-box: only HTTP requests via the Flask test
client, the framework route table (url_map) and seeded fixtures are used."""
import base64, itertools, random, re

ROLE_LEAVES = ["anon", "user", "manager", "admin"]
REL_LEAVES = ["owner", "same", "other", "anon"]
ROLE_NODES = [frozenset(s) for s in (["anon"], ["user"], ["manager"], ["admin"], ["user", "manager"],
                                     ["anon", "user", "manager"], ["user", "manager", "admin"], ROLE_LEAVES)]
REL_NODES = [frozenset(s) for s in (["owner"], ["same"], ["other"], ["anon"], ["same", "other"],
                                    ["same", "other", "anon"], REL_LEAVES)]
ST_NODES = [frozenset(s) for s in (["active"], ["revoked"], ["active", "revoked", "na"])]
LIFE_NODES = [frozenset(s) for s in (["active"], ["archived"], ["active", "archived"])]
HYPS = list(itertools.product(ROLE_NODES, REL_NODES, ST_NODES, LIFE_NODES))


class Counter:
    def __init__(self): self.n = 0


# ----------------------------------------------------------------- abstraction
def rel_of(u, o):
    if u is None: return "anon"
    if o.owner == u.id: return "owner"
    return "same" if o.tenant == u.tenant else "other"


def alpha(u, o):
    if u is None:
        return ("anon", "anon", "na", o.life)
    return (u.role, rel_of(u, o), u.status, o.life)


def class_space(users, objs):
    conc = {}
    for o in objs.values():
        for u in [None] + users:
            conc.setdefault(alpha(u, o), []).append((u, o))
    return conc


def cov(h, classes):
    return {c for c in classes if c[0] in h[0] and c[1] in h[1] and c[2] in h[2] and c[3] in h[3]}


def more_general(h1, h2):  # h1 strictly more general than h2
    return all(a >= b for a, b in zip(h1, h2)) and h1 != h2


# ----------------------------------------------------------------- execution and oracles
PARAM_RE = re.compile(r"<([^>]+)>")


def bind(path, o):
    def sub(m):
        name = m.group(1).split(":")[-1]
        if name in ("id", "nid"): return str(o.id)
        if name == "tenant": return o.tenant
        raise KeyError(name)
    try:
        return PARAM_RE.sub(sub, path)
    except KeyError:
        return None


def execute(env, url, method, u, o, oracle, ctr, want_kind=False):
    """Send one request; return A / D / E under the chosen oracle (or the effect kind)."""
    app, db, cl = env
    if url is None:
        return "E"
    ctr.n += 1
    db.reset()
    before = db.objs.get(o.id)
    before_title = before.title if before else None
    hdr = {"X-Token": u.token} if u else {}
    if method == "GET":
        resp = cl.get(url, headers=hdr)
    else:
        resp = cl.post(url, headers=hdr, data={"title": "PWNED"})
    st = resp.status_code
    if oracle == "status":
        return "A" if 200 <= st < 300 else ("E" if st >= 500 else "D")
    body = resp.get_data(as_text=True)
    leak = o.secret in body or base64.b64encode(o.secret.encode()).decode() in body
    after = db.objs.get(o.id)
    mut = (before is not None) and (after is None or after.title != before_title)
    if want_kind:
        return "leak" if leak else ("delete" if (before is not None and after is None) else ("mutate" if mut else None))
    if leak or mut:
        return "A"
    return "E" if st >= 500 else "D"


def route_list(app):
    out = []
    for rule in app.url_map.iter_rules():
        if rule.endpoint == "static": continue
        meth = "GET" if "GET" in rule.methods else "POST"
        out.append((rule.rule, meth))
    return out


def probe(env, path, method, classes, conc, k, rng, oracle, ctr):
    M = {}
    for c in classes:
        pairs = conc[c]
        res = set()
        for _ in range(k):
            u, o = pairs[rng.randrange(len(pairs))]
            res.add(execute(env, bind(path, o), method, u, o, oracle, ctr))
        M[c] = "A" if res == {"A"} else ("D" if res == {"D"} else "X")
    return M


# ----------------------------------------------------------------- invariant synthesis (Alg. 1)
def synthesize(Mm, Mp, poc_class, classes):
    F = {c for c in classes if Mm.get(c) == "A" and Mp.get(c) == "D"}
    if poc_class not in F:
        return None, F
    Dp = {c for c in classes if Mp.get(c) == "D"}
    adm = []
    for h in HYPS:
        cv = cov(h, classes)
        if cv and cv <= Dp and cv & F:
            adm.append((h, cv))
    maximal = [(h, cv) for h, cv in adm if not any(more_general(h2, h) for h2, _ in adm)]
    C = set().union(*[cv for _, cv in maximal]) if maximal else set()
    return C, F


# ----------------------------------------------------------------- transport (S3)
def tokens(path):
    return [t for t in path.strip("/").split("/") if t and not t.startswith("<") and t not in ("api", "v2")]


def params(path):
    return [m.split(":")[-1] for m in PARAM_RE.findall(path)]


def jacc(a, b):
    a, b = set(a), set(b)
    return len(a & b) / len(a | b) if a | b else 1.0


def sig_score(r0, m0, r1, m1, w=(0.5, 0.2, 0.3)):
    return w[0] * jacc(tokens(r0), tokens(r1)) + w[1] * (m0 == m1) + w[2] * jacc(params(r0), params(r1))


def transport(env_j, star_path, star_meth, mode, legit_pairs, rng, oracle, ctr, tau=0.5, cap=10, star_kind=None):
    routes = route_list(env_j[0])
    scored = sorted(((sig_score(star_path, star_meth, p, m), p, m) for p, m in routes), reverse=True)
    best = [(p, m) for s, p, m in scored[:1] if s >= tau]
    if mode == "sig":
        return best
    sib = []
    if mode == "static":
        ent = tokens(star_path)[0]
        sib = [(p, m) for s, p, m in scored if m == star_meth and ent in tokens(p)]
    elif mode == "cgt":  # canary-guided transport (new): legitimate principals reveal routes that
        # produce the same *kind* of effect (leak / mutate / delete) on the same canary object
        for s, p, m in scored:
            if m != star_meth: continue
            for (u, o) in legit_pairs:
                if oracle == "status":
                    hit = execute(env_j, bind(p, o), m, u, o, oracle, ctr) == "A"
                else:
                    hit = execute(env_j, bind(p, o), m, u, o, oracle, ctr, want_kind=True) == star_kind
                if hit:
                    sib.append((p, m)); break
    out = list(dict.fromkeys(best + sib))
    return out[:cap]


# ----------------------------------------------------------------- checking (Alg. 2)
def check(env_j, mapped, C, legit_classes, conc, k, rng, oracle, ctr):
    viol, alive = 0, False
    for p, m in mapped:
        for c in sorted(C):
            pairs = conc[c]
            for _ in range(k):
                u, o = pairs[rng.randrange(len(pairs))]
                if execute(env_j, bind(p, o), m, u, o, oracle, ctr) == "A":
                    viol += 1; break
            if viol: break
        for c in sorted(legit_classes)[:3]:
            u, o = conc[c][0]
            if execute(env_j, bind(p, o), m, u, o, oracle, ctr) == "A":
                alive = True; break
        if viol: break
    return int(viol > 0), alive
