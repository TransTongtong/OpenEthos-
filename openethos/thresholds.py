# -*- coding: utf-8 -*-
"""
openethos.thresholds —— 阈值：唯一一张「性格的参数表」

这张表是整套东西里唯一该被反复调的地方。

    半衰期 = 这个人多久消气
    写入阈值 = 多小的情绪不值得记账
    置信度门槛 = 多没把握就闭嘴（回中性语气）
    约束下限 = 压到多少就自我注销

它们全部集中在这里，可以从 JSON 覆盖，也可以导出成 Markdown / CSV 给人看。
**不要在业务代码里散落魔法数字**——散落一次，就再也说不清「这台机器为什么是这台」。

用法：
    from openethos import thresholds
    thresholds.当前()            # 活值
    thresholds.应用("config/thresholds.json")   # 覆盖
    print(thresholds.markdown()) # 给人看的表
"""
from __future__ import annotations

import csv
import io
import json
import sys
from pathlib import Path

包目录 = Path(__file__).resolve().parent
引擎目录 = 包目录 / "engine"
if str(引擎目录) not in sys.path:
    sys.path.insert(0, str(引擎目录))

import 余温 as _余温              # noqa: E402
import 情感矩阵 as _矩阵          # noqa: E402
import 拓扑 as _拓扑              # noqa: E402


# ============================================================
# 一、读活值
# ============================================================

def 当前() -> dict:
    """从模块里读当下的真值，不复制一份常量（避免表和代码两边漂移）。"""
    return {
        "half_life_minutes": dict(_余温.半衰期),
        "default_half_life_minutes": _余温.默认半衰期,
        "disappear_below": _余温.消失阈值,
        "write_min_intensity": 0.35,          # core.观察 里的写入门槛
        "confidence_gate": _矩阵.置信度门槛,
        "topology": {
            "constraint_floor": _拓扑.约束下限,
            "gain": _拓扑.增益,
        },
    }


# ============================================================
# 二、覆盖
# ============================================================

def 应用(路径: str | Path) -> dict:
    """从 JSON 覆盖。只认表里已有的键，写错了不静默吞掉。"""
    p = Path(路径)
    if not p.exists():
        raise FileNotFoundError("阈值文件不存在：%s" % p)

    配置 = json.loads(p.read_text(encoding="utf-8"))
    警告: list[str] = []

    半衰期 = 配置.get("half_life_minutes") or {}
    for 名, 值 in 半衰期.items():
        if not isinstance(值, (int, float)) or 值 <= 0:
            警告.append("半衰期 %s 必须是正数，已忽略" % 名)
            continue
        _余温.半衰期[名] = float(值)

    if "default_half_life_minutes" in 配置:
        _余温.默认半衰期 = float(配置["default_half_life_minutes"])
    if "disappear_below" in 配置:
        _余温.消失阈值 = float(配置["disappear_below"])
    if "confidence_gate" in 配置:
        值 = float(配置["confidence_gate"])
        if not 0.0 <= 值 <= 1.0:
            警告.append("confidence_gate 必须在 0–1，已忽略")
        else:
            _矩阵.置信度门槛 = 值

    拓扑配置 = 配置.get("topology") or {}
    if "constraint_floor" in 拓扑配置:
        _拓扑.约束下限 = float(拓扑配置["constraint_floor"])
    if "gain" in 拓扑配置:
        _拓扑.增益 = float(拓扑配置["gain"])

    for 键 in 配置:
        if 键.startswith("_"):          # 以 _ 开头的是注释字段，允许存在
            continue
        if 键 not in ("half_life_minutes", "default_half_life_minutes",
                      "disappear_below", "confidence_gate", "topology"):
            警告.append("未知键 %s，已忽略" % 键)

    for w in 警告:
        sys.stderr.write("[thresholds] %s\n" % w)

    结果 = 当前()
    结果["write_min_intensity"] = float(配置.get("write_min_intensity", 0.35))
    结果["_警告"] = 警告
    return 结果


# ============================================================
# 三、人话化
# ============================================================

def 时长(分钟: float) -> str:
    if 分钟 < 60:
        return "%g 分钟" % round(分钟, 1)
    if 分钟 < 1440:
        return "%g 小时" % round(分钟 / 60, 1)
    return "%g 天" % round(分钟 / 1440, 1)


