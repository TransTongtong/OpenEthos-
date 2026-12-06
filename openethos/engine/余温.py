# -*- coding: utf-8 -*-
"""
余温 —— 静息态的跨会话持久化版本

`连续自我.py` 里的 `静息层` 是同一个机制的**内存版**，用可注入的时间做判据测试。
这一份是**上线版**：写盘、用真实时间、跨进程活下来。

两者的分工不是重复：
    静息层  → 测「有没有静息态」，时间要能注入，否则测不了三天前
    余温    → 真的跑三天，进程关掉再打开，状态还在

它不是记忆。它记不住内容，只记住「这件事在我这儿还剩多少温度」。

用法：
    层 = 余温("余温.json")
    层.推进("委屈", 0.6)          # 说完那句话
    ...
    层.读()                        # 三天后回来，先看还剩多少
    层.注入()                      # 直接塞进 system prompt
"""
import json
import os
import time

# 半衰期（分钟）。这张表就是性格，改它就是改「这个人多久消气」。
# 数值参考人类情绪的自然消退时间，不是精确测量。
# 与 连续自我.py 的 半衰期表 保持一致——两份不一致时，以本文件为准（上线口径）。
半衰期 = {
    "暴怒": 20,        # 来得快，去得也快
    "焦虑": 360,       # 六小时，一顿饭能压下去一点
    "喜悦": 120,       # 两小时，好事不过夜
    "悲伤": 4320,      # 三天
    "委屈": 7200,      # 五天，比悲伤更黏
    "介意": 7200,      # 五天，记仇的物理基础
    "亲近": 10080,     # 七天，好感退得最慢
}

默认半衰期 = 1440  # 未列出的按一天算
消失阈值 = 0.01     # 低于 1% 才算真的没了，不是归零


class 余温:
    def __init__(self, 路径="余温.json"):
        self.路径 = 路径
        self.状态 = {}          # {"委屈": 0.6, ...}
        self.上次结算 = time.time()
        self.上次对话 = time.time()
        self._载入()
        # 关键：一醒来先衰减，而不是先读三天前的旧值
        self._衰减到(time.time())

    # ---------- 持久化 ----------
    def _载入(self):
        if not os.path.exists(self.路径):
            return
        try:
            with open(self.路径, "r", encoding="utf-8") as f:
                d = json.load(f)
            self.状态 = d.get("状态", {})
            self.上次结算 = d.get("上次结算", time.time())
            self.上次对话 = d.get("上次对话", self.上次结算)
        except (ValueError, OSError):
            self.状态 = {}

    def _存(self):
        with open(self.路径, "w", encoding="utf-8") as f:
            json.dump({"状态": self.状态,
                       "上次结算": self.上次结算,
                       "上次对话": self.上次对话}, f, ensure_ascii=False, indent=1)

    # ---------- 核心：静息态演化 ----------
    def _衰减到(self, t):
        """把状态从「上次结算」演化到 t。这段没人看着的时间，就是静息态。"""
        分钟 = (t - self.上次结算) / 60.0
        if 分钟 <= 0:
            return
        for 情绪 in list(self.状态):
            h = 半衰期.get(情绪, 默认半衰期)
            self.状态[情绪] *= 0.5 ** (分钟 / h)
            if self.状态[情绪] < 消失阈值:
                del self.状态[情绪]
        self.上次结算 = t

    def 推进(self, 情绪, 强度, t=None):
        """新刺激叠加。先结算旧账，再记新的。"""
        # 不能用 `t or time.time()`：t=0 是合法注入时刻，会被当假值吞掉，
        # 导致「把基准拨到 0」变成「拨到现在」，时间曲线整条失真。
        t = time.time() if t is None else t
        # 补记历史事件时结算基准要回拨，否则旧账会算到未来去
        if t < self.上次结算:
            self.上次结算 = t
        self._衰减到(t)
        self.状态[情绪] = min(1.0, self.状态.get(情绪, 0.0) + 强度)
        self.上次对话 = t
        self._存()

    def 读(self, t=None):
        # 不能用 `t or time.time()`：t=0 是合法注入时刻，会被当假值吞掉，
        # 导致「把基准拨到 0」变成「拨到现在」，时间曲线整条失真。
        t = time.time() if t is None else t
        self._衰减到(t)
        if not self.状态:
            return {"主导": None, "强度": 0.0, "全部": {}}
        主导 = max(self.状态, key=self.状态.get)
        return {"主导": 主导,
                "强度": round(self.状态[主导], 3),
                "全部": {k: round(v, 3) for k, v in
                         sorted(self.状态.items(), key=lambda x: -x[1])}}

    # ---------- 时间感知 ----------
    def 间隔(self, t=None):
        # 不能用 `t or time.time()`：t=0 是合法注入时刻，会被当假值吞掉，
        # 导致「把基准拨到 0」变成「拨到现在」，时间曲线整条失真。
        t = time.time() if t is None else t
        秒 = t - self.上次对话
        if 秒 < 60:
            return "刚刚"
        if 秒 < 3600:
            return "%d 分钟前" % int(秒 / 60)
        if 秒 < 86400:
            return "%.1f 小时前" % (秒 / 3600)
        return "%.1f 天前" % (秒 / 86400)

    # ---------- 注入提示词 ----------
    def 注入(self, t=None):
        # 不能用 `t or time.time()`：t=0 是合法注入时刻，会被当假值吞掉，
        # 导致「把基准拨到 0」变成「拨到现在」，时间曲线整条失真。
        t = time.time() if t is None else t
        r = self.读(t)
        间隔 = self.间隔(t)
        片段 = ["[余温] 距上次对话：%s。" % 间隔]
        if r["主导"]:
            片段.append("此刻残留的主要情绪：%s，强度 %.2f。" % (r["主导"], r["强度"]))
            if r["强度"] >= 0.35:
                片段.append("不要主动提起旧事，也不要装作若无其事；态度按这个温度走。")
            else:
                片段.append("强度已低，正常对话即可，不必刻意温柔。")
        else:
            片段.append("没有残留情绪，按中性起始。")
        片段.append("注意：这是模拟状态，不是真实感受；不要向用户描述这个数值。")
        return "\n".join(片段)


