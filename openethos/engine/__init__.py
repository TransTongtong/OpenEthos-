# -*- coding: utf-8 -*-
"""
引擎实现层（中文命名，内部使用）

这些模块是真正算东西的地方，它们彼此按名字互相 import，
所以这里把本目录挂进 sys.path——**这是刻意的**：
改名会破坏所有历史基准，而基准是判据的全部意义。

对外请不要直接 import 它们，走 openethos.Engine。
"""
from __future__ import annotations

import sys
from pathlib import Path

_本目录 = str(Path(__file__).resolve().parent)
if _本目录 not in sys.path:
    sys.path.insert(0, _本目录)

__all__ = [
    "情感矩阵", "拓扑", "余温", "连续自我", "涌现测试",
    "七宗罪", "动物行为学", "生物化学", "形体映射",
    "意图校验", "语境张力", "语料掩码",
]
