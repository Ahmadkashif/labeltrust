"""The likely right answer for each item, and how far each person can be trusted.

Labels are (item, person, answer). Two steps are repeated until nothing changes:
  1. a person is as reliable as their answers are close to the current best answers
  2. the best answer of an item is the vote, weighed by reliability

One group is set apart first: people who give one answer nearly every time while the
others do not. They look very consistent, so plain weighing can end up trusting them.
"""
import collections
import dataclasses
import math

SAME, GAP, ENOUGH = 0.9, 0.3, 10    # share of one answer, distance from the others, answers needed to say so
SMALL = 0.6                         # the small fixed weight of a same-answer person
PULL = 5                            # a new person starts as five average answers
ROUNDS = 40


@dataclasses.dataclass
class Person:
    name: str
    answers: int
    reliability: float              # expected share of right answers
    same: str | None = None         # the answer given nearly every time


@dataclasses.dataclass
class Item:
    name: str
    answer: str
    confidence: float
    votes: dict                     # answer -> number of people
    chances: dict                   # answer -> chance


def same_answer(labels):
    """{person: answer} for people who give one answer nearly always while the others do not."""
    count = collections.defaultdict(collections.Counter)
    for _, person, answer in labels:
        count[person][answer] += 1
    found = {}
    for _ in range(6):
        rest = collections.Counter()
        for p, c in count.items():
            if p not in found:
                rest.update(c)
        if not rest:                # everyone is like that: compare with everyone
            for c in count.values():
                rest.update(c)
        total, now = sum(rest.values()), {}
        for p, c in count.items():
            answer, n = min(c.items(), key=lambda x: (-x[1], x[0]))
            share = n / sum(c.values())
            if sum(c.values()) >= ENOUGH and share >= SAME and share - rest[answer] / total >= GAP:
                now[p] = answer
        if now == found:
            break
        found = now
    return found


def solve(labels, apart=True):
    """labels: [(item, person, answer)], one answer per person and item. Returns (items, people)."""
    labels = list(labels)
    if not labels:
        return [], []
    answers = sorted({a for _, _, a in labels})
    k = max(2, len(answers))
    fixed = same_answer(labels) if apart else {}
    votes = collections.defaultdict(list)
    for i, p, a in labels:
        votes[i].append((p, a))
    best = {}
    for i, v in votes.items():
        s = collections.defaultdict(float)
        for p, a in v:
            s[a] += SMALL / 2 if p in fixed else 1.0
        t = sum(s.values())
        best[i] = {a: x / t for a, x in s.items()}
    given = collections.Counter(p for _, p, _ in labels)
    trust = {}
    for _ in range(ROUNDS):
        right = collections.defaultdict(float)
        for i, v in votes.items():
            b = best[i]
            for p, a in v:
                right[p] += b[a]
        free = [p for p in given if p not in fixed]
        usual = sum(right[p] for p in free) / max(1, sum(given[p] for p in free))
        trust = {p: (right[p] + PULL * usual) / (given[p] + PULL) for p in given}
        weight = {}
        for p, t in trust.items():
            t = min(max(t, 1 / k), 1 - 1e-4)
            weight[p] = SMALL if p in fixed else math.log(t * (k - 1) / (1 - t))
        moved = 0.0
        for i, v in votes.items():
            s = dict.fromkeys(best[i], 0.0)
            for p, a in v:
                s[a] += weight[p]
            top = max(s.values())
            e = {a: math.exp(x - top) for a, x in s.items()}
            total = sum(e.values()) + (k - len(e)) * math.exp(-top)      # answers nobody gave
            old = best[i]
            new = {a: x / total for a, x in e.items()}
            moved = max(moved, max(abs(new[a] - old[a]) for a in new))
            best[i] = new
        if moved < 1e-4:
            break
    items = []
    for i, v in votes.items():
        c = best[i]
        a = min(c, key=lambda a: (-round(c[a], 9), str(a)))
        items.append(Item(i, a, c[a], dict(collections.Counter(a for _, a in v)), c))
    return items, [Person(p, given[p], trust[p], fixed.get(p)) for p in given]


def look_again(items, most=None):
    """Items by doubt, the least sure first."""
    out = sorted(items, key=lambda x: (x.confidence, str(x.name)))
    return out if most is None else out[:most]
