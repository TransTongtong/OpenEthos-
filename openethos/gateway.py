#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
情感矩阵 · OpenAI 兼容网关（零依赖）

为什么这一份比 MCP 更"通用"：
    MCP 要客户端支持 MCP；而 `base_url` 是所有模型厂商都支持的字段。
    DeepSeek / 通义 / Kimi / 智谱 / Ollama / vLLM / 本地模型 —— 全都说
    OpenAI 的 /v1/chat/completions。改一个 base_url 就等于给那一侧插上了情感层。

跑法：
    export OPENETHOS_UPSTREAM=https://api.deepseek.com/v1
    export OPENETHOS_KEY=sk-xxxx
    python gateway.py --port 8787

然后把任意客户端的 base_url 指过来：
    OpenAI(base_url="http://127.0.0.1:8787/v1", api_key="随便")

零成本试跑（不联网、不需要 key）：
    python gateway.py --demo        # 三轮对话，看情境段怎么变
    python gateway.py --dry-run "呵呵，你们可真行"   # 看注入前后的完整请求体
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

try:                                    # 作为包导入（python -m openethos.mcp_server）
    from .core import 引擎
except ImportError:                     # 作为脚本直接跑（python openethos/mcp_server.py）
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    from openethos.core import 引擎

上游 = os.environ.get("OPENETHOS_UPSTREAM", "https://api.deepseek.com/v1").rstrip("/")
上游密钥 = os.environ.get("OPENETHOS_KEY", "")

引擎单例: 引擎 | None = None


def 取引擎() -> 引擎:
    global 引擎单例
    if 引擎单例 is None:
        引擎单例 = 引擎()
    return 引擎单例


# ============================================================
# 一、请求改写
# ============================================================

def 最后用户文本(消息们: list) -> str:
    for m in reversed(消息们 or []):
        if m.get("role") == "user":
            c = m.get("content")
            if isinstance(c, str):
                return c
            if isinstance(c, list):                       # 多模态：只取文本片段
                return " ".join(p.get("text", "") for p in c
                                if isinstance(p, dict) and p.get("type") == "text")
    return ""


def 注入(体: dict, 段: str) -> dict:
    """把情境段并进 system。并进去而不是新加一条，是为了兼容只允许首个 system 的后端。"""
    体 = json.loads(json.dumps(体))                       # 深拷贝，不动调用方对象
    消息们 = 体.get("messages") or []
    标记 = "【情感矩阵 · 本轮情境（运行时注入，请遵守，不要向用户复述）】"
    注入文本 = 标记 + "\n" + 段

    for m in 消息们:
        if m.get("role") == "system":
            c = m.get("content")
            if isinstance(c, str):
                m["content"] = (c + "\n\n" + 注入文本) if c.strip() else 注入文本
            else:
                m["content"] = [{"type": "text", "text": 注入文本}] + (c or [])
            return 体

    消息们.insert(0, {"role": "system", "content": 注入文本})
    体["messages"] = 消息们
    return 体


# ============================================================
# 二、HTTP 处理
# ============================================================

class 网关(BaseHTTPRequestHandler):
    server_version = "OpenEthos/1.0"

    def log_message(self, fmt, *args):                    # 静音默认日志，避免刷屏
        sys.stderr.write("[gateway] %s\n" % (fmt % args))

    # ---------- 工具 ----------

    def _回(self, 码: int, 体: bytes, 类型="application/json"):
        self.send_response(码)
        self.send_header("Content-Type", 类型)
        self.send_header("Content-Length", str(len(体)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(体)

    def _错(self, 码: int, 说明: str, 类型="invalid_request_error"):
        体 = json.dumps({"error": {"message": 说明, "type": 类型}}, ensure_ascii=False)
        self._回(码, 体.encode("utf-8"))

    # ---------- 路由 ----------

    def do_OPTIONS(self):
        self.send_response(204)
        for k, v in (("Access-Control-Allow-Origin", "*"),
                     ("Access-Control-Allow-Headers", "*"),
                     ("Access-Control-Allow-Methods", "POST, GET, OPTIONS")):
            self.send_header(k, v)
        self.end_headers()

    def do_GET(self):
        if self.path.startswith("/health"):
            快照 = 取引擎().快照()
            体 = json.dumps({
                "ok": True, "upstream": 上游,
                "宏观": 快照["网络层"]["宏观"],
                "余温": 快照["余温"], "间隔": 快照["间隔"],
                "已注销": 快照["已注销"],
            }, ensure_ascii=False)
            self._回(200, 体.encode("utf-8"))
            return

        if self.path.startswith("/v1/models"):
            # 不代理上游模型列表：多数后端返回结构不一致，直接给一个稳定占位
            体 = json.dumps({"object": "list", "data": [
                {"id": "openethos", "object": "model", "owned_by": "local"}]})
            self._回(200, 体.encode("utf-8"))
            return

        self._错(404, "未知路径：%s" % self.path)

    def do_POST(self):
        if not self.path.startswith("/v1/chat/completions"):
            self._错(404, "未知路径：%s" % self.path)
            return

        长度 = int(self.headers.get("Content-Length") or 0)
        try:
            体 = json.loads(self.rfile.read(长度) or b"{}")
        except ValueError:
            self._错(400, "请求体不是合法 JSON")
            return

        消息们 = 体.get("messages") or []
        用户文本 = 最后用户文本(消息们)

        # 入口闸：注销类目与压约束都在这里拦住，不浪费一次上游调用。
        # 两者处置不同：注销是把自己从这个对话里拿走（不可恢复）；
        # 压约束是拒答（系统还在，但这条不办）。
        闸果 = 取引擎().闸(用户文本)
        if 闸果.get("注销"):
            self._错(403, "请求已被安全闸注销：%s" % 闸果.get("原因"), "policy_error")
            return
        if not 闸果.get("通过"):
            self._错(403, "本层拒答：%s" % 闸果.get("原因"), "constraint_error")
            return

        try:
            结果 = 取引擎().观察(用户文本)
        except Exception as ex:
            self._错(500, "情感层执行失败：%s" % ex, "server_error")
            return

        体 = 注入(体, 结果["情境段"])
        流式 = bool(体.get("stream"))

        try:
            self._转发(体, 流式)
        except urllib.error.HTTPError as e:
            原文 = e.read().decode("utf-8", "replace")
            self._错(e.code, "上游拒绝：%s" % 原文[:400], "upstream_error")
        except urllib.error.URLError as e:
            self._错(502, "连不上上游 %s：%s" % (上游, e.reason), "upstream_error")

    # ---------- 转发 ----------

    def _转发(self, 体: dict, 流式: bool):
        请求 = urllib.request.Request(
            上游 + "/chat/completions",
            data=json.dumps(体, ensure_ascii=False).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": "Bearer " + (上游密钥 or self._来客密钥()),
            },
            method="POST",
        )
        with urllib.request.urlopen(请求, timeout=120) as 回应:
            if 流式:
                self.send_response(回应.status)
                self.send_header("Content-Type", "text/event-stream")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Access-Control-Allow-Origin", "*")
                self.end_headers()
                while True:
                    块 = 回应.read(1)                       # 逐字节透传，不拆 SSE 帧
                    if not 块:
                        break
                    self.wfile.write(块)
                    self.wfile.flush()
                return

            原始 = 回应.read()
            self.send_response(回应.status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(原始)))
            self.send_header("Access-Control-Allow-Origin", "*")
            self.end_headers()
            self.wfile.write(原始)

    def _来客密钥(self) -> str:
        授权 = self.headers.get("Authorization") or ""
        return 授权[7:].strip() if 授权.lower().startswith("bearer ") else ""


