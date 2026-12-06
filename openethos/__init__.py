# -*- coding: utf-8 -*-
"""
OpenEthos · 情感矩阵

给任何大模型加一层可检验的情感与人格层。
同一份实现，五种宿主：原生技能 / MCP / OpenAI 兼容网关 / 提示词包 / 命令行。

三十秒：
    from openethos import Engine
    e = Engine()
    e.context("呵呵，你们可真行，改了三版还是这样")   # 塞进 system prompt
    e.observe("算了，我自己写吧")                     # 推进一轮
    e.snapshot()["余温"]                             # {'主导': '委屈', '强度': 0.564}
"""
from __future__ import annotations

__version__ = "2.0.0"

from .core import Engine, 引擎  # noqa: E402
from . import thresholds        # noqa: E402

__all__ = ["Engine", "引擎", "thresholds", "__version__"]
