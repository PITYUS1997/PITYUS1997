<img src="assets/header.svg" width="100%" alt="PiTyUs. I find wrong numbers in scientific code that its tests accept. samecall checked 8,876 calls in eight libraries and found 51 answers that changed with the form of the input. Below: a confirmed pvlib error, and which form of input changed the answers.">

Scientific code can give a wrong number without an error or a warning, while all its tests pass. I build tools that find those numbers, check each case, report it to the project, and send a fix when the maintainers want one.

<img src="assets/discord.svg" height="40" alt="Discord: pityus">

I am available for work in Python, Lua, JavaScript and React. Write to **pityus** on Discord.

## My tools

### [samecall](https://github.com/PITYUS1997/samecall)

The same numbers in another form should give the same answer. samecall is a pytest plugin that watches the calls your tests already make, repeats them with integers, lists, read-only arrays or another memory order, and reports every answer that changes. You write no new tests.

```
pytest --samecall=mylib.calc
```

I ran it on the test suites of eight scientific libraries, among them SciPy, scikit-learn and MetPy: 41,040 comparisons and 51 findings, 14 of which may be intended.

### [NumFault](https://github.com/PITYUS1997/numfault)

Which scientific errors would your tests miss? NumFault plants one small error at a time in a copy of your code, such as an angle read as radians, and runs your tests on it. If they still pass, you have found a blind spot. It is an early prototype.

```
numfault scan path/to/project --package src/mypackage
```

## Overview

<img src="assets/overview.svg" width="100%" alt="Totals of my public work, the hours I work in, the languages I use and my repositories. The same details are on my repositories page.">

## Reports and fixes

<!-- list starts -->
| Project | Contribution | Date | State |
|---|---|---|---|
| MetPy | [Fix sort index order in critical\_angle](https://github.com/Unidata/MetPy/pull/4267 "Pull request 4267, 0 comments") | 31 Dec 2026 | Waiting for review |
| pvlib-python | [get\_merra2 returns precipitable\_water in mm instead of cm](https://github.com/pvlib/pvlib-python/issues/3074 "Issue 3074, 0 comments") | 30 Dec 2026 | Reported |
| openblas-feedstock | [Backport fix for crash on AMD Zen 4/5 on Windows](https://github.com/conda-forge/openblas-feedstock/pull/201 "Pull request 201, 1 comments") | 30 Dec 2026 | Waiting for review |
| scipy | [BUG: sparse: keep all blocks of a generator in `block_diag`](https://github.com/scipy/scipy/pull/27504 "Pull request 27504, 0 comments") | 30 Dec 2026 | Waiting for review |
| pvlib-python | [Fix bishop88 gradients when breakdown\_factor is not zero](https://github.com/pvlib/pvlib-python/pull/3072 "Pull request 3072, 1 comments") | 29 Dec 2026 | Approved |
| pvlib-python | [bishop88 gradients do not match the current when breakdown\_factor is not 0](https://github.com/pvlib/pvlib-python/issues/3071 "Issue 3071, 5 comments") | 29 Dec 2026 | Answered by a maintainer |
| pvlib-python | [snow.fully\_covered\_nrel raises TypeError on daily data with pandas 3](https://github.com/pvlib/pvlib-python/issues/3070 "Issue 3070, 1 comments") | 29 Dec 2026 | Reported |
| MetPy | [critical\_angle depends on the order of the pressure levels](https://github.com/Unidata/MetPy/issues/4262 "Issue 4262, 4 comments") | 29 Dec 2026 | Reported |
| MetPy | [angle\_to\_direction(full=True) drops the second word for a single angle](https://github.com/Unidata/MetPy/issues/4261 "Issue 4261, 1 comments") | 29 Dec 2026 | Reported |
<!-- list ends -->

## Activity

Pick a period.

<details>
<summary><b>Day</b>, last 24 hours, by hour</summary>
<br>
<img src="assets/day.svg" width="100%" alt="My public issues, pull requests, commits and comments in each project, last 24 hours, by hour">
</details>

<details open>
<summary><b>Week</b>, last 7 days</summary>
<br>
<img src="assets/week.svg" width="100%" alt="My public issues, pull requests, commits and comments in each project, last 7 days">
</details>

<details>
<summary><b>Month</b>, last 30 days</summary>
<br>
<img src="assets/month.svg" width="100%" alt="My public issues, pull requests, commits and comments in each project, last 30 days">
</details>

<details>
<summary><b>Year</b>, last 52 weeks</summary>
<br>
<img src="assets/year.svg" width="100%" alt="My public issues, pull requests, commits and comments in each project, last 52 weeks">
</details>

[`activity.py`](activity.py) updates the overview, the list and these charts from public GitHub data every three hours.