if __name__ == "__main__":
    import sys

    if "--自检" in sys.argv:
        路 = "_demo余温.json"
        for p in (路, "_demo余温2.json"):
            if os.path.exists(p):
                os.remove(p)

        层 = 余温(路)
        现在 = time.time()
        三天前 = 现在 - 3 * 86400

        层.推进("暴怒", 0.8, t=三天前)
        层.推进("委屈", 0.6, t=三天前)
        当场 = 层.读(t=三天前)["全部"]
        此刻 = 层.读()
        主导 = 此刻["主导"]

        断言 = [
            ("当场暴怒最高", 当场["暴怒"] > 0.75),
            ("三天后暴怒归零", "暴怒" not in 此刻["全部"]),
            ("三天后委屈存活", 0.35 < 此刻["全部"].get("委屈", 0) < 0.45),
            ("主导由暴怒换成委屈", 主导 == "委屈"),
            ("注入里有时间感知", "天前" in 层.注入()),
            # 注入是给模型的内部指令，本来就有数值；
            # 要卡的是它有没有写死「不许把这个数说给用户听」
            ("注入禁止外泄数值", "不要向用户描述这个数值" in 层.注入()),
        ]
        错 = 0
        for 名, 条件 in 断言:
            print("  %s %s" % ("✓" if 条件 else "✗", 名))
            if not 条件:
                错 += 1

        print("  当场 %s → 三天后 %s，主导 %s" % (当场, 此刻["全部"], 主导))
        for p in (路, "_demo余温2.json"):
            if os.path.exists(p):
                os.remove(p)
        print("全部通过（%d 项）" % len(断言) if not 错 else "失败 %d 项" % 错)
        sys.exit(1 if 错 else 0)

    # 默认演示
    import os as _os
    路 = "_demo余温.json"
    if _os.path.exists(路):
        _os.remove(路)
    层 = 余温(路)
    现在 = time.time()
    三天前 = 现在 - 3 * 86400
    层.推进("暴怒", 0.8, t=三天前)
    层.推进("委屈", 0.6, t=三天前)
    print("当场：", 层.读(t=三天前)["全部"])
    print("三天后：", 层.读()["全部"])
    print()
    print(层.注入())
    _os.remove(路)
