# Status: done

- Tests: `18 passed in 0.13s` (`uv run pytest`, from a clean copy)
- Demo: `uv run labeltrust demo`, offline, under a second

| Criterion | Evidence |
|---|---|
| 1. Answers and reliability | `test_two_good_people_beat_three_who_guess`, `test_reliability_is_close_to_the_truth` |
| 2. Same-answer people | `test_people_who_always_say_the_same_do_not_win`, `test_saying_the_same_is_fine_when_it_is_the_truth`, `test_a_few_answers_are_not_enough_to_accuse_someone` |
| 3. Confidence and list | `test_the_list_starts_with_the_split_vote`, `test_one_lone_answer_is_never_certain` |
| 4. The command | `test_check_writes_answers`, `test_repeated_and_blank_answers_are_reported`, `test_bad_files_get_a_plain_message` |
| 5. Demo page | `test_demo_page_stands_alone`, `test_page_escapes_names`, viewed at 1240 and 390 pixels |
| 6. Measured on set-aside jobs | 98.5% right against 94.1% for majority vote and 96.8% for Dawid-Skene, 95 jobs, 681,586 tasks, `study/test.json` |

The set-aside jobs were scored once, after the method was fixed. Nothing in it changed afterwards.

## Known gaps
- The same-answer check added nothing on the set-aside jobs. Its gain was seen in the design jobs only.
- Confidence is too low in the middle and slightly too high at the top.
- In a small table where everyone is good, even a 2 to 2 split can be called 98% sure. It still comes first on the list.
- Measured on tasks with three possible answers only.
