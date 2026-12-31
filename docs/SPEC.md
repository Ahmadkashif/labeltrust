# labeltrust: spec

**User.** Someone who paid or asked several people to label the same things, got different answers, and has no answer key.

**Done when**
1. From item, person and answer alone, it gives the likely right answer of each item and how reliable each person is.
2. People who give the same answer nearly every time can't win the vote by looking consistent. When that answer is simply the truth, nobody is accused.
3. Each answer has a confidence, and the least sure items are listed to look at again.
4. `labeltrust check` reads a CSV, reports blank and repeated answers, writes results, and explains broken files.
5. `labeltrust demo` works offline and writes one page that also works on a phone.
6. It is measured on labels with known right answers, in jobs set aside before the method was designed.

**Not included.** Free text answers, several right answers for one item, drawing boxes, and judging why a person is unreliable.
