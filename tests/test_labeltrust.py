import csv
import json
import random
import re

import pytest

from labeltrust import cli, judge, page


def crowd(skills, n=120, answers="abc", each=None, seed=1, truth=None, always=None):
    """Made-up labels with known right answers."""
    rnd, labels, right = random.Random(seed), [], {}
    everyone = [*skills, *(always or {})]
    for i in range(n):
        right[i] = truth or rnd.choice(answers)
        for p in rnd.sample(everyone, each or len(everyone)):
            a = (always or {}).get(p) or (right[i] if rnd.random() < skills[p] else rnd.choice([x for x in answers if x != right[i]]))
            labels.append((i, p, a))
    return labels, right


def share(items, right):
    return sum(x.answer == right[x.name] for x in items) / len(items)


def save(path, rows, head=("item", "person", "answer")):
    with open(path, "w", newline="") as f:
        csv.writer(f).writerows([head, *rows])
    return str(path)


def run(capsys, *args):
    code = cli.main(list(args))
    return code, capsys.readouterr()


# 1. Right answers and reliable people
def test_two_good_people_beat_three_who_guess():
    labels, right = crowd({"g1": .97, "g2": .95, "x": .34, "y": .34, "z": .34}, n=300)
    items, people = judge.solve(labels)
    plain = sum(max(set(v), key=v.count) == right[i] for i, v in ((i, [a for j, _, a in labels if j == i]) for i in right)) / len(right)
    assert share(items, right) > .9 > plain
    assert {p.name for p in sorted(people, key=lambda p: -p.reliability)[:2]} == {"g1", "g2"}


def test_reliability_is_close_to_the_truth():
    skills = {"a": .95, "b": .9, "c": .8, "d": .7, "e": .6}
    _, people = judge.solve(crowd(skills, n=500)[0])
    assert all(abs(p.reliability - skills[p.name]) < .06 for p in people)


# 2. People who always give the same answer
def test_people_who_always_say_the_same_do_not_win():
    labels, right = crowd({"a": .85, "b": .8, "c": .8, "d": .75}, n=200, always={"s1": "b", "s2": "b", "s3": "b"})
    items, people = judge.solve(labels)
    assert {p.name: p.same for p in people if p.same} == {"s1": "b", "s2": "b", "s3": "b"}
    assert share(items, right) > .85
    assert share(judge.solve(labels, apart=False)[0], right) < share(items, right)


def test_saying_the_same_is_fine_when_it_is_the_truth():
    labels, right = crowd({"a": .97, "b": .96, "c": .9, "d": .9}, n=80, truth="b")
    items, people = judge.solve(labels)
    assert not any(p.same for p in people) and share(items, right) == 1


def test_a_few_answers_are_not_enough_to_accuse_someone():
    labels, _ = crowd({"a": .9, "b": .9, "c": .9}, n=60)
    assert judge.same_answer(labels + [(i, "new", "a") for i in range(9)]) == {}


# 3. Confidence and the list to look at again
def test_the_list_starts_with_the_split_vote():
    # The confidence itself can still be high here (98%). README.md lists that as a limit.
    labels, _ = crowd({"a": .95, "b": .95, "c": .95, "d": .95}, n=60)
    split = [("odd", "a", "a"), ("odd", "b", "b"), ("odd", "c", "a"), ("odd", "d", "b")]
    items, _ = judge.solve(labels + split)
    first, second = judge.look_again(items, 2)
    assert first.name == "odd" and first.confidence < second.confidence


def test_one_lone_answer_is_never_certain():
    items, _ = judge.solve([("only", "p", "x")])
    assert items[0].answer == "x" and items[0].confidence < 1


def test_everyone_agrees_and_empty_input():
    items, _ = judge.solve([(i, p, "x") for i in range(20) for p in "abc"])
    assert all(x.answer == "x" and 0 < x.confidence <= 1 for x in items)
    assert judge.solve([]) == ([], [])


def test_order_of_the_rows_does_not_matter():
    labels, _ = crowd({"a": .9, "b": .7, "c": .6, "d": .5}, n=80)
    mixed = labels[:]
    random.Random(3).shuffle(mixed)
    get = lambda x: {i.name: (i.answer, round(i.confidence, 6)) for i in judge.solve(x)[0]}
    assert get(labels) == get(mixed)


# 4. The command
def test_check_writes_answers(tmp_path, capsys):
    labels, _ = crowd({"a": .9, "b": .9, "c": .8}, n=30)
    out = tmp_path / "out.csv"
    code, said = run(capsys, "check", save(tmp_path / "l.csv", labels), "--out", str(out), "--json")
    got = json.loads(said.out)
    assert code == 0 and len(got["items"]) == 30 and len(got["people"]) == 3 and len(got["look_again"]) == 10
    assert len(list(csv.DictReader(open(out)))) == 30


def test_repeated_and_blank_answers_are_reported(tmp_path, capsys):
    f = save(tmp_path / "l.csv", [("1", "a", "x"), ("1", "a", "y"), ("1", "b", ""), ("1", "c", "y")])
    code, said = run(capsys, "check", f)
    assert code == 0 and "1 repeated answer:" in said.out and "1 empty answer skipped" in said.out and "2 answers" in said.out
    assert "1 item with fewer than 3 answers" in said.out


@pytest.mark.parametrize("text, words", [("a,b\n1,2\n", "missing column"), ("item,person,answer\n,p,x\n", "line 2"), ("item,person,answer\n", "no answers"), ("", "missing column")])
def test_bad_files_get_a_plain_message(tmp_path, capsys, text, words):
    f = tmp_path / "l.csv"
    f.write_text(text)
    code, said = run(capsys, "check", str(f))
    assert code == 2 and words in said.err


def test_missing_file(tmp_path, capsys):
    assert run(capsys, "check", str(tmp_path / "no.csv"))[0] == 2


# 5. The demo
def test_demo_page_stands_alone(tmp_path, capsys):
    out = tmp_path / "p" / "index.html"
    code, said = run(capsys, "demo", "--out", str(out))
    text = out.read_text()
    assert code == 0 and "Made-up example" in said.out and "This example is made up" in text
    assert not re.search(r"https?://|<link|<img|src=", text) and text.count("<button data-i") == 60


def test_page_escapes_names():
    labels = [(f"</script><b>{i}", "<i>p", a) for i, a in enumerate("xyx")] + [(f"</script><b>{i}", "q", "x") for i in range(3)]
    items, people = judge.solve(labels)
    text = page.build(labels, items, people, {x.name: "x" for x in items})
    assert "<i>p" not in text and text.count("</script>") == 2 and "<b>0" not in text.split("<script type")[0]