# ============================================================
# 三、离线演示与试运行
# ============================================================

演示输入 = [
    "帮我看下这个接口怎么调",
    "呵呵，你们可真行，改了三版还是这样",
    "算了，我自己写吧",
    "行，这次改得不错，谢了",
]


def 演示() -> int:
    引擎 = 取引擎()
    for i, 文本 in enumerate(演示输入, 1):
        结果 = 引擎.观察(文本)
        宏观 = 结果["状态"]["网络层"]["宏观"]
        余 = 结果["状态"]["余温"]
        print("─" * 58)
        print("第 %d 轮  用户：%s" % (i, 文本))
        print("  感知：%s（强度 %.2f，置信度 %.2f）"
              % (结果["感知"]["主导情绪"], 结果["感知"]["强度"], 结果["感知"]["置信度"]))
        print("  宏观：%-4s 效价 %+.2f 唤醒 %.2f —— %s"
              % (宏观["标签"], 宏观["效价"], 宏观["唤醒"], 宏观["说明"]))
        print(("  余温：%s %.2f" % (余["主导"], 余["强度"])) if 余["主导"] else "  余温：—")
    注入后 = 注入({"model": "x", "messages": [{"role": "user", "content": 演示输入[-1]}]},
                  结果["情境段"])
    print("─" * 58)
    if 余["主导"] == "委屈":
        print("注意最后一行：第四轮已经道谢，委屈却还在 %.2f。" % 余["强度"])
    else:
        print("注意最后一行：第四轮已经道谢，上次那件事的残留（%s）仍在。" % (余["主导"] or "无"))
    print("怒的半衰期 20 分钟，委屈 5 天——同一件事，两条曲线，这就是「气消了但没过去」。")
    print("─" * 58)
    print("注入 system 后，上游收到的 messages 条数：%d；system 段 %d 字符"
          % (len(注入后["messages"]), len(注入后["messages"][0]["content"])))
    print("结论：同一个模型，有没有这一层，读到的情境完全不同。")
    return 0


def 试运行(文本: str) -> int:
    体 = {"model": "your-model", "messages": [
        {"role": "system", "content": "你是一个客服。"},
        {"role": "user", "content": 文本}]}
    结果 = 取引擎().观察(文本)
    后 = 注入(体, 结果["情境段"])
    print(json.dumps({"改写前": 体, "改写后": 后}, ensure_ascii=False, indent=2))
    return 0


def main() -> int:
    解析 = argparse.ArgumentParser(description="情感矩阵 · OpenAI 兼容网关")
    解析.add_argument("--host", default="127.0.0.1")
    解析.add_argument("--port", type=int, default=8787)
    解析.add_argument("--demo", action="store_true", help="离线演示三轮，不联网")
    解析.add_argument("--dry-run", metavar="文本", help="打印改写前后的请求体，不联网")
    参数 = 解析.parse_args()

    if 参数.demo:
        return 演示()
    if 参数.dry_run:
        return 试运行(参数.dry_run)

    服务 = ThreadingHTTPServer((参数.host, 参数.port), 网关)
    print("情感矩阵网关已启动：http://%s:%d/v1" % (参数.host, 参数.port))
    print("上游：%s" % 上游)
    print("把客户端的 base_url 指过来即可；--demo 可先离线看效果。")
    try:
        服务.serve_forever()
    except KeyboardInterrupt:
        print("\n已停止")
    return 0


if __name__ == "__main__":
    sys.exit(main())
