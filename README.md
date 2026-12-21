<h1 align="center">ContextKnapsackLab</h1>

<p align="center"><strong>Choose the highest-utility context that actually fits.</strong></p>

<p align="center">
  <a href="https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="LICENSE"><img alt="License: 0BSD" src="https://img.shields.io/badge/License-0BSD-27A07D"></a>
</p>

<p align="center"><strong>English</strong> · <a href="README.zh-CN.md">简体中文</a> · <a href="examples/">Examples</a> · <a href="tests/">Tests</a></p>

<p align="center"><img src="assets/demo.svg" alt="Actual local verification results" width="850"></p>

## Install

Requires Python 3.11+. Install from source:

```bash
git clone https://github.com/llwwx/ContextKnapsackLab.git
cd ContextKnapsackLab
python -m pip install .
```

## What problem does it solve?

An agent has more context than its token budget permits: retrieved passages, memory, tool results and protected instructions. Greedy selection by value-to-token ratio may waste capacity. ContextKnapsackLab solves the integer 0/1 knapsack problem exactly, reserving mandatory context first.

**No model calls, tokenizers, GPU, API keys or third-party runtime dependencies.** You supply measured token counts and utility scores.

| Capability | Behavior |
| --- | --- |
| Required context | Reserved before optional chunks are considered |
| Exact optimization | Maximize total supplied utility under the budget |
| Deterministic results | Equal utility prefers fewer tokens, then lexicographically smallest sorted IDs |
| Machine-readable evidence | Selected/omitted IDs, used and unused budget, and infeasibility reports |

## Quick start

```bash
contextknapsacklab examples/clean.json --json
contextknapsacklab examples/flagged.json --json
```

Without installing the CLI, you can run `python contextknapsacklab.py examples/clean.json --json`.

### Worked example: why greedy selection loses

The [clean fixture](examples/clean.json) uses a 10-token budget and this set of chunks:

| Chunk ID | Tokens | Utility | Required |
| --- | ---: | ---: | :---: |
| required | 1 | 0 | Yes |
| A | 5 | 9 | No |
| B | 4 | 7 | No |
| C | 3 | 6 | No |

Ranking by utility per token picks C, then A: utility 15, leaving one unused token. The exact solver selects A and B instead: utility 16 and no wasted capacity.

Actual output:

```json
{
  "schema_version": 1,
  "ok": true,
  "summary": {
    "budget": 10,
    "used_tokens": 10,
    "unused_tokens": 0,
    "total_value": 16
  },
  "details": {
    "selected": ["A", "B", "required"],
    "omitted": ["C"]
  }
}
```

When required chunks alone exceed the budget, the [flagged fixture](examples/flagged.json) produces a clear negative result: required_tokens=2 for budget=1 and `ok=false`. Both exact reports are available in [examples/](examples/).

## Input contract

| Field | Type and limits |
| --- | --- |
| `budget` | Integer, 0–100,000 |
| `chunks` | Array, at most 200 rows |
| `chunks[].id` | Unique nonempty string |
| `chunks[].tokens` | Positive integer, 1–100,000 |
| `chunks[].value` | Nonnegative integer, 0–1,000,000 |
| `chunks[].required` | Optional Boolean, false by default |

The solver also caps the effective optional-candidate budget state count at two million. Required, impossible and zero-utility chunks do not expand the dynamic-programming search; the search budget is capped by the combined candidate cost.

## Python API

```python
import json
from pathlib import Path
from contextknapsacklab import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
if result["ok"]:
    selected = set(result["details"]["selected"])
    print(selected)
```

Use selected IDs to reconstruct context in your application's desired order. The report sorts IDs for determinism rather than imposing a prompt order.

## Exit codes and scope

| Exit | Meaning |
| --- | --- |
| 0 | Feasible optimal selection found |
| 1 | Required context exceeds the budget |
| 2 | Invalid input or exact-DP limit exceeded |

This is a budget optimization tool, not a semantic ranking model. It does not estimate token counts, verify that a protected chunk is sufficient, or infer utility. The optimization assumes independent indivisible chunks and additive supplied utility. The underlying knapsack algorithm is established; related tools include [ctxfit](https://github.com/Amarel-Taylor-Scott/ctxfit/). This implementation focuses on mandatory context, reproducible ties, and explicit feasibility checks.

The tests include exhaustive small-instance oracles for objective, feasibility and tie rules, along with real CLI acceptance checks.

## Development and verification

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml) checks builds and tests on Linux, Windows, and macOS. See [Contributing](CONTRIBUTING.md), [Changelog](CHANGELOG.md), and the [0BSD license](LICENSE).

Issues with reproducible counterexamples are welcome; please do not share private datasets, keys, or sensitive artifacts.
