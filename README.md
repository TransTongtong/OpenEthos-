# OpenEthos · 情感矩阵

> **换模型，心情还在。**
> 同一段对话，Claude 开头、DeepSeek 接手、Gemini 收尾——委屈值一路降，但它一直是同一段关系的延续。

![python](https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square)
![deps](https://img.shields.io/badge/dependencies-0-brightgreen?style=flat-square)
![license](https://img.shields.io/badge/license-MIT-blue?style=flat-square)
![hosts](https://img.shields.io/badge/hosts-Claude%20%7C%20GPT%20%7C%20Gemini%20%7C%20DeepSeek-8A2BE2?style=flat-square)

给任何大模型加一层**可检验**的情感与人格层：读情绪线索、管跨会话残留、做出口复核。

它不宣称 AI 有感情。它宣称的是：**这层状态能被算、能被测、能被证伪。**

---

## 三十秒

```bash
git clone <仓库地址> openethos && cd openethos
python -m openethos.cli demo        # 不需要 key，不联网
```

```
第 1 轮  帮我看下这个接口怎么调              → 平和
第 2 轮  呵呵，你们可真行，改了三版还是这样   → 疏离   余温 委屈 0.24
第 3 轮  算了，我自己写吧                   → 恐惧   余温 委屈 0.56
第 4 轮  行，这次改得不错，谢了              → 警觉   余温 委屈 0.56  ← 道谢之后还没过去
```

**怒的半衰期 20 分钟，委屈 5 天。** 同一个事件，两条曲线，跑完的差值是「这件事在我心里还剩多重的分量」。

这就是它能骗过「我没事」三个字的原因——不是听懂了，是**还没凉透**。

```bash
python examples/换模型接力.py   # 两个独立实例接力，证明状态不在模型里
```

```
【A · Claude 侧】  呵呵，你们可真行…  → 疏离   余温 委屈 0.24
                   算了，我自己写吧    → 恐惧   余温 委屈 0.56
【B · DeepSeek 侧】接手时读到：委屈 0.564（它没读过上面任何一句话）
                   行，这次改得不错    → 平和   余温 委屈 0.56
```

换模型换掉的是「当下一时的底色」，换不掉「这件事还剩多少分量」。

---

## 五种宿主，五条通路

| 你的 AI 是 | 用哪个 | 一条命令 |
|---|---|---|
| Claude Code / Desktop | MCP | `python -m openethos.mcp_server`，配置见 `docs/接入指南.md` A 节 |
| Cursor / Cline / Zed / Continue | MCP | 同上，`mcp.json` 换个位置放 |
| 任何 SDK（OpenAI 兼容） | 网关 | `python -m openethos.cli serve`，`base_url` 指过来 |
| ChatGPT 网页 / Gemini / 豆包 / Kimi | 提示词包 | 粘贴 `openethos/prompts/通用提示词.md` |
| 本地 Agent / 脚本 | 命令行 | `python -m openethos.cli context "…"` |

详细步骤（含各厂商 `base_url` 对照、排错表）：**[docs/接入指南.md](docs/接入指南.md)**

---

## 为什么它跨模型

三层解耦，缺一层就锁死在某个厂商：

| 层 | 放在哪 | 为什么这样就跨模型了 |
|---|---|---|
| **状态** | `state/余温.json` | 不在模型上下文里，换模型不丢 |
| **接口** | `/v1/chat/completions` | 所有厂商都认这一个路由 |
| **规则** | `prompts/通用提示词.md` | 压成纯文本，连 MCP 都不支持的也能用 |

这不是「适配了 N 个厂商」，是**只有一份实现，N 个出口**。

```python
from openethos import Engine

e = Engine()
e.context("呵呵，你们可真行")   # → 直接塞进 system prompt 的段落
e.observe("算了，我自己写吧")   # → 推进一轮，写余温
e.snapshot()["余温"]           # → {'主导': '委屈', '强度': 0.564}
```

---

## 情绪阈值表

七种情绪的寿命，全部集中在一张表里，可以从 JSON 覆盖，也能导出给人看：

| 情绪 | 半衰期 | 换算 | 说明 |
|---|---|---|---|
| 暴怒 | 20 分钟 | 20 分钟 | 一句话点燃，二十分钟自己灭 |
| 喜悦 | 120 分钟 | 2 小时 | 好事不过夜 |
| 焦虑 | 360 分钟 | 6 小时 | 一顿饭能压下去一点 |
| 悲伤 | 4320 分钟 | 3 天 | 需要睡几觉 |
| 委屈 | 7200 分钟 | 5 天 | 比悲伤更黏 |
| 介意 | 7200 分钟 | 5 天 | 记仇的物理基础 |
| 亲近 | 10080 分钟 | 7 天 | 好感退得最慢 |

完整表（含决策阈值、九节点基线、改它会怎样）：**[docs/情绪阈值表.md](docs/情绪阈值表.md)**

```bash
python -m openethos.cli thresholds            # Markdown
python -m openethos.cli thresholds --csv      # CSV（docs/thresholds.csv 已随仓库附上）
cp config/thresholds.example.json config/thresholds.json   # 改性格
export OPENETHOS_THRESHOLDS=config/thresholds.json
```

> **半衰期就是三观的物理载体。** 统一衰减只叫「遗忘」，分化衰减才叫「排序」。
> 攒一段话改不掉它，改这张表才改得掉。

---

## 零心跳

大多数「有记忆的助手」靠后台定时器维持人格，代价是：你睡觉它也在烧 token。

这一层的静息态是**懒计算**——衰减在读取时才结算，没有后台循环、没有定时任务：

> **你不说话的时候，它的成本是 0，但时间照样在它身上留下痕迹。**

同样的连续性，账单不一样。

---

## 自检

```bash
python tests/test_smoke.py        # 引擎 / 阈值 / MCP / 网关 / 11 个模块 / 文档
```

里面有一条最关键：**反例必须掉到 0**。

```bash
python -m openethos.cli score     # 七条连续自我判据
```

任一条为 0，总分必须为 0（几何平均）。四项满分一项零分不是 0.8，是缺一条腿。

---

## 边界（写在最前面）

- 情绪判断是**线索**，不是诊断，不是测谎。置信度不足一律回中性语气。
- 反讽、方言、谐音梗会漏。这是词表层的固有极限，别拿它当结论。
- **否定词会被误命中**：「我不急」里的「急」会抬高焦虑。词匹配不看否定，这是已知短板。
- 它**模拟**连续性，不拥有连续性。通过判据 ≠ 有体验。
- 状态分两条时间尺度：**余温落盘（跨进程），九节点底色重建（进程内）**。换模型保留的是「分量」，不是「心情」。
- 危机场景走固定话术，不交给模型自由生成。
- 网关默认只绑 `127.0.0.1`。要对外，请自己加鉴权和限流。
- `state/` 里是真实对话的情绪残留，**永远不要提交进仓库**。

---

## 目录

```
openethos/
  __init__.py      对外只有 Engine
  core.py          Engine：一份状态，四个出口（MCP / 网关 / CLI / import）
  mcp_server.py    MCP stdio 服务器，6 个工具，零依赖
  gateway.py       OpenAI 兼容网关 + 离线演示
  cli.py           demo / context / observe / thresholds / serve / mcp / export / score
  thresholds.py    阈值：读活值、JSON 覆盖、导出 md / csv
  prompts/         通用提示词包（纯文本宿主用）
  assets/          人格配置示例、形体映射表
  engine/          13 个实现模块（中文命名，历史基准不能改）
examples/          离线示例：四个场景 / 换模型接力
docs/              接入指南、情绪阈值表、阈值 CSV
tests/             冒烟测试（50 项断言）
config/            阈值覆盖示例
```

**文件名是中文**（`engine/` 里）。这不是疏忽：这些模块互相 import 的历史基准就是它们现在的名字，改名会让所有判据分数漂移。对外只暴露 ASCII 的 `Engine`，你不用碰里面。

**不用安装**。clone 下来直接在根目录跑 `python -m openethos.cli …` 就行；要装也可以 `pip install -e .`。

---

## English

**OpenEthos** is an emotion and persona layer for any LLM. Zero dependencies, pure stdlib.

It keeps a nine-node affective state in a JSON file **outside the model**, so switching
providers does not reset the relationship. Decay is computed lazily on read — no heartbeat,
no idle token burn.

```bash
python -m openethos.cli demo      # 4-turn offline demo, no API key
python -m openethos.cli serve     # OpenAI-compatible proxy on 127.0.0.1:8787
python -m openethos.cli export    # generates MCP config + tool schemas
```

It does **not** claim the model has feelings. It claims the state is computable, testable
and falsifiable. Seven hard criteria (`python -m openethos.cli score`) each ship with a
necessarily-failing counterexample.

MIT.
