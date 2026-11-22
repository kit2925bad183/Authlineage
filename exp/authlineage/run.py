"""Run all methods on AuthLineage-Synth instances and write one row per (instance, release) unit."""
import csv, json, random, sys, time
from multiprocessing import Pool
from bench import generate_instance, make_fixture, build_app, allowed
from core import (Counter, alpha, class_space, probe, synthesize, transport, check, execute, bind)

K = 10
METHODS = ["AL-CGT", "AL-STATIC", "AL-SIG", "AL-EXACT", "AL-FLIP", "AL-STATUS", "B1-PoC", "B4-DIFF"]


def poc_pair(fix, users, objs):
    byid = {u.id: u for u in users}
    if fix == "REVOKE-read":
        u = byid["t1-user-revoked-0"]
        o = next(o for o in objs.values() if o.owner == u.id and o.life == "active")
    else:
        u = byid["t1-user-active-0"]
        o = next(o for o in objs.values() if o.owner == "t1-user-active-1" and o.life == "active")
    return u, o


def env_of(rel, users, objs):
    app, db = build_app(rel, users, objs)
    return (app, db, app.test_client())


def ground_truth(rel, act, env, users, objs):
    """Exhaustive check: does any route of the fixed action allow a request the intended policy denies?"""
    ctr = Counter()
    icl, ifl = rel.intended[act]
    for r in rel.routes():
        if r["action"] != act: continue
        for o in objs.values():
            for u in [None] + users:
                if allowed(icl, ifl, u, o): continue
                if execute(env, bind(r["path"], o), r["method"], u, o, "effect", ctr) == "A":
                    return 1
    return 0


def run_instance(seed):
    chain, labels, meta = generate_instance(seed)
    users, objs = make_fixture(seed)
    conc = class_space(users, objs)
    classes = sorted(conc)
    act = meta["action"]
    envs = [env_of(r, users, objs) for r in chain]
    star = next(r for r in chain[1].routes() if r["kind"] == "primary" and r["action"] == act)
    sp, sm = star["path"], star["method"]
    pu, po = poc_pair(meta["fix"], users, objs)
    poc_class, poc_url = alpha(pu, po), bind(sp, po)
    rng = random.Random(seed * 31 + 1)
    rows = []

    syn = {}
    for oracle in ("effect", "status"):
        c = Counter()
        Mm = probe(envs[0], sp, sm, classes, conc, K, rng, oracle, c)
        Mp = probe(envs[1], sp, sm, classes, conc, K, rng, oracle, c)
        C, F = synthesize(Mm, Mp, poc_class, classes)
        L = sorted(x for x in classes if Mp[x] == "A" and x[0] != "anon")
        legit = [conc[x][0] for x in L[:2]]
        kind = None
        if legit and oracle == "effect":
            u0, o0 = legit[0]
            kind = execute(envs[1], bind(sp, o0), sm, u0, o0, "effect", c, want_kind=True)
        syn[oracle] = dict(C=C, F=F, Mp=Mp, L=L, legit=legit, cost=c.n, kind=kind)
    E = syn["effect"]
    inv_size = len(E["C"]) if E["C"] is not None else 0

    for j in range(2, 6):
        env = envs[j]
        rel = chain[j]
        res, cost, unver = {}, {}, {}
        tr = {}
        for mode in ("sig", "static", "cgt"):
            c = Counter(); tr[mode] = (transport(env, sp, sm, mode, E["legit"], rng, "effect", c, star_kind=E["kind"]), c.n)
        def al(Cset, mode, name, syncost):
            if Cset is None:
                res[name], cost[name], unver[name] = 0, syncost, True; return
            c = Counter()
            v, alive = check(env, tr[mode][0], Cset, E["L"], conc, K, rng, "effect", c)
            res[name], cost[name], unver[name] = v, syncost + tr[mode][1] + c.n, (not alive and not v)
        al(E["C"], "cgt", "AL-CGT", E["cost"])
        al(E["C"], "static", "AL-STATIC", E["cost"])
        al(E["C"], "sig", "AL-SIG", E["cost"])
        al({poc_class} if E["C"] is not None else None, "cgt", "AL-EXACT", E["cost"])
        al(E["F"] if E["C"] is not None else None, "cgt", "AL-FLIP", E["cost"])
        S = syn["status"]
        if S["C"] is None:
            res["AL-STATUS"], cost["AL-STATUS"], unver["AL-STATUS"] = 0, S["cost"], True
        else:
            c = Counter()
            mapped = transport(env, sp, sm, "cgt", S["legit"], rng, "status", c)
            v, alive = check(env, mapped, S["C"], S["L"], conc, K, rng, "status", c)
            res["AL-STATUS"], cost["AL-STATUS"], unver["AL-STATUS"] = v, S["cost"] + c.n, (not alive and not v)
        c = Counter()
        res["B1-PoC"] = int(execute(env, poc_url, sm, pu, po, "effect", c) == "A"); cost["B1-PoC"] = c.n; unver["B1-PoC"] = False
        c = Counter(); flag = 0
        Mp = E["Mp"]
        for p, m in tr["cgt"][0]:
            Mj = probe(env, p, m, classes, conc, K, rng, "effect", c)
            if any(Mp[x] == "D" and Mj[x] == "A" for x in classes):
                flag = 1; break
        res["B4-DIFF"], cost["B4-DIFF"], unver["B4-DIFF"] = flag, E["cost"] + tr["cgt"][1] + c.n, False
        gt = ground_truth(rel, act, env, users, objs)
        row = dict(seed=seed, release=j, fix=meta["fix"], op=meta["op"] or "", inject_at=meta["inject_at"] or "",
                   refix_at=meta["refix_at"] or "", events="|".join(rel.events), y=labels[j], y_exhaustive=gt,
                   intended_relaxed=int("OWNER_ADMIN_OR_MGR" in rel.intended[act][0]),
                   synth_ok=int(E["C"] is not None), inv_classes=inv_size, flip_classes=len(E["F"]),
                   n_mapped_cgt=len(tr["cgt"][0]), n_mapped_static=len(tr["static"][0]), n_mapped_sig=len(tr["sig"][0]))
        for mth in METHODS:
            row[mth] = res[mth]; row["cost_" + mth] = cost[mth]; row["unver_" + mth] = int(unver[mth])
        rows.append(row)
    return rows


if __name__ == "__main__":
    split, out = sys.argv[1], sys.argv[2]
    seeds = range(0, 30) if split == "dev" else range(1000, 1150)
    t0 = time.time()
    with Pool(2) as pool:
        allrows = [r for rows in pool.imap(run_instance, seeds) for r in rows]
    with open(out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(allrows[0].keys())); w.writeheader(); w.writerows(allrows)
    print(f"{len(allrows)} units in {time.time()-t0:.0f}s -> {out}")
