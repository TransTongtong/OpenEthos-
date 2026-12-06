# -*- coding: utf-8 -*-
"""
openethos.cli —— 一个命令，五个出口

    openethos demo                        四轮离线演示（不用 key，不联网）
    openethos context "用户原话"           要注入 system 的那一段
    openethos observe "用户原话"           推进一轮并打印状态
    openethos thresholds                 情绪与阈值表（Markdown）
    openethos thresholds --csv           同上，CSV
    openethos serve                       OpenAI 兼容网关
    openethos mcp                         MCP 服务器（stdio）
    openethos export                     生成五类宿主的接入产物
    openethos score                      跑七条连续自我判据
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

包目录 = Path(__file__).resolve().parent
仓库根 = 包目录.parent


def _引擎():
    from .core import 引擎
    return 引擎()


def 命令_demo(参数) -> int:
    # 演示必须从干净状态开始，否则接着昨天的委屈往下讲，数字就不可复现了
    import os
    import tempfile
    os.environ["OPENETHOS_STATE"] = tempfile.mkdtemp(prefix="openethos-demo-")
    from . import gateway
    gateway.引擎单例 = None
    return gateway.演示()


def 命令_context(参数) -> int:
    print(_引擎().情境段(" ".join(参数.文本)))
    return 0


def 命令_observe(参数) -> int:
    r = _引擎().观察(" ".join(参数.文本), 参数.draft)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


def 命令_阈值(参数) -> int:
    from . import thresholds
    if 参数.阈值文件:
        thresholds.应用(参数.阈值文件)
    文本 = thresholds.csv文本() if 参数.csv else thresholds.markdown()
    if 参数.out:
        Path(参数.out).write_text(文本, encoding="utf-8")
        print("已写入 %s" % 参数.out)
    else:
        print(文本)
    return 0


def 命令_serve(参数) -> int:
    import os
    from . import gateway
    if 参数.upstream:
        gateway.上游 = 参数.upstream.rstrip("/")
    if 参数.key:
        os.environ["OPENETHOS_KEY"] = 参数.key
    from http.server import ThreadingHTTPServer
    服务 = ThreadingHTTPServer((参数.host, 参数.port), gateway.网关)
    print("情感矩阵网关：http://%s:%d/v1" % (参数.host, 参数.port))
    print("上游：%s" % gateway.上游)
    print("把任意客户端的 base_url 指过来；先 `openethos demo` 可离线看效果。")
    try:
        服务.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    return 0


def 命令_mcp(参数) -> int:
    from . import mcp_server
    return mcp_server.main()


def 命令_export(参数) -> int:
    from .mcp_server import 工具
    出 = Path(参数.out or 仓库根 / "pack")
    出.mkdir(parents=True, exist_ok=True)

    def schema(t: dict) -> dict:
        return t["inputSchema"]

    (出 / "mcp.json").write_text(json.dumps({
        "mcpServers": {
            "emotion-matrix": {
                "command": "python",
                "args": ["-m", "openethos.mcp_server"],
                "env": {"PYTHONPATH": str(仓库根),
                        "OPENETHOS_STATE": str(仓库根 / "state")},
            }
        }
    }, ensure_ascii=False, indent=2), encoding="utf-8")

    (出 / "openai_tools.json").write_text(json.dumps({"tools": [{
        "type": "function",
        "function": {"name": t["name"], "description": t["description"],
                     "parameters": schema(t)}} for t in 工具]},
        ensure_ascii=False, indent=2), encoding="utf-8")

    (出 / "anthropic_tools.json").write_text(json.dumps({"tools": [{
        "name": t["name"], "description": t["description"],
        "input_schema": schema(t)} for t in 工具]},
        ensure_ascii=False, indent=2), encoding="utf-8")

    提示词 = 包目录 / "prompts" / "通用提示词.md"
    if 提示词.exists():
        (出 / "通用提示词.md").write_text(提示词.read_text(encoding="utf-8"),
                                          encoding="utf-8")

    from . import thresholds
    (出 / "状态卡片.md").write_text(
        "【上一轮结束时的状态（手工版，粘贴到新对话开头）】\n\n" + thresholds.markdown(),
        encoding="utf-8")

    名们 = sorted(p.name for p in 出.iterdir())
    print("已生成 %d 份 → %s" % (len(名们), 出))
    for n in 名们:
        print("  " + n)
    return 0


def 命令_score(参数) -> int:
    from .engine.连续自我 import 全测
    r = 全测()
    print(json.dumps({"总分": r["总分"], "各维": r["各维"], "判读": r["判读"]},
                     ensure_ascii=False, indent=2))
    return 0


def main(argv: list[str] | None = None) -> int:
    解 = argparse.ArgumentParser(prog="openethos", description="OpenEthos · 情感矩阵")
    子 = 解.add_subparsers(dest="cmd")

    子.add_parser("demo", help="四轮离线演示").set_defaults(函数=命令_demo)

    p = 子.add_parser("context", help="取注入 system 的情境段")
    p.add_argument("文本", nargs="+")
    p.set_defaults(函数=命令_context)

    p = 子.add_parser("observe", help="推进一轮")
    p.add_argument("文本", nargs="+")
    p.add_argument("--draft", default=None, help="顺带复核一段草稿")
    p.set_defaults(函数=命令_observe)

    p = 子.add_parser("thresholds", help="情绪与阈值表")
    p.add_argument("--csv", action="store_true")
    p.add_argument("--out", default=None)
    p.add_argument("--阈值文件", dest="阈值文件", default=None)
    p.set_defaults(函数=命令_阈值)

    p = 子.add_parser("serve", help="OpenAI 兼容网关")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8787)
    p.add_argument("--upstream", default=None, help="如 https://api.deepseek.com/v1")
    p.add_argument("--key", default=None)
    p.set_defaults(函数=命令_serve)

    子.add_parser("mcp", help="MCP 服务器（stdio）").set_defaults(函数=命令_mcp)

    p = 子.add_parser("export", help="生成接入产物")
    p.add_argument("--out", default=None)
    p.set_defaults(函数=命令_export)

    子.add_parser("score", help="七条连续自我判据").set_defaults(函数=命令_score)

    参数 = 解.parse_args(argv)
    if not getattr(参数, "函数", None):
        解.print_help()
        return 0
    return 参数.函数(参数)


if __name__ == "__main__":
    sys.exit(main())
