<div align="center">

<img src="assets/banner.zh-CN.svg" alt="ContextKnapsackLab · 同一文献只能选择一个版本，再搭配独立证据" width="100%">

**在词元预算内选出总价值最高的上下文组合，避免重复选入同一来源的多个版本。**

[English](README.md) · **简体中文** · [持续集成](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml)

[快速开始](#快速开始) · [集成示例](#集成示例) · [输入与输出](#输入与输出) · [命令行参考](#命令行参考) · [开发验证](#开发验证)

</div>

七个词元的全文放不下另一条六词元证据。改选三个词元的摘要，便能**同时保留两个来源**。

## 一分钟上手 · 原文和摘要只选一份

原文占 7 个 token，摘要占 3 个。为二者填写 `"alternative_group":"paper"`，避免重复选择同一证据。预算为 10 时，选择摘要和另一条独立证据可获得 17 分效用。

在仓库根目录使用 Python 3.11+，无需安装。

```bash
python contextknapsacklab.py examples/exclusive_variants.json --json
```

[完整输入](examples/exclusive_variants.json) · [完整报告](examples/exclusive_variants.report.json) · 退出码 `0` · `details.selected`

```json
["abstract", "evidence"]
```

每个互斥组可以不选，最多选一项。若组内有必选项，排除同组其他候选。组内有多个必选项时返回复核并列出冲突 ID。精确动态规划优先考虑总效用，其次是较少的 token，最后按排序后的 ID 决胜。组名由调用者提供，工具不估算语义重叠。

<img src="assets/demo.zh-CN.svg" alt="exclusive_variants.json 的终端结果及退出码 0" width="100%">

## 为什么用 ContextKnapsackLab

- 必选内容已超预算。
- 一个大块挤掉更有价值的组合。
- 贪心选择浪费剩余配额。

<img src="assets/concept.zh-CN.svg" alt="同一文献只能选择一个版本，再搭配独立证据" width="100%">

`abstract` 贡献 8 分，`evidence` 增加 9 分。最优组合使用 **10 个词元中的 9 个**，余下的一个词元不足以再加入其他项目。

## 快速开始

在仓库根目录使用 **Python 3.11 或更高版本** 即可运行，只需标准库。

```bash
python contextknapsacklab.py examples/clean.json
python -m pip install .
contextknapsacklab examples/clean.json --json
```

下一条命令预期返回退出码 1。查看报告即可定位触发复核的原因。

```bash
contextknapsacklab examples/flagged.json
```

## 工作原理

先预留必选项，再用动态规划选择可行组合。

## 集成示例

### 只改一处，验证判定边界

在内存中修改通过检查的样例，观察判定如何改变。原文件保持不变。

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

预期摘要

```json
{
  "budget": 10,
  "required_tokens": 11
}
```

### 持续集成检查

安装后可在流水线中运行通过样例并保存 JSON 报告。将输入路径换成自己的文件即可执行相同检查。

```bash
contextknapsacklab examples/clean.json --json > report.json
```

## 输入与输出

下表列出 [clean.json](examples/clean.json) 和 [flagged.json](examples/flagged.json) 的字段。括号内为集合大小，横线表示该样例未提供此字段。

| 输入字段 | clean | flagged |
| --- | --- | --- |
| `budget` | `10` | `1` |
| `chunks` | 数组 (4) | 数组 (1) |

报告包含版本 `schema_version`、布尔判定 `ok`、摘要 `summary` 和明细 `details`。以下为两份样例的实测摘要。

| 摘要字段 | clean | flagged |
| --- | --- | --- |
| `budget` | `10` | `1` |
| `used_tokens` | `10` | — |
| `unused_tokens` | `0` | — |
| `total_value` | `16` | — |
| `required_tokens` | — | `2` |

[clean.report.json](examples/clean.report.json) · [flagged.report.json](examples/flagged.report.json)

## 命令行参考

```text
contextknapsacklab [-h] [--version] [--json] input
```

使用 `--json` 输出结构化报告，`--version` 查看版本，`-h` 显示帮助。

| 退出码 | 含义 |
| ---: | --- |
| 0 | 输入通过了所配置的检查。 |
| 1 | 输入有效，检查结果需要复核。请查看 `details`。 |
| 2 | 命令或输入有误。请查看标准错误流后再试。 |

## 适用范围与限制

具体假设和边界条件见下方使用详解。

## 使用详解

### 安装

需要 Python 3.11+；从源码安装：

```bash
git clone https://github.com/llwwx/ContextKnapsackLab.git
cd ContextKnapsackLab
python -m pip install .
```

### 解决什么问题？

智能体需要将检索片段、历史记忆、工具结果和受保护指令纳入有限的上下文预算。按单位 token 价值进行贪心选取可能出现容量浪费。ContextKnapsackLab 优先保留必选上下文，再精确求解整数 0/1 背包问题。

**无需模型调用、分词器、GPU、API 密钥或第三方运行库。** token 数与效用评分由调用方提供。

| 能力 | 行为 |
| --- | --- |
| 必选上下文 | 在可选片段之前预留预算 |
| 精确优化 | 在预算内最大化输入的总效用 |
| 确定性输出 | 效用相同时优先使用更少 token，再按排序后的 ID 字典序选取 |
| 可读诊断 | 返回保留/省略 ID、预算使用情况与不可行报告 |

### 快速开始

```bash
contextknapsacklab examples/clean.json --json
contextknapsacklab examples/flagged.json --json
```

也可直接运行源码：`python contextknapsacklab.py examples/clean.json --json`。

### 真实样例：贪心方法为什么可能失效？

[可行示例](examples/clean.json)的 token 总预算为 10，候选片段如下：

| 片段 ID | Token | 效用 | 是否必选 |
| --- | ---: | ---: | :---: |
| required | 1 | 0 | 是 |
| A | 5 | 9 | 否 |
| B | 4 | 7 | 否 |
| C | 3 | 6 | 否 |

按单位 token 效用排序的贪心方法先选 C 再选 A，效用为 15，还剩 1 token。精确求解器选择 A、B，总效用为 16，预算恰好用完。

实际输出：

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

当必选片段超过预算，[不可行示例](examples/flagged.json)返回 required_tokens=2、budget=1、`ok=false`，明确提示无法满足约束。两份完整报告均保存在[示例目录](examples/)中。

### 输入协议

| 字段 | 类型及限制 |
| --- | --- |
| `budget` | 整数，0–100,000 |
| `chunks` | 数组，最多 200 项 |
| `chunks[].id` | 唯一非空字符串 |
| `chunks[].tokens` | 正整数，1–100,000 |
| `chunks[].value` | 非负整数，0–1,000,000 |
| `chunks[].required` | 可选布尔值，默认 false |

动态规划的有效候选预算状态数最多为 200 万。必选、不可能选入与零效用片段不增加动态规划搜索空间；搜索预算还会受实际候选总成本限制。

### Python 接口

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

调用方可依据保留 ID，以实际应用需要的顺序重建上下文。工具按 ID 排序仅用于保证结果确定性，不替代提示词内部顺序。

### 退出码与适用边界

| 退出码 | 含义 |
| --- | --- |
| 0 | 得到可行的最优选取方案 |
| 1 | 必选上下文超出预算 |
| 2 | 输入无效或超过精确动态规划上限 |

这是预算优化工具，不是语义排序模型。它不计算 token、不判断受保护片段是否足够，也不预测效用。片段不可拆分，效用可加，每个已声明的互斥组至多选择一个片段。背包算法本身为已有成熟方法；相关开源工具包括 [ctxfit](https://github.com/Amarel-Taylor-Scott/ctxfit/)。本项目聚焦必选约束、确定性平局规则和明确的不可行诊断。

测试包含小规模穷举 oracle（最优值、可行性、平局规则）及实际 CLI 检查。

### 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml) 验证 Linux、Windows、macOS 上的构建与测试。查看[贡献指南](CONTRIBUTING.md)、[更新记录](CHANGELOG.md)及[开源许可证](LICENSE)。

欢迎提交可独立复现的缺陷与最小测试样例；请勿附带私有数据、密钥或敏感工件。

## 开发验证

<img src="assets/badges.zh-CN.svg" alt="Python 3.11+，零运行依赖，版本 0.1.0，Ruff 0.17.8，0BSD" height="22">

仓库的[工作流](.github/workflows/ci.yml)覆盖 Linux、Windows、macOS 和 Python 3.11、3.12。可在干净的环境中从仓库根目录用 Bash 复核。

```bash
python -m pip install build "ruff==0.17.8"
ruff check .
ruff format --check .
python -m build
python -m pip install dist/*.whl
python -m unittest discover -s tests -v
python tools/check_release.py
```

[测试](tests/) · [贡献指南](CONTRIBUTING.md) · [更新记录](CHANGELOG.md)

## 许可证

[Zero-Clause BSD (0BSD)](LICENSE)
