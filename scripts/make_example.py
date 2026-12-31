"""Write the made-up example: 11 invented people sort 60 pictures of rubbish into 3 bins."""
import csv, pathlib, random

BINS = ["glass", "paper", "plastic"]
SKILL = {"Ada": .95, "Bo": .9, "Cleo": .88, "Dev": .8, "Eli": .72, "Fay": .6, "Gus": .45, "Hana": .4}
ALWAYS = {"Ivo": "plastic", "Jun": "plastic", "Kit": "plastic"}
rnd = random.Random(12)
here = pathlib.Path(__file__).resolve().parent.parent / "src/labeltrust"
with open(here / "example.csv", "w", newline="") as f, open(here / "example_truth.csv", "w", newline="") as g:
    out, right = csv.writer(f), csv.writer(g)
    out.writerow(["item", "person", "answer"])
    right.writerow(["item", "answer"])
    for i in range(1, 61):
        truth = rnd.choice(BINS)
        right.writerow([f"photo {i:02}", truth])
        for p in sorted(rnd.sample([*SKILL, *ALWAYS], 7)):
            a = ALWAYS.get(p) or (truth if rnd.random() < SKILL[p] else rnd.choice([b for b in BINS if b != truth]))
            out.writerow([f"photo {i:02}", p, a])