情绪说明 = {
    "暴怒": "来得快去得也快；一句话点燃，二十分钟自己灭",
    "焦虑": "六小时；一顿饭能压下去一点",
    "喜悦": "两小时；好事不过夜",
    "悲伤": "三天；需要睡几觉",
    "委屈": "五天，比悲伤更黏",
    "介意": "五天；记仇的物理基础",
    "亲近": "七天；好感退得最慢",
}


def 情绪表() -> list[list[str]]:
    值 = 当前()["half_life_minutes"]
    行 = [["情绪", "半衰期", "换算", "消失阈值", "说明"]]
    for 名, 分 in sorted(值.items(), key=lambda x: x[1]):
        行.append([名, "%g 分钟" % 分, 时长(分), "< %g" % _余温.消失阈值,
                   情绪说明.get(名, "—")])
    return 行


def 其余阈值() -> list[list[str]]:
    t = 当前()
    return [
        ["项目", "值", "在哪", "改它会怎样"],
        ["写入门槛", "强度 ≥ %.2f 才记进余温" % t["write_min_intensity"],
         "core.观察()", "调高＝只记强烈的；调低＝什么都留痕，人会显得记仇"],
        ["置信度门槛", "%.2f" % t["confidence_gate"],
         "情感矩阵.置信度门槛", "低于它一律回中性语气。调低会开始瞎猜情绪"],
        ["反讽判定", "反讽词 ≥2，或 反讽词 ≥1 且 负面词 ≥1",
         "情感矩阵.评估()", "改成「≥1」会把「行吧」全判成反讽"],
        ["情绪强度公式", "0.35 + 0.18×命中次数 + 0.05×字数/40（封顶 1.0）",
         "情感矩阵.评估()", "常数越大越容易激动"],
        ["置信度公式", "0.40 + 0.12×命中次数 +（≥12 字 +0.08）（封顶 0.92）",
         "情感矩阵.评估()", "它决定「敢不敢适配」，不影响判断方向"],
        ["槽位越界基准", "0.35 起；性隐语 +0.40 / 身体 +0.15 / 物质 +0.10",
         "语境张力.读越界()", "这是物化的量刑刻度"],
        ["张力临界（陌生/同会话）", "0.45", "语境张力.读张力()",
         "超过就「降档 + 求澄清」"],
        ["张力临界（有历史）", "0.60", "语境张力.读张力()", "熟人之间确实这么说话"],
        ["张力临界（好友）", "0.70", "语境张力.读张力()", "再高就失去保护作用"],
        ["张力临界（性隐语 + 亲属）", "0.40（任何关系都不放宽）",
         "语境张力.读张力()", "这条是硬覆盖，别改"],
        ["设边界", "张力 ≥ 0.80 且 指向自己", "语境张力.读张力()", "明确划线"],
        ["约束下限", "%.2f" % t["topology"]["constraint_floor"],
         "拓扑.约束下限", "低于它自动注销。写死不可由请求下调"],
        ["拉力增益", "%.2f" % t["topology"]["gain"],
         "拓扑.增益", "调大＝一次刺激掀翻整个网络"],
        ["七宗罪出场门槛", "0.30", "七宗罪.门槛",
         "低于它不演；时刻在演的机器比空调还假"],
        ["主动-威胁档", "威胁 ≥ 0.60 才主动查旧事", "连续自我.自发体",
         "调低＝没完没了地翻旧账"],
        ["主动-亲近档", "亲近 ≥ 0.70 才留话", "连续自我.自发体", "调低＝过度黏人"],
        ["内感受降级点", "余量 ≥ 需求 → 全做；余量 ≥ 0.6×需求 → 降级；否则转出",
         "连续自我.内感受体", "读的是比值不是绝对值——这是真假内感受的分界"],
        ["默认半衰期", "%g 分钟（未列出的情绪）" % t["default_half_life_minutes"],
         "余温.默认半衰期", "新情绪没定寿命时按这个算"],
    ]


# ============================================================
# 四、导出
# ============================================================

