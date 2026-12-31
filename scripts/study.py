"""Score the methods on each task set alone. Usage: study.py design | test

A tie between answers gets a part of the point, for every method. The interval comes
from drawing whole task sets again.
"""
import collections, json, math, multiprocessing, pathlib, random, sys

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
from labeltrust import judge

EDGES = [0, .5, .6, .7, .8, .9, .95, .99, 1.01]


def majority(labels):
    v = collections.defaultdict(collections.Counter)
    for i, _, a in labels:
        v[i][a] += 1
    return {i: {a: n / sum(c.values()) for a, n in c.items()} for i, c in v.items()}


def dawid_skene(labels, k=3, rounds=40):
    """The classic method: a full table of mistakes for every person."""
    best = majority(labels)
    votes = collections.defaultdict(list)
    for i, p, a in labels:
        votes[i].append((p, a))
    for _ in range(rounds):
        table = collections.defaultdict(lambda: [[0.01 / k] * k for _ in range(k)])
        mix = [1e-9] * k
        for i, v in votes.items():
            for y, c in best[i].items():
                mix[y] += c
                for p, a in v:
                    table[p][y][a] += c
        logs = {p: [[math.log(x / sum(row)) for x in row] for row in t] for p, t in table.items()}
        n, moved = sum(mix), 0.0
        for i, v in votes.items():
            s = [math.log(mix[y] / n) + sum(logs[p][y][a] for p, a in v) for y in range(k)]
            top = max(s)
            e = [math.exp(x - top) for x in s]
            new = {y: e[y] / sum(e) for y in range(k)}
            moved = max(moved, max(abs(new[y] - best[i].get(y, 0)) for y in range(k)))
            best[i] = new
        if moved < 1e-4:
            break
    return best


def ours(labels, apart=True):
    return {x.name: x.chances for x in judge.solve(labels, apart)[0]}


METHODS = {"labeltrust": ours, "majority vote": majority, "weighing people by reliability": lambda x: ours(x, False), "Dawid-Skene": dawid_skene}


def one(job):
    name, kind, labels, truth = job
    out = {"set": name, "kind": kind, "items": len(truth), "labels": len(labels), "same answer people": len(judge.same_answer(labels)), "people": len({p for _, p, _ in labels})}
    for m, f in METHODS.items():
        rows = []
        for i, c in f(labels).items():
            top = max(c.values())
            tie = [a for a, x in c.items() if x >= top - 1e-9]
            rows.append((top, (truth[i] in tie) / len(tie)))
        out[m] = rows
    return out


def jobs(part):
    z = np.load(ROOT / "data/labels.npz")
    sets = z["set"]
    cols = {c: z[c] for c in ("task", "worker", "answer", "truth", "kind")}
    for s in z[part + "_sets"]:
        a, b = np.searchsorted(sets, [s, s + 1])
        t, w, x, y = (cols[c][a:b].tolist() for c in ("task", "worker", "answer", "truth"))
        yield int(s), int(cols["kind"][a]), list(dict(((i, p), (i, p, v)) for i, p, v in zip(t, w, x)).values()), dict(zip(t, y))


def main(part):
    with multiprocessing.Pool(6, maxtasksperchild=8) as pool:
        got = []
        for r in pool.imap_unordered(one, jobs(part)):
            for m in METHODS:
                r[m] = np.array(r[m])
            got.append(r)
    got.sort(key=lambda r: r["set"])
    n = np.array([r["items"] for r in got])
    res = {"task sets": len(got), "items": int(n.sum()), "labels": sum(r["labels"] for r in got), "sets with a same-answer person": sum(r["same answer people"] > 0 for r in got)}
    right = {m: np.array([r[m][:, 1].sum() for r in got]) for m in METHODS}
    rnd = np.random.default_rng(1)
    draws = rnd.integers(0, len(got), (4000, len(got)))
    ci = lambda v: [round(100 * float(x), 2) for x in np.percentile(v, [2.5, 97.5])]
    share = lambda m, d: right[m][d].sum(1) / n[d].sum(1)
    res["right"] = {m: [round(100 * right[m].sum() / n.sum(), 2), *ci(share(m, draws))] for m in METHODS}
    res["lead"] = {m: [round(100 * (right["labeltrust"] - right[m]).sum() / n.sum(), 2), *ci(share("labeltrust", draws) - share(m, draws))] for m in METHODS if m != "labeltrust"}
    res["right, every set equal"] = {m: round(100 * float((right[m] / n).mean()), 2) for m in METHODS}
    res["by kind"] = {str(k): {"sets": int(sum(r["kind"] == k for r in got)), "items": int(sum(r["items"] for r in got if r["kind"] == k)),
                               **{m: round(100 * sum(r[m][:, 1].sum() for r in got if r["kind"] == k) / sum(r["items"] for r in got if r["kind"] == k), 2) for m in METHODS}} for k in sorted({r["kind"] for r in got})}
    res["look again"] = {}
    for m in METHODS:
        x = np.concatenate([r[m] for r in got])
        o = np.argsort(x[:, 0], kind="stable")
        bad = 1 - x[o, 1]
        res["look again"][m] = {f"share of all mistakes in the least sure {p}%": round(100 * float(bad[:len(bad) * p // 100].sum() / bad.sum()), 1) for p in (5, 10, 20)}
        res["look again"][m]["mistakes left after checking 10%"] = round(100 * float(bad[len(bad) // 10:].sum() / len(bad)), 2)
    x = np.concatenate([r["labeltrust"] for r in got])
    res["confidence"] = [{"from": a, "to": min(b, 1), "items": int(q.sum()), "said": round(100 * float(x[q, 0].mean()), 1), "right": round(100 * float(x[q, 1].mean()), 1)}
                         for a, b in zip(EDGES, EDGES[1:]) if (q := (x[:, 0] >= a) & (x[:, 0] < b)).any()]
    text = json.dumps(res, indent=1) + "\n"
    (ROOT / f"study/{part}.json").write_text(text)
    if part == "test":
        (ROOT / "src/labeltrust/results.json").write_text(text)
    print(text)


if __name__ == "__main__":
    main(sys.argv[1])
