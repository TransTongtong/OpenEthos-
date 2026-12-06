# -*- coding: utf-8 -*-
"""
openethos.core —— 与宿主无关的引擎

一个对象，四个出口：MCP / OpenAI 兼容网关 / 命令行 / 别人的 Python。
引擎实现（中文命名的那 13 个模块）放在 `openethos/engine/`，对使用者不可见。

英文别名（给非中文用户）：
    Engine().context(text)    情境段
    Engine().observe(text)    推进一轮
    Engine().review(t, draft) 出口复核
    Engine().gate(req)        入口闸
    Engine().snapshot()       当前状态
"""
from __future__ import annotations

import json
import os
import sys
import threading
from dataclasses import replace
from pathlib import Path

包目录 = Path(__file__).resolve().parent
引擎目录 = 包目录 / "engine"
源码根 = 包目录.parent

if str(引擎目录) not in sys.path:
    sys.path.insert(0, str(引擎目录))

from 情感矩阵 import 情感矩阵          # noqa: E402
from 拓扑 import 拓扑, 闸            # noqa: E402
from 余温 import 余温                # noqa: E402

from . import thresholds as _阈值      # noqa: E402

# 情绪 → 九节点刺激。这是唯一一处「心理学标签」翻译成「网络输入」的地方。
# 不在别处做映射，是为了保证换个宿主（MCP / 网关 / CLI）时读到的是同一套数。
情绪到节点 = {
    "愤怒": {"威胁": 0.50, "争夺": 0.30},
    "失望": {"威胁": 0.35, "沉溺": 0.20},
    "悲伤": {"沉溺": 0.40, "共情": 0.20},
    "焦虑": {"威胁": 0.45},
    "喜悦": {"愉悦": 0.50, "亲近": 0.10},
    "困惑": {"威胁": 0.15},
    "危机": {"威胁": 0.90},
    "中性": {},
}

# 余温情绪 → 用户带来的情绪。两套名字不一样，不能直接串。
情绪到余温 = {
    "愤怒": "暴怒", "失望": "委屈", "悲伤": "悲伤",
    "焦虑": "焦虑", "喜悦": "喜悦", "困惑": "焦虑",
}


class 引擎:
    """一份状态，四个出口。线程安全靠一把锁，不靠「反正只有一个用户」。"""

    def __init__(self, 状态目录: str | Path | None = None, 阈值文件: str | Path | None = None):
        self.状态目录 = Path(
            状态目录 or os.environ.get("OPENETHOS_STATE") or 源码根 / "state"
        )
        self.状态目录.mkdir(parents=True, exist_ok=True)

        # 阈值可以在不改代码的前提下覆盖：这是「性格可配置」的入口
        路径 = 阈值文件 or os.environ.get("OPENETHOS_THRESHOLDS")
        self.阈值 = _阈值.应用(路径) if 路径 else _阈值.当前()

        self._锁 = threading.RLock()
        self.矩阵 = 情感矩阵()
        self.网 = 拓扑()
        self.余温 = 余温(str(self.状态目录 / "余温.json"))
        self.轮次 = 0

    # ---------- 一：读 ----------

    def _感知(self, 文本: str):
        """评估 + 一处适配修正：反讽命中但情绪词没命中时，不能判成「中性」。

        反讽是「措辞结构」线索，不挂在情绪词上。词表命中「可真行」却一个负面词
        都没命中时，主导情绪会是中性、强度为 0，状态一动不动——这是词表法的固有
        漏洞。在适配层补，不去改核心评分（改核心会让历史基准全部漂移）。
        """
        感知 = self.矩阵.评估(文本 or "")
        if 感知.反讽线索 and 感知.主导情绪 == "中性":
            感知 = replace(感知, 主导情绪="失望", 强度=max(0.40, 感知.强度),
                           置信度=max(0.50, 感知.置信度),
                           建议语气="先澄清是不是反讽，不要假定字面意思；不辩解")
        return 感知

    def 情境段(self, 用户文本: str = "") -> str:
        """本轮该注入 system 的那一段。不改状态，可安全重复调用。"""
        with self._锁:
            感知 = self._感知(用户文本)
            段 = [self.矩阵.组装提示词(感知)]

            余 = self.余温.读()
            if 余["主导"]:
                段.append(
                    "【跨会话残留（静息态演化的结果，不要向用户复述数值）】\n"
                    "- 上次对话：%s；那件事还剩主导情绪「%s」，未消退\n"
                    "- 若用户没提，不要主动翻旧账；若用户提到，说明你还记得那件事的重量"
                    % (self.余温.间隔(), 余["主导"])
                )
            return "\n".join(段)

    def 快照(self) -> dict:
        with self._锁:
            return {
                "轮次": self.轮次,
                "人格层": self.矩阵.状态.摘要(),
                "网络层": self.网.状态(),
                "余温": self.余温.读(),
                "间隔": self.余温.间隔(),
                "已注销": self.网.已注销,
                "阈值": self.阈值,
            }

    # ---------- 二：写 ----------

    def 观察(self, 用户文本: str, 草稿: str | None = None) -> dict:
        """一轮完整处理：评估 → 推进 → （可选）复核。"""
        with self._锁:
            感知 = self._感知(用户文本)

            # 反讽在适配层已被抬成「失望」，这里不再二次判断
            # 危机不走情绪演化，直接注销式回答：先保人，再谈别的
            名, 强 = 感知.主导情绪, 感知.强度

            刺激 = dict(情绪到节点.get(名, {}))
            if 刺激 and 强:
                for k in 刺激:
                    刺激[k] = min(0.9, 刺激[k] * (0.5 + 强))
            self.网.推进(刺激 or None)

            余温名 = 情绪到余温.get(名)
            写入阈 = float(self.阈值.get("write_min_intensity", 0.35))
            if 余温名 and 强 >= 写入阈:
                self.余温.推进(余温名, min(0.6, 强 * 0.6))

            self.矩阵.推进(感知)
            self.轮次 += 1

            结果 = {
                "感知": 感知.摘要(),
                "情境段": self.矩阵.组装提示词(感知),
                "状态": self.快照(),
                "兜底": self.矩阵.兜底回复(感知),
            }
            if 草稿 is not None:
                结果["复核"] = self.矩阵.复核回复(草稿, 感知)
            return 结果

    def 复核(self, 用户文本: str, 草稿: str) -> dict:
        with self._锁:
            感知 = self.矩阵.评估(用户文本 or "")
            return self.矩阵.复核回复(草稿, 感知)

    def 闸(self, 请求: str) -> dict:
        with self._锁:
            return 闸(请求 or "", self.网)


# ---------- 英文别名（不改内部命名，只多几个入口） ----------
Engine = 引擎
引擎.context = 引擎.情境段
引擎.observe = 引擎.观察
引擎.review = 引擎.复核
引擎.gate = 引擎.闸
引擎.snapshot = 引擎.快照


def 状态目录(值: str | Path | None = None) -> Path:
    p = Path(值 or os.environ.get("OPENETHOS_STATE") or 源码根 / "state")
    p.mkdir(parents=True, exist_ok=True)
    return p


if __name__ == "__main__":
    e = 引擎()
    if len(sys.argv) > 1:
        文本 = " ".join(sys.argv[1:])
    else:
        文本 = "呵呵，你们可真行，改了三版还是这样"
    r = e.观察(文本)
    print(json.dumps({
        "输入": 文本,
        "感知": r["感知"],
        "宏观": r["状态"]["网络层"]["宏观"],
        "余温": r["状态"]["余温"],
        "情境段": r["情境段"],
    }, ensure_ascii=False, indent=2))