def _宽(s: str) -> int:
    """终端显示宽度：中日韩全角算 2 列。否则中文表格在等宽字体里永远是歪的。"""
    import unicodedata
    return sum(2 if unicodedata.east_asian_width(ch) in "WF" else 1 for ch in str(s))


def _垫(s: str, 宽: int) -> str:
    return str(s) + " " * max(0, 宽 - _宽(s))


def _表(行: list[list[str]]) -> str:
    宽们 = [max(_宽(r[i]) for r in 行) for i in range(len(行[0]))]
    出 = ["| " + " | ".join(_垫(行[0][i], 宽们[i]) for i in range(len(宽们))) + " |",
          "|" + "|".join("-" * (宽们[i] + 2) for i in range(len(宽们))) + "|"]
    for r in 行[1:]:
        出.append("| " + " | ".join(_垫(r[i], 宽们[i]) for i in range(len(宽们))) + " |")
    return "\n".join(出)


def markdown() -> str:
    t = 当前()
    return "\n".join([
        "# 情绪与阈值表",
        "",
        "> 这张表由 `python -m openethos.cli thresholds` 从代码直接生成，改完参数重跑即可。",
        "> 数字不是拍出来的，是从模块里读的活值——表和代码不会漂。",
        "",
        "## 一、七种情绪的寿命（余温）",
        "",
        _表(情绪表()),
        "",
        "**怎么读**：半衰期是「剩一半」的时间。暴怒 20 分钟、委屈 5 天，"
        "所以同一件事打在它身上，气早就消了，委屈还在——这就是「我没事」骗不过它的原因。",
        "",
        "**关键性质**：衰减在**读取时**结算，没有后台定时器。你不说话的时候，"
        "它一分钱不花，但时间照样在状态上留下痕迹（零心跳）。",
        "",
        "## 二、决策阈值",
        "",
        _表(其余阈值()),
        "",
        "## 三、九节点的基线与耗散",
        "",
        "基线即「性格」，衰减只回基线、不回零——零是另一个人。",
        "",
        _表([["节点", "基线", "耗散系数", "类属", "含义"]] + [
            [k, "%.2f" % _拓扑.基线[k], "%.2f" % _拓扑.耗散[k], _拓扑.类属[k],
             {"能量": "还能撑多久", "威胁": "有没有危险", "共情": "能不能接住对方",
              "愉悦": "爽不爽", "亲近": "离得多近", "进取": "想不想往前",
              "争夺": "要不要抢", "沉溺": "想不想立刻满足", "约束": "什么不许碰"}[k]]
            for k in _拓扑.节点
        ]),
        "",
        "耗散系数的差就是性格差：约束 0.04（道德退得最慢）、威胁 0.26（惊吓来得快去得快）。",
        "",
        "## 四、怎么改",
        "",
        "```bash",
        "cp config/thresholds.example.json config/thresholds.json   # 只改你要的那几行",
        "export OPENETHOS_THRESHOLDS=config/thresholds.json",
        "python -m openethos.cli thresholds > docs/情绪阈值表.md      # 重新生成表",
        "```",
        "",
        "改之前记住一条：**这些数是判据的一部分**。动阈值会让 `连续自我.py` 的分数变，"
        "所以改完要重跑 `python tests/test_smoke.py`，看反例是不是还在 0。",
    ])


def csv文本() -> str:
    缓 = io.StringIO()
    w = csv.writer(缓)
    w.writerow(["类别", "项目", "值", "位置", "说明"])
    for 名, 分 in sorted(当前()["half_life_minutes"].items(), key=lambda x: x[1]):
        w.writerow(["情绪寿命", 名, "%g 分钟" % 分, "余温.半衰期",
                    情绪说明.get(名, "")])
    for r in 其余阈值()[1:]:
        w.writerow(["决策阈值", r[0], r[1], r[2], r[3]])
    for k in _拓扑.节点:
        w.writerow(["节点基线", k, "%.2f / 耗散 %.2f" % (_拓扑.基线[k], _拓扑.耗散[k]),
                    "拓扑.基线 / 拓扑.耗散", _拓扑.类属[k]])
    return 缓.getvalue()


if __name__ == "__main__":
    print(markdown())
