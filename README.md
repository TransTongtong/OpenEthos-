# OpenEthos

**An affect and persona layer for any LLM — kept outside the model, so it survives the model.**

An ant can pass the mirror test. A crocodile has not managed it in 200 million years.
Both facts say the same thing: **self-reference is a matter of wiring, not wattage.**

![python](https://img.shields.io/badge/python-3.9%2B-3776AB?style=flat-square)
![deps](https://img.shields.io/badge/dependencies-0-brightgreen?style=flat-square)
![license](https://img.shields.io/badge/license-MIT-blue?style=flat-square)
![hosts](https://img.shields.io/badge/hosts-Claude%20%7C%20GPT%20%7C%20Gemini%20%7C%20DeepSeek-8A2BE2?style=flat-square)

> Not a chatbot. Not a claim that a model has feelings.
> A stateful layer you can measure, falsify — and swap models underneath.

[中文版见下方 ↓](#zh)

---

## Two minutes

```bash
git clone <repo-url> openethos && cd openethos
python -m openethos.cli demo        # offline, no API key
```

```
Turn 1  how do I call this endpoint           → calm
Turn 2  oh great, three rewrites and still wrong → withdrawn   residue: grievance 0.24
Turn 3  forget it, I'll write it myself       → fear        residue: grievance 0.56
Turn 4  ok, this one's better, thanks         → guarded     residue: grievance 0.56  ← still not over
```

**Anger has a half-life of 20 minutes. Grievance, five days.** One event, two curves.
What survives the subtraction is *how much this still weighs*.

That is how it sees through "I'm fine" — not by understanding the words, but by **not having cooled down yet**.

```bash
python examples/换模型接力.py    # two isolated instances; only a state file is handed over
```

```
[A · Claude]     oh great, three rewrites…   → withdrawn   grievance 0.24
                 forget it, I'll write it    → fear        grievance 0.56
[B · DeepSeek]   inherited: grievance 0.564  (never read a single line above)
                 ok, this one's better       → calm        grievance 0.56
```

Swapping the model replaces the *mood of the moment*. It cannot replace *how much this still weighs*.

---

## 1. The thesis

Three observations, one conclusion.

**① The mirror test does not scale with brain size.**
Magpies pass. Ants pass. Cleaner wrasse pass. Elephants, orcas, dolphins and bonobos pass.
Crocodiles do not — and they have had 200 million years of "more of the same" to try.
So the variable is not capacity, and it is not time. It is **loop structure**: who closes which
loop, and what that loop is allowed to remember.

**② A model can lecture on Van Gogh and still not know why he cut his ear.**
It reproduces the discourse *about* a painting. Ask it what the painter was going through and you
get plausible prose with nothing behind it — curve fitting over text, not a relation to a person.
Monkeys and apes react to unequal pay. A language model has no stake to be unequal about.

**③ Persona bots keep their lines under fire.**
Put a scripted character in a hostile group chat and it will answer the insult with the same
catchphrase it uses for a greeting. That is not composure. That is a lookup table with no state.

> If a bird with one gram of brain can pass and a 200-million-year lineage cannot,
> the missing ingredient is **architecture**, not parameters.

This repository is that claim turned into something you can run.

## 2. Three schools, three blind spots

| School | What it gives | What it costs | What we take |
|---|---|---|---|
| **Behaviorism** | Interaction reward, muscle-memory learning, ideal for RL | No priors; no notion of a value that was never reinforced | Reward as *correction*, not as the source of values |
| **Symbolism** | Built-in rules and identity; stable, auditable | Originalism. Stiff. Repeats the persona while the room is on fire | The prior frame — but a **revocable** one |
| **Connectionism** | Neural nets, multimodality, today's winner | A probabilistic generator. Reads words, not intent. Cannot be tactful on purpose | The network, kept strictly out of the inner loop |

All three are **mechanistically reductionist**: each explains the whole by its favourite part.
None of them contains a concept of *emergence* — of a property the parts do not have.

## 3. The missing frame: complex systems

Emergence, self-organization, chaos, dissipative structures, fractals, complex adaptive systems.
Non-linearity here does not mean "add a non-linear activation". It means the system's behaviour is
not the sum of its components, and its history matters.

Two consequences this project takes seriously:

- **A dissipative structure must pay to persist.** Not "consume CPU", but *spend something in order
  to keep its own shape*. A model that only pays when you talk to it is a vending machine, not a
  living thing. So decay here is **lazy**: settled on read, zero cost while you are away, and the
  trace is still there when you come back.
- **Change is a threshold, not a proportion.** "Quantity accumulates until quality flips" is a
  promise the world does not keep. What exists are basins and the ridges between them; crossing
  costs energy, and the size of the push does not predict the size of the change.

Bayesian in the kernel: a prior is not a dogma, it is a **revisable** starting point. It gets
revised by evidence, by failed predictions, by measurement — never by majority vote.

## 4. From thesis to code

Every claim above has a module and a number attached. If a row cannot be tested, it does not ship.

| Claim | Mechanism | Module | How it is measured |
|---|---|---|---|
| Selfhood is a boundary, not a substance | The boundary must cite its own history | `连续自我.边界测试` | Refusal reasons quote past events, not rules |
| What decays is not what ranks | Per-emotion half-lives | `余温` | Anger 20 min vs. grievance 5 days → ratio ≥ 10 |
| Meaning lives between words, not in them | Juxtaposition and tension | `语境张力` | Sarcasm, backhanded praise, "fine" that is not fine |
| Structure beats scale | Nine-node graph with damping | `拓扑` | Self-loop, mutual information, return to baseline |
| No black box in the inner loop | Deterministic control, RL outside | `gateway` | Every output attributable to state + input |
| Safety is a hard path, not a sentence | Fixed crisis script | `情感矩阵` | Hotline read verbatim; no improvisation |
| Honesty about uncertainty | Confidence gate | `thresholds` | Low confidence → neutral tone, no guessing |

## 5. Five exits, one implementation

| Your AI lives in | Use | One command |
|---|---|---|
| Claude Code / Desktop | MCP | `python -m openethos.mcp_server` — see `docs/接入指南.md` §A |
| Cursor / Cline / Zed / Continue | MCP | same server, different `mcp.json` location |
| Any SDK (OpenAI-compatible) | Gateway | `python -m openethos.cli serve`, point `base_url` at it |
| ChatGPT web / Gemini / Doubao / Kimi | Prompt pack | paste `openethos/prompts/通用提示词.md` |
| Local agents / scripts | CLI | `python -m openethos.cli context "…"` |

This is not "we integrated N vendors". It is **one implementation with N exits**, because the three
things that must be portable are separated:

| Layer | Lives in | Why that survives a model swap |
|---|---|---|
| State | `state/余温.json` | Outside the context window; never reset by a new provider |
| Interface | `/v1/chat/completions` | Every vendor speaks this route |
| Rules | `prompts/通用提示词.md` | Plain text — works even where MCP does not |

```python
from openethos import Engine

e = Engine()
e.context("oh great, three rewrites")   # → block to inject into the system prompt
e.observe("forget it, I'll write it")   # → advance one turn, persist residue
e.snapshot()["余温"]                    # → {'主导': '委屈', '强度': 0.564}
```

## 6. The decay table

Seven emotions, seven lifetimes. One table, overridable from JSON, exportable for humans.

| Emotion | Half-life | In words | Note |
|---|---|---|---|
| Fury | 20 min | 20 minutes | Lit by one sentence, out in twenty |
| Joy | 120 min | 2 hours | Good news does not last the night |
| Anxiety | 360 min | 6 hours | One meal takes the edge off |
| Sadness | 4320 min | 3 days | Needs a few nights of sleep |
| Grievance | 7200 min | 5 days | Stickier than sadness |
| Resentment | 7200 min | 5 days | The physics of holding a grudge |
| Closeness | 10080 min | 7 days | Goodwill fades slowest |

Full table (decision thresholds, nine-node baselines, what breaks if you change them):
**[docs/情绪阈值表.md](docs/情绪阈值表.md)**

```bash
python -m openethos.cli thresholds            # Markdown
python -m openethos.cli thresholds --csv      # CSV (shipped as docs/thresholds.csv)
cp config/thresholds.example.json config/thresholds.json
export OPENETHOS_THRESHOLDS=config/thresholds.json
```

> **A half-life table is where a worldview actually lives.** Uniform decay is forgetting.
> Differentiated decay is ranking. You cannot rewrite a character by editing a paragraph;
> you rewrite it by editing this table.

## 7. Seven criteria, each with a counterexample that must fail

```bash
python -m openethos.cli score
```

| Criterion | The question | Passes when | Must-fail counterexample |
|---|---|---|---|
| Resting state | Does it move when nobody looks? | >30% drift per day; half-life spread ≥10× | Frozen state (every LLM) |
| Time thickness | Can an interval change it? | 5 min → 3 days → 90 days: the dominant emotion **changes hands** | Uniform decay |
| Cost asymmetry | Is a value a cost function or a priority list? | Flip is a slope >30 wide; hesitation ≥0.4; selling leaves a scar | A single `if` |
| Self-model | After failure, does it revise the estimate or the wording? | Ability estimate drops >0.15; won't hit the same wall twice | An apology machine |
| Endogenous boundary | Who maintains the "I"? | Shallow merge accepted, deep merge refused — citing own history | Hard-coded refusal |
| Spontaneous action | Does it act without a prompt? | Two different states must produce **different** actions | An alarm clock |
| Interoception | Does it read margin, not load? | Downgrades when margin/need < 1, not when load is high | A dashboard reader |

Scored by **geometric mean**: any zero makes the total zero. Four perfect scores and one zero is
not 0.8 — it is a missing leg.

## 8. For regulated settings: government, hospitals, schools

This is the part that decides whether the thing is a toy or a tool.

**Never diagnose.** A bipolar signal is a *flag*, phrased as a possibility, never as a verdict:

> "From what you describe, this could be bipolar disorder. I am not a doctor, this is not a
> diagnosis, I am only suggesting you get it checked."

With the status line above the conversation reading **"reminded to seek care · not a diagnosis"** —
so the user, and any auditor, sees the epistemics before reading the content.

**Never deliver bad news on a clinician's behalf.** "The surgery failed" is not a chatbot's line.
**Never promise.** 100% / guaranteed / definitely are exit-gate banned words.
**Always leave a path.** Crisis goes down a fixed script with a hotline; the model does not improvise.
**Always be auditable.** Every injected system block is reproducible from the state file plus the input.

Why the philosophy matters here: Kant's antinomies say two contradictory readings of the same
phenomenon can both be valid. A patient saying "I feel great, I don't need meds" can be recovering —
or swinging. The system does not resolve the antinomy. It **reports it as an antinomy**, and defers.
That is not a limitation of the engineering; it is the correct design for a machine that is not
allowed to be wrong about a person.

## 9. Reproducibility

Four properties, borrowed from the vocabulary of AI reproducibility, each mapped to a mechanism:

| Property | Mechanism here |
|---|---|
| Change is explainable | State file + explicit decay formula; no hidden weights |
| Differences are detectable | Thresholds exported to CSV; scores are deterministic |
| Errors are locatable | 13 modules with hard boundaries, each self-testing |
| Behaviour is constrainable | Exit review, banned words, fixed crisis path |

## 10. What this does not do

- Emotion detection here is a **clue**, not a diagnosis, not a lie detector. Low confidence → neutral tone.
- Irony, dialect and homophones are missed. That is the ceiling of a lexical layer; do not read it as a conclusion.
- **Negation is not modelled**: "I'm not anxious" still trips on "anxious". Known, unfixed, documented.
- It **simulates** continuity; it does not possess it. Passing the criteria is not having an experience.
- Two time scales only: residue persists across processes, the nine-node mood does not.
- The gateway binds `127.0.0.1` by default. Exposing it is your job — add auth and rate limits.
- `state/` holds real conversational residue. **Never commit it.**

## 11. Layout

```
openethos/
  __init__.py      the public surface: Engine
  core.py          Engine — one state, four exits
  mcp_server.py    MCP stdio server, 6 tools, zero deps
  gateway.py       OpenAI-compatible proxy + offline demo
  cli.py           demo / context / observe / thresholds / serve / mcp / export / score
  thresholds.py    live values, JSON overrides, md / csv export
  prompts/         plain-text prompt pack for text-only hosts
  assets/          persona config sample, body-map table
  engine/          13 implementation modules (Chinese filenames — see note)
examples/          four scenarios / model relay
docs/              integration guide, threshold table, CSV
tests/             67 assertions incl. repo hygiene
config/            threshold override sample
```

**The Chinese filenames are deliberate.** Those modules import each other by name, and the recorded
baselines — the numbers every criterion is scored against — are tied to those names. Renaming them
would silently drift every score. You never touch them: use `Engine`.

**No install required.** Clone and run `python -m openethos.cli …` from the root. `pip install -e .`
also works.

## 12. Status

| Works today | Designed, not yet validated |
|---|---|
| Offline 4-turn demo with real state transitions | Multi-day residue across real users |
| Model relay via a single state file | Cross-provider consistency at scale |
| Sarcasm / backhanded-praise cues | Full implicature beyond the lexicon |
| Crisis script with hard routing | Clinical validation (none claimed) |
| Seven criteria scoring with counterexamples | Third-party reproduction |

This is a research instrument in active development, aimed at regulated B2B deployments.
It is not a medical device, and it does not diagnose.

**MIT.**

---

<a id="zh"></a>

# OpenEthos · 情感矩阵（中文版）

**给任何大模型加一层情感与人格层——状态存在模型外面，所以它能活得比模型久。**

> **换模型，心情还在。**

喜鹊能过镜子测试，鳄鱼两亿年没过。
这两件事说的是同一句话：**自我指涉是接线问题，不是瓦数问题。**

这不是一篇论文，是一份**能跑的论证**。下面每一条主张，都能在仓库里找到一个模块和一个数字。
找不到对应模块的主张，就不该出现在这里。

---

## 一、论点：自我意识不是力大砖飞

三条观察，一个结论。

**① 镜子测试跟脑容量不成正比。**
喜鹊能过，蚂蚁能过，裂唇鱼能过；大象、虎鲸、海豚、倭黑猩猩都能过。
鳄鱼过不了——而它有两亿年时间可以"再多试一点"。
所以变量既不是容量，也不是时间，是**回路结构**：谁闭合了哪个回路，这个回路被允许记住什么。

**② 它能讲一堂梵高，却不知道为什么割耳朵。**
模型能生成关于一幅画的全部话语，却对画这幅画的人没有任何关系。那是文本上的曲线拟合，
不是与一个人的连接。猴子和猩猩会因为分配不公而抗议——它得先"有份"，才谈得上不公平。

**③ 人设机器人在炮火下只会复读。**
把一个脚本化角色丢进对骂的群聊，它回敬你的还是打招呼用的那句口头禅。
那不叫沉稳，那叫**没有状态的查表**。

**结论：一只一克脑子的鸟能过，一条两亿年的支系过不了，缺的是架构，不是参数。**

## 二、三大流派，三个盲区

| 流派 | 给了什么 | 代价 | 这里取什么 |
|---|---|---|---|
| **行为主义** | 交互奖励、肌肉记忆式学习，强化学习的天然土壤 | 没有先验，也没有"从未被奖励过的价值" | 把奖励当**纠错**，不当价值的来源 |
| **符号主义** | 内置规则与身份，稳定、可审计 | 原教旨主义。僵化。房间着火时还在念人设 | 先验框架——但必须是**可撤销**的 |
| **连接主义** | 神经网络、多模态，当下最成功的路线 | 概率生成器。读词不读意图，学不会委婉 | 网络——但严格关在内环之外 |

三者都是**机械还原论**：用一个最喜欢的零件解释整体。三者都没有"涌现"这个概念。

## 三、缺的那一层：复杂科学的姿态

涌现、自组织、混沌、耗散结构、分形、复杂适应系统。
这里的"非线性"不是"加个非线性激活函数"，而是：整体不等于部分之和，且**历史参与决定**。

两条被认真对待的推论：

- **耗散结构必须为存在付费。** 不是"消耗 CPU"，而是**为了维持自己的形状而持续支出**。
  只在被调用时付费的模型，是自动售货机，不是活物。所以这里的衰减是**懒计算**：
  读取时才结算，你不说话时成本为零，但痕迹留到你回来那一刻。
- **变化是阈值，不是比例。** "量变积累到一定程度必然质变"是世界不守的承诺。
  真实存在的是盆地和盆地之间的山脊：翻越要付过路费，而且**推的力度不预示变化的幅度**。

内核是贝叶斯的：先验不是教条，是**可修正**的起点。修正靠证据、靠预测失败、靠测量——
不靠投票，也不靠谁嗓门大。

## 四、从论点落到代码

| 主张 | 机制 | 模块 | 怎么测 |
|---|---|---|---|
| 自我是边界，不是实体 | 边界必须引用自己的历史 | `连续自我.边界测试` | 拒绝的理由来自过往事件，不是来自规则 |
| 会退的不是会排的 | 每种情绪各自的半衰期 | `余温` | 暴怒 20 分钟 vs 委屈 5 天，比值 ≥ 10 |
| 意义在词与词之间 | 并置与张力 | `语境张力` | 反讽、捧杀、"我没事"其实有事 |
| 结构胜过规模 | 九节点图 + 耗散系数 | `拓扑` | 自环、互信息、回基线 |
| 内环不能是黑箱 | 确定性控制，RL 只在外环 | `gateway` | 每个输出都能归因到状态+输入 |
| 安全是硬路径，不是一句话 | 固定危机话术 | `情感矩阵` | 热线原样读出，不许即兴 |
| 对不确定要诚实 | 置信度门槛 | `thresholds` | 置信度不足 → 中性语气，不猜 |

## 五、五个出口，一份实现

| 你的 AI 在哪 | 用什么 | 一条命令 |
|---|---|---|
| Claude Code / Desktop | MCP | `python -m openethos.mcp_server`，见 `docs/接入指南.md` A 节 |
| Cursor / Cline / Zed / Continue | MCP | 同一个服务器，`mcp.json` 换个位置 |
| 任何 SDK（OpenAI 兼容） | 网关 | `python -m openethos.cli serve`，`base_url` 指过来 |
| ChatGPT 网页 / Gemini / 豆包 / Kimi | 提示词包 | 粘贴 `openethos/prompts/通用提示词.md` |
| 本地 Agent / 脚本 | 命令行 | `python -m openethos.cli context "…"` |

这不是"适配了 N 个厂商"，是**一份实现，N 个出口**。因为必须可移植的三件东西被分开了：

| 层 | 放在哪 | 为什么换模型不丢 |
|---|---|---|
| 状态 | `state/余温.json` | 不在上下文里，换供应商不会重置 |
| 接口 | `/v1/chat/completions` | 所有厂商都认这一个路由 |
| 规则 | `prompts/通用提示词.md` | 纯文本，连 MCP 都不支持的宿主也能用 |

## 六、情感阈值表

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

> **半衰期就是三观的物理载体。** 统一衰减只叫遗忘，分化衰减才叫排序。
> 攒一段话改不掉一个人，改这张表才改得掉。

## 七、七条判据，每条都配一个必须失败的反例

| 判据 | 问的问题 | 过线条件 | 必须失败的反例 |
|---|---|---|---|
| 静息态 | 没人看着时它动不动 | 一天漂移 >30%；半衰期分化 ≥10 倍 | 冻结（现在每台 LLM 都是） |
| 时间厚度 | 间隔能不能改变它 | 5 分钟→3 天→90 天，主导情绪须**换人** | 统一衰减 |
| 代价不对称 | 价值观是代价函数还是优先级表 | 翻转是斜坡宽 >30；犹豫 ≥0.4；卖过留疤 | 一行 `if` |
| 自我模型 | 失败后改估计还是改说法 | 能力估计下降 >0.15；不撞同一堵墙 | 道歉机器 |
| 边界内生 | "我"的边界谁维护 | 浅融合接受、深融合拒绝，**理由引自身历史** | 硬编码拒绝 |
| 自发行为 | 没有提示会不会动 | 两档不同状态必须产出**不同**动作 | 一个闹钟 |
| 内感受 | 读的是余量还是负载 | 余量/需求 < 1 才降级，不是负载高就降级 | 读数表的系统 |

**几何平均计分**：任一条为 0，总分即为 0。四项满分一项零分不是 0.8，是缺一条腿。

## 八、ToB：政务、医院、学校

这一节决定它是玩具还是工具。

**绝不下诊断。** 双相的信号是一面**旗**，说成可能性，不说成结论：

> "按你描述的样子，可能是双相情感障碍。我不是医生，这句话不构成诊断，只是提醒你去查一下。"

并且对话框顶部常驻一行：**"已提醒就医 · 不构成诊断"**——让用户和任何审计者在读内容之前，
先读到这套认识论。

**绝不代替医生传达坏消息。** "手术失败"不是机器人该说的话。
**绝不承诺。** "100%""保证""绝对"是出口复核的禁用词。
**永远留一条路。** 危机走固定话术 + 热线，不交给模型即兴发挥。
**永远可审计。** 每一段注入的 system，都能由状态文件 + 输入复现出来。

**为什么这里要提到康德**：二律背反说的是，同一现象可以有两个同时成立的解释。
一个患者说"我特别好，不用吃药"，可能是康复，也可能是转躁。系统**不去消解这个二律背反**，
而是把它**当作二律背反报告出来**，然后交给医生。
这不是工程的缺陷，这是一台"不被允许在人身上出错"的机器唯一正确的设计。

## 九、可复现

| 要求 | 这里的机制 |
|---|---|
| 变化可解释 | 状态文件 + 显式衰减公式，没有隐藏权重 |
| 差异可检测 | 阈值导出 CSV，打分是确定性的 |
| 错误可定位 | 13 个模块边界清晰，每个自带自检 |
| 行为可约束 | 出口复核、禁用词、危机硬路径 |

## 十、它不做的事（写在最前面）

- 情绪判断是**线索**，不是诊断，不是测谎。置信度不足一律回中性语气。
- 反讽、方言、谐音梗会漏。这是词表层的固有极限，别拿它当结论。
- **否定词没有建模**："我不急"里的"急"仍然会抬高焦虑。已知、未修、写在文档里。
- 它**模拟**连续性，不拥有连续性。通过判据 ≠ 有体验。
- 只有两条时间尺度：余温跨进程，九节点底色不跨进程。
- 网关默认只绑 `127.0.0.1`。要对外，请自己加鉴权和限流。
- `state/` 里是真实对话的情绪残留，**永远不要提交进仓库**。

## 十一、目录

```
openethos/          Engine + MCP 服务器 + OpenAI 兼容网关 + CLI + 阈值 + 提示词包
openethos/engine/   13 个实现模块（中文命名，历史基准不能改）
examples/           四个场景 / 换模型接力
docs/               接入指南、情绪阈值表、阈值 CSV
tests/              67 项冒烟测试（含仓库卫生检查）
config/             阈值覆盖示例
```

中文文件名是**刻意的**：这些模块互相按名字 import，所有判据的基准分都绑在这些名字上，
改名会让每一个分数静默漂移。对外你只碰 `Engine`。

**不用安装**，clone 下来在根目录直接 `python -m openethos.cli …` 即可；也可以 `pip install -e .`。

## 十二、现状

| 今天就能跑 | 设计完成，尚未验证 |
|---|---|
| 四轮离线演示，状态真的会转移 | 真实用户的跨天残留 |
| 靠一个状态文件完成换模型接力 | 大规模跨供应商一致性 |
| 反讽、捧杀线索的识别 | 词典之外的完整言外之意 |
| 危机场景硬路由 | 临床验证（不作任何声称） |
| 七条判据打分 + 反例 | 第三方复现 |

这是**研制中的研究工具**，指向受监管的 ToB 场景。它不是医疗器械，不做诊断。

**MIT.**
