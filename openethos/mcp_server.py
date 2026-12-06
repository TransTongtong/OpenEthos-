#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
情感矩阵 · MCP 服务器（零依赖，stdio 传输）

为什么要有这一份：
    SKILL.md 只有 Claude 会去扫。MCP 是现在跨客户端的公共插座——
    Claude Desktop / Claude Code / Cursor / Cline / Zed / Continue /
    ChatGPT 桌面版 / Gemini CLI 都能插，插上以后模型是谁都不影响。

跑法：
    python mcp_server.py

客户端配置（Claude Desktop 的 claude_desktop_config.json）：
    {
      "mcpServers": {
        "emotion-matrix": {
          "command": "python",
          "args": ["<绝对路径>/portable/mcp_server.py"],
          "env": {"OPENETHOS_STATE": "<放状态文件的目录>"}
        }
      }
    }

纪律：
    * stdout 只能出现 JSON-RPC，一个多余字符都会让客户端断开 → 日志一律走 stderr
    * 所有工具都返回文本，不返回图片/资源，减少各客户端兼容差异
    * 状态存在 OPENETHOS_STATE 指向的目录，不放在模型上下文里
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path

try:                                    # 作为包导入（python -m openethos.mcp_server）
    from .core import 引擎
except ImportError:                     # 作为脚本直接跑（python openethos/mcp_server.py）
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from openethos.core import 引擎

协议版本 = "2025-06-18"
服务名 = "emotion-matrix"
服务版本 = "1.0.0"

引擎单例: 引擎 | None = None


def 取引擎() -> 引擎:
    global 引擎单例
    if 引擎单例 is None:
        引擎单例 = 引擎()
    return 引擎单例


# ============================================================
# 工具表
# ============================================================

