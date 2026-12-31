"""Command line."""
import argparse
import collections
import csv
import json
import pathlib
import sys

from . import judge, page, table

HERE = pathlib.Path(__file__).parent


def plural(n, word):
    return f"{n:,} {word}{'' if n == 1 else 's'}"


def leaders(votes):
    top = max(votes.values())
    return [a for a, n in votes.items() if n == top]


def show(items, people, most):
    print("Who to trust")
    for p in sorted(people, key=lambda p: (p.same is not None, -p.reliability, p.name)):
        said = f"nearly always says {p.same!r}, counts little" if p.same else f"right about {100 * p.reliability:.0f}% of the time"
        print(f"  {p.name:<14} {said} ({plural(p.answers, 'answer')})")
    changed = sum(x.answer not in leaders(x.votes) for x in items)
    print(f"\n{plural(changed, 'answer')} {'differs' if changed == 1 else 'differ'} from the plain majority")
    print("\nLook at these again")
    for x in judge.look_again(items, most):
        votes = ", ".join(f"{a} {n}" for a, n in sorted(x.votes.items(), key=lambda v: (-v[1], v[0])))
        print(f"  {x.name:<14} {x.answer}, {100 * x.confidence:.0f}% sure   votes: {votes}")


def main(argv=None):
    ap = argparse.ArgumentParser(prog="labeltrust", description="When people label the same things and disagree: the likely right answers and who to trust.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("check", help="judge a CSV of labels")
    c.add_argument("labels", help="CSV with item, person, answer")
    c.add_argument("--out", help="write every item with its answer and confidence to this CSV")
    c.add_argument("--again", type=int, default=10, metavar="N", help="how many doubtful items to show (10)")
    c.add_argument("--json", action="store_true")
    d = sub.add_parser("demo", help="judge the made-up example and write demo/index.html")
    d.add_argument("--out", default="demo/index.html")
    a = ap.parse_args(argv)
    if a.cmd == "demo":
        labels, _, _ = table.read(HERE / "example.csv")
        with open(HERE / "example_truth.csv", newline="") as f:
            truth = {r["item"]: r["answer"] for r in csv.DictReader(f)}
        items, people = judge.solve(labels)
        print("Made-up example: 11 invented people sort 60 photos of rubbish into 3 bins.\n")
        show(items, people, 6)
        ours = sum(x.answer == truth[x.name] for x in items)
        plain = sum((truth[x.name] in leaders(x.votes)) / len(leaders(x.votes)) for x in items)
        print(f"\nRight answers: labeltrust {ours} of {len(items)}, majority vote {plain:.1f} (a tie counts in part)")
        out = pathlib.Path(a.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(page.build(labels, items, people, truth), encoding="utf-8")
        print(f"Page written to {out}")
        return 0
    try:
        if a.again < 0:
            raise table.BadTable("--again must be 0 or more")
        labels, blank, repeated = table.read(a.labels)
        items, people = judge.solve(labels)
        if a.out:
            with open(a.out, "w", newline="", encoding="utf-8") as f:
                w = csv.writer(f)
                w.writerow(["item", "answer", "confidence"])
                w.writerows([x.name, x.answer, f"{x.confidence:.4f}"] for x in items)
    except (OSError, UnicodeDecodeError, table.BadTable) as err:
        print(f"labeltrust: {err}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"items": [{"item": x.name, "answer": x.answer, "confidence": round(x.confidence, 4), "votes": x.votes} for x in items],
                          "people": [{"person": p.name, "answers": p.answers, "reliability": round(p.reliability, 4), "always_says": p.same} for p in people],
                          "look_again": [x.name for x in judge.look_again(items, a.again)]}, indent=1, ensure_ascii=False))
        return 0
    print(f"{plural(len(items), 'item')}, {plural(len(people), 'person').replace('persons', 'people')}, {plural(len(labels), 'answer')}")
    if blank:
        print(f"{plural(blank, 'empty answer')} skipped")
    if repeated:
        print(f"{plural(repeated, 'repeated answer')}: only the last one counts")
    few = sum(sum(x.votes.values()) < 3 for x in items)
    if few:
        print(f"{plural(few, 'item')} with fewer than 3 answers: be careful with those")
    print()
    show(items, people, a.again)
    return 0
