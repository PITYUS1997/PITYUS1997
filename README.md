<img src="assets/header.svg" width="100%" alt="PITYUS1997. I look for wrong numbers that the tests accept. Behind the text, two curves for the same solar cell: near breakdown the slope pvlib returned is 11 times too steep.">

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

## Reports and fixes

| Project | What was wrong | State on 30 December 2026 |
|---|---|---|
| pvlib | Slopes near solar cell breakdown did not match the current ([3071](https://github.com/pvlib/pvlib-python/issues/3071)) | Confirmed, [fix](https://github.com/pvlib/pvlib-python/pull/3072) approved |
| pvlib | Water vapour from MERRA-2 came back in mm instead of cm ([3074](https://github.com/pvlib/pvlib-python/issues/3074)) | Reported |
| pvlib | The snow model stopped on daily data with pandas 3 ([3070](https://github.com/pvlib/pvlib-python/issues/3070)) | Reported |
| MetPy | The critical angle depended on the order of the pressure levels ([4262](https://github.com/Unidata/MetPy/issues/4262)) | Reported |
| MetPy | A wind direction in words lost its second word ([4261](https://github.com/Unidata/MetPy/issues/4261)) | Reported |
| SciPy | `block_diag` lost the first block when given a generator | [Fix](https://github.com/scipy/scipy/pull/27504) waiting for review |
| OpenBLAS on conda-forge | Crash on AMD Zen 4 and Zen 5 under Windows | [Backport](https://github.com/conda-forge/openblas-feedstock/pull/201) of the existing fix, waiting for review |

## Recent activity

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/activity-dark.svg">
  <img src="assets/activity-light.svg" width="100%" alt="Timeline of my public issues, pull requests, commits and comments in each project over the last 30 days">
</picture>

[`activity.py`](activity.py) draws this chart from public GitHub data.