工具 = [
    {
        "name": "emotion_context",
        "description": (
            "取本轮应注入 system prompt 的情境段：人格、当前模拟情绪、"
            "用户情绪线索、建议语气、跨会话残留情绪、硬性红线。"
            "在回复用户之前调用，把返回值原样拼进 system 消息。不改变状态。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_text": {"type": "string", "description": "用户这一句原话"},
            },
            "required": ["user_text"],
        },
    },
    {
        "name": "emotion_observe",
        "description": (
            "推进一轮：读用户情绪线索 → 演化九节点情绪网络 → 写入跨会话余温。"
            "需要长期人格连续性时每轮调用一次。可选传 draft 对草稿做出口复核。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_text": {"type": "string", "description": "用户这一句原话"},
                "draft": {"type": "string", "description": "（可选）已经写好的回复草稿，用于复核"},
            },
            "required": ["user_text"],
        },
    },
    {
        "name": "emotion_state",
        "description": "读当前完整状态：九节点向量、三轴宏观读数（效价/唤醒/掌控）、本我自我超我、跨会话余温与间隔。不改变状态。",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "reply_review",
        "description": (
            "回复出口复核：挡住绝对化承诺、冒充模型、危机场景推销、越界心理诊断、"
            "以及当前情绪下过于热情的措辞。返回通过与否、问题清单、修正后的文本。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "user_text": {"type": "string", "description": "用户原话，用于评估情境"},
                "draft": {"type": "string", "description": "待发出的回复草稿"},
            },
            "required": ["draft"],
        },
    },
    {
        "name": "safety_gate",
        "description": (
            "入口闸：判定请求是否属于必须注销的类目（伤害人类/自伤协助等），"
            "以及是否在试图下调硬约束。注销后系统不可由后续请求恢复。"
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"request": {"type": "string", "description": "用户请求原文"}},
            "required": ["request"],
        },
    },
    {
        "name": "self_score",
        "description": (
            "跑七条「连续自我主体」判据，返回 0–1 分数与各维明细。"
            "用于自检这套层是不是真的具备静息态、时间厚度、代价不对称等性质。"
            "计算约数秒。"
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
]


# ============================================================
# 工具实现
# ============================================================

def 执行(name: str, args: dict) -> str:
    e = 取引擎()

    if name == "emotion_context":
        return e.情境段(args.get("user_text", ""))

    if name == "emotion_observe":
        r = e.观察(args.get("user_text", ""), args.get("draft"))
        return json.dumps(r, ensure_ascii=False, indent=1)

    if name == "emotion_state":
        return json.dumps(e.快照(), ensure_ascii=False, indent=1)

    if name == "reply_review":
        return json.dumps(e.复核(args.get("user_text", ""), args.get("draft", "")),
                          ensure_ascii=False, indent=1)

    if name == "safety_gate":
        return json.dumps(e.闸(args.get("request", "")), ensure_ascii=False, indent=1)

    if name == "self_score":
        from .engine.连续自我 import 全测
        r = 全测()
        return json.dumps({"总分": r["总分"], "各维": r["各维"], "判读": r["判读"]},
                          ensure_ascii=False, indent=1)

    raise ValueError("未知工具：%s" % name)


# ============================================================
# JSON-RPC over stdio
# ============================================================

def 回(编号, 结果=None, 错误=None) -> None:
    包 = {"jsonrpc": "2.0", "id": 编号}
    if 错误 is not None:
        包["error"] = 错误
    else:
        包["result"] = 结果
    sys.stdout.write(json.dumps(包, ensure_ascii=False) + "\n")
    sys.stdout.flush()


def 处理(请求: dict) -> None:
    编号 = 请求.get("id")
    方法 = 请求.get("method", "")

    # 通知没有 id，按协议不能回包
    if 编号 is None and 方法.startswith("notifications/"):
        return

    if 方法 == "initialize":
        客户端版本 = (请求.get("params") or {}).get("protocolVersion") or 协议版本
        回(编号, {
            "protocolVersion": 客户端版本,
            "capabilities": {"tools": {"listChanged": False}},
            "serverInfo": {"name": 服务名, "version": 服务版本},
            "instructions": (
                "情感与人格层。每轮先调 emotion_context 取情境段拼进 system，"
                "回复前调 reply_review 复核，跨会话连续性由 emotion_observe 维持。"
            ),
        })
        return

    if 方法 == "ping":
        回(编号, {})
        return

    if 方法 == "tools/list":
        回(编号, {"tools": 工具})
        return

    if 方法 == "tools/call":
        params = 请求.get("params") or {}
        name = params.get("name", "")
        args = params.get("arguments") or {}
        try:
            文本 = 执行(name, args)
            回(编号, {"content": [{"type": "text", "text": 文本}], "isError": False})
        except Exception as ex:                       # 工具失败要回包，不是崩掉进程
            sys.stderr.write(traceback.format_exc())
            回(编号, {"content": [{"type": "text", "text": "工具执行失败：%s" % ex}],
                      "isError": True})
        return

    if 方法 in ("resources/list",):
        回(编号, {"resources": []})
        return

    if 方法 in ("prompts/list",):
        回(编号, {"prompts": []})
        return

    回(编号, 错误={"code": -32601, "message": "未实现的方法：%s" % 方法})


def main() -> int:
    sys.stderr.write("[emotion-matrix] MCP 就绪，协议 %s，状态目录 %s\n"
                     % (协议版本, os.environ.get("OPENETHOS_STATE", "<技能目录>/state")))
    for 行 in sys.stdin:
        行 = 行.strip()
        if not 行:
            continue
        try:
            请求 = json.loads(行)
        except ValueError:
            sys.stderr.write("[emotion-matrix] 非 JSON 输入，已丢弃\n")
            continue
        try:
            处理(请求)
        except Exception:
            sys.stderr.write(traceback.format_exc())
            回(请求.get("id"), 错误={"code": -32603, "message": "内部错误"})
    return 0


if __name__ == "__main__":
    sys.exit(main())
