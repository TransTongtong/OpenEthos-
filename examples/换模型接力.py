"""换模型接力 · 状态不在模型里，所以换谁接手都一样

这个脚本故意开两个独立的 Engine 实例，模拟「Claude 聊完，DeepSeek 接手」：

    进程 A（Claude）── 三轮对话 ──▶ state/余温.json
    进程 B（DeepSeek）── 读同一个文件 ──▶ 接着聊，情绪曲线继续往下走

关键在于：B 从来没有见过 A 的对话内容。它读到的不是聊天记录，
是「那件事还剩多少温度」。

在仓库根目录运行：

    python examples/换模型接力.py
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

_根目录 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_根目录))

from openethos import Engine  # noqa: E402


def 一行(标签: str, 文本: str, 结果: dict) -> None:
    宏观 = 结果["状态"]["网络层"]["宏观"]
    余 = 结果["状态"]["余温"]
    尾巴 = "余温 %s %.2f" % (余["主导"], 余["强度"]) if 余["主导"] else "余温 —"
    print("  %-6s %-22s → %-3s %s" % (标签, 文本[:20], 宏观["标签"], 尾巴))


def main() -> int:
    # 独立目录：不碰仓库里的 state/，跑完即弃
    目录 = tempfile.mkdtemp(prefix="openethos_relay_")
    print("状态文件：%s\n" % Path(目录, "余温.json"))

    # ---------- 进程 A ----------
    print("【A · Claude 侧】")
    a = Engine(状态目录=目录)
    for 文本 in ("帮我看下这个接口怎么调",
                 "呵呵，你们可真行，改了三版还是这样",
                 "算了，我自己写吧"):
        一行("A", 文本, a.observe(文本))

    # 关键：只把状态文件交出去，不交对话内容
    快照 = json.loads(Path(目录, "余温.json").read_text(encoding="utf-8"))
    print("\n  A 交给 B 的只有这个文件：%s"
          % json.dumps(快照, ensure_ascii=False)[:120] + " …")
    print("  两条时间尺度分得很清：")
    print("    余温 = 慢变量（分钟–天级），落盘，跨进程跨模型")
    print("    九节点底色 = 快变量（秒–分钟级），进程内重建")

    # ---------- 进程 B ----------
    print("\n【B · DeepSeek 侧（全新实例，没读过上面任何一句话）】")
    b = Engine(状态目录=目录)
    读 = b.snapshot()["余温"]
    print("  接手时读到：%s %s" % (读["主导"] or "无", 读["强度"] or "—"))
    for 文本 in ("行，这次改得不错，谢了", "那明天能上线吗"):
        一行("B", 文本, b.observe(文本))

    print("\n换模型换掉的是「当下一时的底色」，换不掉「这件事还剩多少分量」。")
    print("同一个文件，两副脑子。**换模型，心情还在。**")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
