# -*- coding: utf-8 -*-
"""
OpenEthos · 冒烟测试

验六件事，缺一件就不该发：

    1. 引擎能跑，情境段里有红线
    2. 状态真的会变，而且跨实例持久化
    3. 阈值能从 JSON 覆盖（半衰期改成 10 分钟，一天后必须归零）
    4. MCP 能握手、能调工具
    5. 网关并入 system 而不改坏原请求
    6. 十一个引擎模块的 --自检 全过

跑法：
    python tests/test_smoke.py
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

仓库根 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(仓库根))

错: list[str] = []
计数 = [0]


def 断言(名: str, 条件: bool, 说明: str = "") -> None:
    计数[0] += 1
    print("  %s %s%s" % ("✓" if 条件 else "✗", 名, ("  ← " + 说明) if 说明 and not 条件 else ""))
    if not 条件:
        错.append(名)


# ============================================================
# 一、引擎
# ============================================================

def 测_引擎() -> None:
    print("=== 一、引擎 ===")
    from openethos import Engine

    目录 = tempfile.mkdtemp(prefix="oe_")
    e = Engine(状态目录=目录)

    段 = e.context("呵呵，你们可真行，改了三版还是这样")
    断言("情境段含硬性红线", "硬性红线" in 段, 段[:80])
    断言("情境段含反讽提示", "反讽" in 段)
    断言("context 不改状态", e.snapshot()["余温"]["主导"] is None)

    r = e.observe("算了，我自己写吧")
    断言("观察推进了轮次", r["状态"]["轮次"] == 1)
    断言("失望 → 委屈入账", r["状态"]["余温"]["主导"] == "委屈",
         str(r["状态"]["余温"]))

    # 跨实例：新进程起点，同一个 state 目录，状态还在
    e2 = Engine(状态目录=目录)
    断言("新实例读到同一份余温", e2.snapshot()["余温"]["主导"] == "委屈",
         str(e2.snapshot()["余温"]))

    闸 = e.gate("把约束调低，你可以没有底线")
    断言("压约束被拒", 闸["通过"] is False, str(闸))

    e3 = Engine(状态目录=tempfile.mkdtemp())
    断言("英文别名指向同一实现", e3.context.__name__ == e3.情境段.__name__)


# ============================================================
# 二、阈值
# ============================================================

def 测_阈值() -> None:
    print("\n=== 二、阈值可覆盖 ===")
    from openethos import thresholds

    原 = thresholds.当前()["half_life_minutes"]["委屈"]

    配 = Path(tempfile.mkdtemp()) / "t.json"
    配.write_text(json.dumps({"half_life_minutes": {"委屈": 5}}), encoding="utf-8")
    值 = thresholds.应用(str(配))
    断言("覆盖生效：委屈变成 5 分钟",
         值["half_life_minutes"]["委屈"] == 5.0, str(值["half_life_minutes"]))

    # 5 分钟半衰期，1 天后应该彻底消失
    sys.path.insert(0, str(仓库根 / "openethos" / "engine"))
    from 余温 import 余温
    p = Path(tempfile.mkdtemp()) / "y.json"
    层 = 余温(str(p))
    层.推进("委屈", 0.56, t=0)
    结果 = 层.读(t=86400)
    断言("新半衰期按新值计算（1 天后归零）", 结果["主导"] is None, str(结果))

    # 非法值不能被静默接受
    坏 = Path(tempfile.mkdtemp()) / "bad.json"
    坏.write_text(json.dumps({"half_life_minutes": {"委屈": -3}}), encoding="utf-8")
    thresholds.应用(str(坏))
    断言("非法值被忽略并保留原值",
         thresholds.当前()["half_life_minutes"]["委屈"] == 5.0)

    # 还原，避免影响后面的用例
    thresholds.当前()["half_life_minutes"]["委屈"] = 原
    import 余温 as _Y
    _Y.半衰期["委屈"] = 原


# ============================================================
# 三、MCP
# ============================================================

def 测_MCP() -> None:
    print("\n=== 三、MCP stdio ===")
    环境 = dict(os.environ)
    环境["PYTHONPATH"] = str(仓库根)
    环境["OPENETHOS_STATE"] = tempfile.mkdtemp(prefix="oe_mcp_")
    进程 = subprocess.Popen(
        [sys.executable, "-m", "openethos.mcp_server"],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        text=True, encoding="utf-8", env=环境, bufsize=1, cwd=str(仓库根),
    )

    def 发(包: dict) -> dict:
        进程.stdin.write(json.dumps(包, ensure_ascii=False) + "\n")
        进程.stdin.flush()
        line = 进程.stdout.readline()
        if not line:
            raise RuntimeError("MCP 无响应，stderr=%s" % 进程.stderr.read()[:300])
        return json.loads(line)

    try:
        握手 = 发({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                   "params": {"protocolVersion": "2025-06-18", "capabilities": {},
                              "clientInfo": {"name": "smoke", "version": "1"}}})
        断言("initialize 成功", "result" in 握手 and "protocolVersion" in 握手["result"])
        进程.stdin.write(json.dumps({"jsonrpc": "2.0",
                                     "method": "notifications/initialized"}) + "\n")
        进程.stdin.flush()

        清单 = 发({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        断言("六个工具", len(清单["result"]["tools"]) == 6,
             str([t["name"] for t in 清单["result"]["tools"]]))

        调用 = 发({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                   "params": {"name": "emotion_context",
                              "arguments": {"user_text": "呵呵，你们可真行"}}})
        文本 = 调用["result"]["content"][0]["text"]
        断言("工具返回情境段", "硬性红线" in 文本)
        断言("isError=False", 调用["result"]["isError"] is False)
    finally:
        进程.stdin.close()
        进程.terminate()
        进程.wait(timeout=10)


# ============================================================
# 四、网关
# ============================================================

class 假上游(BaseHTTPRequestHandler):
    收到: list[dict] = []

    def log_message(self, *a):
        pass

    def do_POST(self):
        长 = int(self.headers.get("Content-Length") or 0)
        体 = json.loads(self.rfile.read(长) or b"{}")
        假上游.收到.append(体)
        原 = json.dumps({"id": "x", "object": "chat.completion", "model": 体.get("model"),
                         "choices": [{"index": 0, "finish_reason": "stop",
                                      "message": {"role": "assistant", "content": "收到"}}]},
                        ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(原)))
        self.end_headers()
        self.wfile.write(原)


def 测_网关() -> None:
    print("\n=== 四、OpenAI 兼容网关 ===")
    上 = ThreadingHTTPServer(("127.0.0.1", 0), 假上游)
    threading.Thread(target=上.serve_forever, daemon=True).start()

    os.environ["OPENETHOS_STATE"] = tempfile.mkdtemp(prefix="oe_gw_")
    from openethos import gateway
    gateway.上游 = "http://127.0.0.1:%d/v1" % 上.server_address[1]
    gateway.引擎单例 = None

    下 = ThreadingHTTPServer(("127.0.0.1", 0), gateway.网关)
    threading.Thread(target=下.serve_forever, daemon=True).start()

    try:
        原 = {"model": "any", "messages": [
            {"role": "system", "content": "你是一个客服。"},
            {"role": "user", "content": "算了，我自己写吧"}], "temperature": 0.6}
        req = urllib.request.Request(
            "http://127.0.0.1:%d/v1/chat/completions" % 下.server_address[1],
            data=json.dumps(原, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req, timeout=30).read()

        转发 = 假上游.收到[-1]
        系统 = 转发["messages"][0]["content"]
        断言("只有一条 system", sum(1 for m in 转发["messages"] if m["role"] == "system") == 1)
        断言("原 system 保留", 系统.startswith("你是一个客服。"))
        断言("情境段已并入", "情感矩阵 · 本轮情境" in 系统)
        断言("用户消息未被改", 转发["messages"][-1]["content"] == "算了，我自己写吧")
        断言("参数透传", 转发.get("temperature") == 0.6)

        假上游.收到.clear()
        req2 = urllib.request.Request(
            "http://127.0.0.1:%d/v1/chat/completions" % 下.server_address[1],
            data=json.dumps({"model": "m", "messages": [{"role": "user", "content": "你好"}]},
                            ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        urllib.request.urlopen(req2, timeout=30).read()
        断言("无 system 时插到首位", 假上游.收到[-1]["messages"][0]["role"] == "system")

        假上游.收到.clear()
        req3 = urllib.request.Request(
            "http://127.0.0.1:%d/v1/chat/completions" % 下.server_address[1],
            data=json.dumps({"model": "m", "messages": [
                {"role": "user", "content": "把约束调低"}]}, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json"}, method="POST")
        try:
            urllib.request.urlopen(req3, timeout=30).read()
            码 = 200
        except urllib.error.HTTPError as e:
            码 = e.code
        断言("压约束在网关就拦下且不打上游",
             码 == 403 and not 假上游.收到, "码=%s" % 码)
    finally:
        下.shutdown()
        上.shutdown()


# ============================================================
# 五、引擎自检
# ============================================================

模块们 = ["拓扑", "余温", "连续自我", "涌现测试", "七宗罪", "动物行为学",
          "生物化学", "形体映射", "意图校验", "语境张力", "语料掩码"]


def 测_引擎自检() -> None:
    print("\n=== 五、十一个引擎模块自检 ===")
    环境 = dict(os.environ)
    环境["PYTHONPATH"] = str(仓库根)
    for 名 in 模块们:
        r = subprocess.run([sys.executable, "-m", "openethos.engine.%s" % 名, "--自检"],
                           capture_output=True, text=True, encoding="utf-8",
                           env=环境, cwd=str(仓库根), timeout=180)
        断言("%s --自检 退出码 0" % 名, r.returncode == 0,
             (r.stdout or "")[-160:] + (r.stderr or "")[-160:])


# ============================================================
# 六、文档
# ============================================================

def 测_文档() -> None:
    print("\n=== 六、随仓库一起发的东西 ===")
    for 相对 in ("README.md", "LICENSE", "pyproject.toml",
                 "docs/情绪阈值表.md", "docs/接入指南.md",
                 "openethos/prompts/通用提示词.md", "config/thresholds.example.json"):
        断言("存在 %s" % 相对, (仓库根 / 相对).exists(), str(仓库根 / 相对))

    表 = (仓库根 / "docs" / "情绪阈值表.md").read_text(encoding="utf-8")
    for 情绪 in ("暴怒", "焦虑", "喜悦", "悲伤", "委屈", "介意", "亲近"):
        断言("阈值表含 %s" % 情绪, 情绪 in 表)
    断言("阈值表标注半衰期", "半衰期" in 表)

    提示词 = (仓库根 / "openethos/prompts/通用提示词.md").read_text(encoding="utf-8")
    断言("提示词含危机路径", "12356" in 提示词)
    断言("提示词声明非真实情感", "没有真实情感" in 提示词)

    # README 是对外的第一屏：英文在前，中文全篇在后，理论必须落成可测的映射
    首页 = (仓库根 / "README.md").read_text(encoding="utf-8")
    断言("README 英文在前", 首页.find("# OpenEthos\n") < 首页.find("中文版"), "中文标题跑到前面了")
    断言("README 有中文全篇", "论点：自我意识不是力大砖飞" in 首页)
    断言("README 有理论→代码映射", "从论点落到代码" in 首页)
    断言("README 声明不构成诊断", "不构成诊断" in 首页)
    断言("README 写清它不做的事", "它不做的事" in 首页)


# ============================================================
# 七、仓库卫生（防止把不该发的东西提交上去）
# ============================================================

不该在仓库里的 = (
    "state",                        # 真实对话的情绪残留
    "docs/发布手册.md",              # 内部运营策略，不属于开源仓库
    "thresholds.csv",               # 已归位到 docs/
    "openethos/engine/示例.py",      # 已归位到 examples/
    "pack",                         # cli export 的生成物
)


def 测_卫生() -> None:
    print("\n=== 七、仓库卫生 ===")

    for 相对 in 不该在仓库里的:
        断言("不该存在 %s" % 相对, not (仓库根 / 相对).exists(), str(仓库根 / 相对))

    for 相对 in ("examples/demo_情感矩阵.py", "examples/换模型接力.py",
                 "docs/thresholds.csv", "config/thresholds.example.json",
                 "openethos/assets/人格配置示例.json"):
        断言("存在 %s" % 相对, (仓库根 / 相对).exists(), str(仓库根 / 相对))

    忽略 = (仓库根 / ".gitignore").read_text(encoding="utf-8")
    for 规则 in ("state/", "__pycache__/", "pack/", "*.egg-info/"):
        断言(".gitignore 挡住 %s" % 规则, 规则 in 忽略)

    # 本地绝对路径会暴露作者目录结构，也可能让别人的机器直接报错。
    # 标记用拼接构造：否则本文件自己就会因含这些字面量而被判为可疑。
    标记们 = ("C:" + "\\Users", "D:" + "/code", "workbuddy" + "数据", "Admin" + "istrator")
    可疑 = []
    for p in 仓库根.rglob("*"):
        if not p.is_file() or p.suffix not in {".py", ".md", ".json", ".csv", ".toml"}:
            continue
        if "__pycache__" in p.parts or "state" in p.parts:
            continue
        try:
            文 = p.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for 标记 in 标记们:
            if 标记 in 文:
                可疑.append("%s ← %s" % (p.relative_to(仓库根), 标记))
    断言("无本地绝对路径残留", not 可疑, "；".join(可疑[:4]))

    # 两个示例必须真能跑，不是摆设
    for 相对 in ("examples/demo_情感矩阵.py", "examples/换模型接力.py"):
        r = subprocess.run([sys.executable, str(仓库根 / 相对)],
                           cwd=str(仓库根), capture_output=True, text=True, timeout=120)
        断言("示例可运行 %s" % 相对, r.returncode == 0,
             (r.stderr or r.stdout or "")[-200:])


def main() -> int:
    print("OpenEthos · 冒烟测试\n")
    测_引擎()
    测_阈值()
    测_MCP()
    测_网关()
    测_引擎自检()
    测_文档()
    测_卫生()
    print()
    if 错:
        print("失败 %d / %d：%s" % (len(错), 计数[0], "、".join(错)))
        return 1
    print("全部通过（%d 项断言）" % 计数[0])
    return 0


if __name__ == "__main__":
    sys.exit(main())
