"""Read labels from a CSV file."""
import csv


class BadTable(ValueError):
    pass


def read(path):
    """Returns (labels, blank, repeated). A person's last answer for an item counts."""
    got, blank, repeated = {}, 0, 0
    with open(path, newline="", encoding="utf-8-sig") as f:
        rows = csv.DictReader(f)
        missing = {"item", "person", "answer"} - set(rows.fieldnames or [])
        if missing:
            raise BadTable(f"missing column: {', '.join(sorted(missing))}")
        for n, r in enumerate(rows, 2):
            item, person, answer = ((r[c] or "").strip() for c in ("item", "person", "answer"))
            if not item or not person:
                raise BadTable(f"line {n}: the item or the person is empty")
            if not answer:
                blank += 1
                continue
            repeated += (item, person) in got
            got[item, person] = answer
    if not got:
        raise BadTable("no answers in the file")
    return [(i, p, a) for (i, p), a in got.items()], blank, repeated
