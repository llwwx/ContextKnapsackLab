<h1 align="center">ContextKnapsackLab</h1>

<p align="center"><strong>在 token 预算内精确选取效用最高的上下文。</strong></p>

<p align="center">
  <a href="https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml/badge.svg?branch=main"></a>
  <img alt="Python 3.11+" src="https://img.shields.io/badge/Python-3.11%2B-3776AB">
  <a href="LICENSE"><img alt="License: 0BSD" src="https://img.shields.io/badge/License-0BSD-27A07D"></a>
</p>

<p align="center"><a href="README.md">English</a> · <strong>简体中文</strong> · <a href="examples/">示例</a> · <a href="tests/">测试</a></p>

<p align="center"><img src="assets/demo.svg" alt="真实本地验证结果" width="850"></p>

## 安装

需要 Python 3.11+；从源码安装：

```bash
git clone https://github.com/llwwx/ContextKnapsackLab.git
cd ContextKnapsackLab
python -m pip install .
```

## 解决什么问题？

智能体需要将检索片段、历史记忆、工具结果和受保护指令纳入有限的上下文预算。按单位 token 价值进行贪心选取可能出现容量浪费。ContextKnapsackLab 优先保留必选上下文，再精确求解整数 0/1 背包问题。

**无需模型调用、分词器、GPU、API 密钥或第三方运行库。** token 数与效用评分由调用方提供。

| 能力 | 行为 |
| --- | --- |
| 必选上下文 | 在可选片段之前预留预算 |
| 精确优化 | 在预算内最大化输入的总效用 |
| 确定性输出 | 效用相同时优先使用更少 token，再按排序后的 ID 字典序选取 |
| 可读诊断 | 返回保留/省略 ID、预算使用情况与不可行报告 |

## 快速开始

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

## 输入协议

| 字段 | 类型及限制 |
| --- | --- |
| `budget` | 整数，0–100,000 |
| `chunks` | 数组，最多 200 项 |
| `chunks[].id` | 唯一非空字符串 |
| `chunks[].tokens` | 正整数，1–100,000 |
| `chunks[].value` | 非负整数，0–1,000,000 |
| `chunks[].required` | 可选布尔值，默认 false |

动态规划的有效候选预算状态数最多为 200 万。必选、不可能选入与零效用片段不增加动态规划搜索空间；搜索预算还会受实际候选总成本限制。

## Python 接口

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

## 退出码与适用边界

| 退出码 | 含义 |
| --- | --- |
| 0 | 得到可行的最优选取方案 |
| 1 | 必选上下文超出预算 |
| 2 | 输入无效或超过精确动态规划上限 |

这是预算优化工具，不是语义排序模型。它不计算 token、不判断受保护片段是否足够，也不预测效用。问题假设各片段独立、不可拆分，效用可加。背包算法本身为已有成熟方法；相关开源工具包括 [ctxfit](https://github.com/Amarel-Taylor-Scott/ctxfit/)。本项目聚焦必选约束、确定性平局规则和明确的不可行诊断。

测试包含小规模穷举 oracle（最优值、可行性、平局规则）及实际 CLI 检查。

## 开发与验证

```bash
python -m unittest discover -s tests -v
python -m pip install build
python -m build
```

[GitHub Actions](https://github.com/llwwx/ContextKnapsackLab/actions/workflows/ci.yml) 验证 Linux、Windows、macOS 上的构建与测试。查看[贡献指南](CONTRIBUTING.md)、[更新记录](CHANGELOG.md)及[开源许可证](LICENSE)。

欢迎提交可独立复现的缺陷与最小测试样例；请勿附带私有数据、密钥或敏感工件。
