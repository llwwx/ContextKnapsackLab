# ContextKnapsackLab

[![CI](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml)

**Select the most useful context within a measured token budget.**

![Actual fixture results](assets/demo.svg)

[中文说明](README.zh-CN.md) · [Input examples](examples/) · [Tests](tests/) · [License](LICENSE)

## Why

Greedy value-per-token ranking can miss the best feasible pack. Integer 0/1 knapsack maximizes declared utility while retaining required chunks.

## Quick start

Python 3.11+, no runtime dependencies, GPU, API keys, or network calls.

```bash
python -m pip install .
contextknapsacklab examples/clean.json
contextknapsacklab examples/flagged.json --json
```

Or run without installing: `python contextknapsacklab.py examples/clean.json`.

## Input contract

budget: integer up to 100000; chunks: unique id, positive integer tokens, nonnegative integer value, optional required boolean. Maximum 200 chunks and 2 million effective candidate-budget states, calculated after required tokens and infeasible/zero-utility chunks are removed and capped by the total candidate cost. Ties prefer fewer used tokens, then lexicographically smallest sorted selected IDs. See [clean](examples/clean.json) and [flagged](examples/flagged.json).
The analysis API returns a JSON-serializable report with `schema_version`, `ok`, `summary`, and `details`.

```python
import json
from pathlib import Path
from contextknapsacklab import analyze

path = Path("examples/clean.json")
result = analyze(json.loads(path.read_text(encoding="utf-8")), path.parent)
print(result["summary"])
```

## Real outputs (synthetic inputs)

### Clean fixture

```text
budget: 10
used_tokens: 10
unused_tokens: 0
total_value: 16
exit: 0
```
### Flagged fixture

```text
budget: 1
required_tokens: 2
exit: 1
```


Exit codes: **0** means policy passed, **1** means valid input flagged a policy failure, **2** means invalid input.
Use `--json` for automation; reports are also committed in `examples/`.

## Related projects

[ctxfit](https://github.com/Amarel-Taylor-Scott/ctxfit/) also offers knapsack selection. This implementation emphasizes mandatory context, feasibility failures and deterministic tie rules. The optimization method itself is established.

## Limits

Values and token counts are supplied by the caller. No language-model judgement or token counting is performed.

## Development

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

The workflow tests Linux, Windows, and macOS after installing a built wheel. See [CONTRIBUTING](CONTRIBUTING.md).
No remote services or physical devices are required. Licensed 0BSD.
