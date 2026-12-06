# 更新日志

## 2.0.1 — 2026-12-06

**主题：仓库卫生。** 没有功能改动，只是把不该发的东西拿出去，把该验证的东西锁进测试。

### 移除（不属于开源仓库）

- `docs/发布手册.md`：内部运营策略（渠道分工、指标口径、企业版收入设想），
  已移到仓库外的保留区。开源仓库里不发运营稿，读者会以为是产品说明。

### 调整

- `thresholds.csv` → `docs/thresholds.csv`，与阈值表放在一起
- `openethos/engine/示例.py` → `examples/demo_情感矩阵.py`，改包内导入与相对路径，
  engine 目录里不再混入「被 import 就会执行」的脚本
- `.gitignore` 去掉多余的 `!thresholds.csv` 反忽略（文件已不在根目录）
- `.gitattributes`：`text=auto eol=lf`，中文文件名在 `git status` 里的转义说明

### 新增

- `examples/换模型接力.py`：两个独立 `Engine` 实例接力，A 只交出一个状态文件，
  B 没读过任何一句话却读到委屈 0.564 —— 「换模型，心情还在」的可运行证据
- `tests/test_smoke.py` 第七节「仓库卫生」17 项断言：不该存在的文件、忽略规则、
  **无本地绝对路径残留**、两个示例必须真能跑通

### 修正

- `docs/接入指南.md` 里的本机示例路径统一为「/绝对/路径/openethos」占位写法
- `示例.py` 首行写着作者本机绝对路径（会泄露目录结构，别人粘了也跑不通）

测试：67 项断言全过（原 50 项 + 卫生 17 项）。

---

## 2.0.0 — 2026-12-06

**主题：从「一个技能」变成「一个任何模型都能插的层」。**

上一版（1.3.0）是一套判据和一个 Python 包，但它只能被会扫文件夹的宿主加载。
这一版解决的是分发本身：**同一份实现，五个出口。**

### 新增 · 接入层

- `openethos/core.py`：`Engine`，一份状态四个出口；带 `context / observe / review / gate / snapshot` 英文别名
- `openethos/mcp_server.py`：MCP stdio 服务器，6 个工具，零依赖
  （`emotion_context` / `emotion_observe` / `emotion_state` / `reply_review` / `safety_gate` / `self_score`）
- `openethos/gateway.py`：OpenAI 兼容网关，改 `base_url` 即接入；入口闸在转发前拦；流式逐字节透传
- `openethos/cli.py`：`demo / context / observe / thresholds / serve / mcp / export / score`
- `openethos/prompts/通用提示词.md`：给读不了文件夹、连不了 MCP 的纯文本宿主的无状态版

### 新增 · 阈值

- `openethos/thresholds.py`：从模块读活值、JSON 覆盖、导出 Markdown / CSV
- `docs/情绪阈值表.md`、`docs/thresholds.csv`：七种情绪的寿命 + 决策阈值 + 九节点基线
- `config/thresholds.example.json`：不改代码调性格

### 新增 · 判据

- 连续自我从五条扩到七条：**自发行为**（状态驱动 ≠ 时钟驱动）、**内感受**（读余量/需求，不读 CPU 占用）
- 代价不对称新增第 5 项「改人设位移」：真去改一次 system prompt，看底线动不动
- 静息态新增「重启保留」：外挂存内容不算连续，存状态才算

### 修复

- `余温.py` 四处 `t = t or time.time()` → `t is None`。`t=0` 是合法注入时刻，被 `or` 当假值吞掉，
  整条衰减曲线失真（实测 30 天仍有 0.522，修后按半衰期正确消退）
- `cli demo` 改为使用独立临时状态目录：否则接着上次的委屈往下演示，数字不可复现

### 已知边界

- 词表法对反讽、方言、谐音梗会漏，这是固有限制，不当结论用
- 它模拟连续性，不拥有连续性；通过判据 ≠ 有体验
- 网关默认只绑 `127.0.0.1`，对外需自加鉴权与限流

---

## 1.3.0 — 2026-11-11

- 涌现三条判据（拓扑自指 / 认知失调 / 群体重构），每条自带必然失败的反例
- 七宗罪驱力层：七条全表、三层闸、自毁条款
- 形体层：情绪 → 抽象动作 → 通道指令，换形态只换词典
- 语料掩码：八个身份维度的可填 / 禁填槽位
- 首次开源：`python/ethos` 十模块 + `js/` 两份 + 五篇 docs
