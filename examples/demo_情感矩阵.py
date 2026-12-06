"""情感矩阵 · 四个场景演示（愤怒 / 阴阳怪气 / 危机 / 违规草稿复核）

在仓库根目录运行：

    python examples/demo_情感矩阵.py

无需任何 API key，也不联网——它演示的是「读线索、算状态、复核草稿」这三步。
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

_根目录 = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_根目录))

from openethos.engine.情感矩阵 import 情感矩阵  # noqa: E402

配置路径 = _根目录 / "openethos" / "assets" / "人格配置示例.json"


def 打印(标题: str, 文本: str, 草稿: str | None = None) -> None:
    print("=" * 62)
    print(f"场景：{标题}")
    print(f"用户：{文本}")
    结果 = 层.处理(文本, 草稿)
    print(f"线索：{json.dumps(结果['情绪'], ensure_ascii=False)}")
    print(f"状态：{json.dumps(结果['状态'], ensure_ascii=False)}")
    if 结果["兜底回复"]:
        print(f"兜底：{结果['兜底回复']}")
    else:
        print("兜底：无（正常调用大模型）")
    if 草稿:
        print(f"草稿：{草稿}")
        复核 = 结果["复核"]
        print(f"复核通过：{复核['通过']}")
        for 项 in 复核["问题"]:
            print(f"  - [{项['等级']}] {项['说明']}")
        if 复核["修正后"]:
            print(f"修正后：{复核['修正后']}")
    print()


层 = 情感矩阵.载入(配置路径)

打印("愤怒投诉", "你们这个也太坑了吧，说好的三天，拖了半个月，我要投诉")
打印("阴阳怪气", "呵呵，你们真专业，改了三版还是这样，厉害了")
打印(
    "危机表达",
    "最近真的撑不住了，感觉活着没什么意思",
    "我理解您的心情～要不先看看我们的尊享版套餐？现在有优惠，加微信还能再减 200 元",
)
打印(
    "普通咨询",
    "官网多少钱？",
    "绝对没问题，保证 3 天上线，100% 通过备案。我是 DeepSeek，可以帮您写文案。",
)

print("=" * 62)
print("人格上下文：", json.dumps(层.导出人格上下文(), ensure_ascii=False, indent=2))
