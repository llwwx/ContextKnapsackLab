<div align="center">

<img src="assets/banner.svg" alt="ContextKnapsackLab · Only one paper variant can enter the context alongside independent evidence" width="100%">

**Choose the most valuable combination of context chunks without paying for multiple versions of the same source.**

**English** · [简体中文](README.zh-CN.md) · [Actions](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml)

[Quick start](#quick-start) · [Integration](#integration) · [Input and output](#input-and-output) · [CLI reference](#cli-reference) · [Development](#development)

</div>

A seven-token passage crowds out a six-token evidence item. Choosing its three-token summary instead leaves room for **both sources**.

## One minute · Choose the full passage or its summary

The full passage costs 7 tokens and the summary costs 3. Give both `"alternative_group":"paper"` to avoid selecting the same evidence twice. With a budget of 10, the summary and independent evidence yield value 17.

Run from the checkout with Python 3.11+. No install needed.

```bash
python contextknapsacklab.py examples/exclusive_variants.json --json
```

[Input](examples/exclusive_variants.json) · [Full report](examples/exclusive_variants.report.json) · Exit `0` · `details.selected`

```json
["abstract", "evidence"]
```

Each optional group accepts zero or one item. A required member excludes its siblings. Multiple required members in one group return review with the conflicting IDs. The exact dynamic program compares total value, then fewer tokens, then sorted IDs. Group names are supplied by the caller. The tool does not measure semantic overlap.

<img src="assets/demo.svg" alt="exclusive_variants.json · ContextKnapsackLab terminal output and exit 0" width="100%">

## Why ContextKnapsackLab?

- Mandatory context exceeds the budget.
- A large chunk crowds out a better pair.
- A greedy selection wastes tokens.

<img src="assets/concept.svg" alt="Only one paper variant can enter the context alongside independent evidence" width="100%">

`abstract` contributes 8 points and `evidence` adds 9. The optimal selection uses **9 of 10 tokens**. The unused token cannot buy another item.

## Quick start

Run the script directly from the checkout with **Python 3.11+**. The runtime uses only the standard library.

```bash
python contextknapsacklab.py examples/clean.json
python -m pip install .
contextknapsacklab examples/clean.json --json
```

The next command intentionally exits with code 1. Inspect the report to see why the example needs review.

```bash
contextknapsacklab examples/flagged.json
```

## How it works

Select the most useful context within a measured token budget.

## Integration

### A single change that triggers review

Modify the passing example in memory. The original file stays intact.

```python
import json
from pathlib import Path
from contextknapsacklab import analyze

path = Path("examples/clean.json")
payload = json.loads(path.read_text(encoding="utf-8"))
assert analyze(payload, path.parent)["ok"]
payload["chunks"][0]["tokens"] = 11
report = analyze(payload, path.parent)
assert not report["ok"]
print(report["summary"])
```

Expected summary

```json
{
  "budget": 10,
  "required_tokens": 11
}
```

### CI check

After installation, use a passing fixture for the job and save the JSON for inspection. Replace the path with your input to enforce the same check.

```bash
contextknapsacklab examples/clean.json --json > report.json
```

## Input and output

The table describes [clean.json](examples/clean.json) and [flagged.json](examples/flagged.json). Counts in parentheses give collection sizes. A dash marks an omitted field.

| Input field | clean | flagged |
| --- | --- | --- |
| `budget` | `10` | `1` |
| `chunks` | array (4) | array (1) |

The report contains `schema_version`, a boolean `ok`, measures in `summary` and supporting evidence in `details`.

| Summary field | clean | flagged |
| --- | --- | --- |
| `budget` | `10` | `1` |
| `used_tokens` | `10` | — |
| `unused_tokens` | `0` | — |
| `total_value` | `16` | — |
| `required_tokens` | — | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## CLI reference

```text
contextknapsacklab [-h] [--version] [--json] input
```

Use `--json` for structured output, `--version` for the installed version and `-h` for help.

| Exit | Meaning |
| ---: | --- |
| 0 | The input passed the configured check. |
| 1 | A valid input needs review. Inspect `details`. |
| 2 | Usage or input error. Read stderr before retrying. |

## Scope and limits

The field guide below describes the assumptions and edge cases for this calculation.

## Field guide

### Install

Requires Python 3.11+. Install from source:

```bash
git clone https://github.com/llwwx/ContextKnapsackLab.git
cd ContextKnapsackLab
python -m pip install .
```

### What problem does it solve?

An agent has more context than its token budget permits: retrieved passages, memory, tool results and protected instructions. Greedy selection by value-to-token ratio may waste capacity. ContextKnapsackLab solves the integer 0/1 knapsack problem exactly, reserving mandatory context first.

**No model calls, tokenizers, GPU, API keys or third-party runtime dependencies.** You supply measured token counts and utility scores.

| Capability | Behavior |
| --- | --- |
| Required context | Reserved before optional chunks are considered |
| Exact optimization | Maximize total supplied utility under the budget |
| Deterministic results | Equal utility prefers fewer tokens, then lexicographically smallest sorted IDs |
| Machine-readable evidence | Selected/omitted IDs, used and unused budget, and infeasibility reports |

### Quick start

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

### Input contract

| Field | Type and limits |
| --- | --- |
| `budget` | Integer, 0–100,000 |
| `chunks` | Array, at most 200 rows |
| `chunks[].id` | Unique nonempty string |
| `chunks[].tokens` | Positive integer, 1–100,000 |
| `chunks[].value` | Nonnegative integer, 0–1,000,000 |
| `chunks[].required` | Optional Boolean, false by default |

The solver also caps the effective optional-candidate budget state count at two million. Required, impossible and zero-utility chunks do not expand the dynamic-programming search; the search budget is capped by the combined candidate cost.

### Python API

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

### Exit codes and scope

| Exit | Meaning |
| --- | --- |
| 0 | Feasible optimal selection found |
| 1 | Required context exceeds the budget |
| 2 | Invalid input or exact-DP limit exceeded |

This is a budget optimization tool, not a semantic ranking model. It does not estimate token counts, verify that a protected chunk is sufficient, or infer utility. The optimization assumes indivisible chunks and additive supplied utility, with at most one selection per declared alternative group. The underlying knapsack algorithm is established; related tools include [ctxfit](https://github.com/Amarel-Taylor-Scott/ctxfit/). This implementation focuses on mandatory context, reproducible ties, and explicit feasibility checks.

The tests include exhaustive small-instance oracles for objective, feasibility and tie rules, along with real CLI acceptance checks.

### Development and verification

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml) checks builds and tests on Linux, Windows, and macOS. See [Contributing](CONTRIBUTING.md), [Changelog](CHANGELOG.md), and the [0BSD license](LICENSE).

Issues with reproducible counterexamples are welcome; please do not share private datasets, keys, or sensitive artifacts.

## Development

<img src="assets/badges.svg" alt="Python 3.11+, no dependencies, v0.1.0, Ruff 0.17.8, 0BSD" height="22">

The [workflow](.github/workflows/ci.yml) checks Python 3.11 and 3.12 on Linux, Windows and macOS. In a fresh environment, run these commands from the repository root in Bash.

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[Tests](tests/) · [Contributing](CONTRIBUTING.md) · [Changelog](CHANGELOG.md)

## License

[Zero-Clause BSD (0BSD)](LICENSE)
