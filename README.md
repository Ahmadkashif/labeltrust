# labeltrust

You asked several people to label the same things and they disagree, with no answer key to settle it. labeltrust works out who is reliable, which answer is probably right, and which items you should look at yourself.

![An answer sheet with a row for each person, their reliability, and how the votes for one photo were weighed](demo/screenshot.png)

## Quick start

```sh
uv run labeltrust demo                         # a made-up example, writes demo/index.html
uv run labeltrust check labels.csv --out answers.csv
```

`labels.csv` needs three columns: `item`, `person`, `answer`. Add `--json` for all the details.

```
Who to trust
  Ada            right about 88% of the time (41 answers)
  Hana           right about 36% of the time (36 answers)
  Ivo            nearly always says 'plastic', counts little (41 answers)

Look at these again
  photo 43       glass, 39% sure   votes: plastic 4, glass 2, paper 1
```

## How it works

Two steps repeat until nothing changes. A person is as reliable as their answers are close to the current best answers. The best answer of an item is the vote, weighed by reliability. This idea is old and well known.

One thing is added. Some people give the same answer nearly every time. They agree with each other perfectly, so plain weighing can end up trusting them most. labeltrust finds them first: at least 10 answers, 90% of them the same, and 30 points more often than the others give it. They get one small fixed vote.

There are no fitted weights, and no language model is used. The few settings are at the top of `src/labeltrust/judge.py`.

## Results

NetEase asked people which of three gestures is the odd one out, and published 6 million answers with the right ones. Each job was judged alone, without the key. 341 jobs were used for design. The other 95 were set aside and scored once.

| Share of right answers | 95 set-aside jobs | 341 design jobs |
|---|---|---|
| **labeltrust** | **98.5%** (96.2 to 99.6) | **93.6%** |
| The same without the same-answer check | 98.5% | 92.5% |
| Dawid-Skene, the classic method | 96.8% | 90.8% |
| Majority vote | 94.1% | 89.7% |

On the set-aside jobs it beats majority vote by 4.4 points (95% interval 3.9 to 4.8) and Dawid-Skene by 1.7 (1.5 to 1.9).

**The same-answer check brought nothing on the set-aside jobs.** Nearly all of those are one kind of task, where few people behave that way. In the design jobs it added 1.1 points. In one kind of task there, most people nearly always gave the same answer, and it raised the score from 69.6% to 88.3% (majority vote: 87.1%). The check was designed on those jobs, so take that gain as a promise, not a proof.

**How sure is "sure"?** On the set-aside jobs:

| It said | It was right |
|---|---|
| 55% | 88.2% |
| 75% | 98.2% |
| 93% | 98.6% |
| 99.7% | 99.1% |

So it is too careful when in doubt and a little too sure at the top. On the design jobs the numbers were closer. Use the confidence to sort, not as an exact chance.

**Looking again** at the least sure 10% finds 37% of the mistakes on the set-aside jobs and 46% on the design jobs. If a person fixed all of those, 0.95% mistakes would remain, against 2.38% when starting from majority vote. The rest of the mistakes look certain and aren't on the list.

## Limits

- If most people make the same mistake, it makes that mistake too, and looks sure about it.
- In a small table where everyone is good, tiny differences between people weigh too much. A made-up 2 to 2 split was called 98% sure. It still came first on the list to look at again.
- All measured tasks had three possible answers and about six votes. Other shapes were tried only on small made-up data.
- Someone who gives the same answer because it is right for their share of the items can be set apart by mistake. Check before you accuse anyone.
- Judge jobs separately when you can. In the design part that worked better than one big table, because people behave differently from job to job.
- The first million labels, all in design jobs, had been looked at before the split. Two simple methods were scored on them.
- Everything is held in memory. 40,000 labels take under a second.

## Repeat the study

`DATA_LICENSES.md` has the download. Then:

```sh
uv run --group study python -I scripts/extract.py data
uv run --group study python scripts/study.py design    # or: test
```

## Data

NetEaseCrowd, CC BY-SA 4.0. None of it is in this repo, only scores. The example is made up. See `DATA_LICENSES.md`. The code is MIT.
