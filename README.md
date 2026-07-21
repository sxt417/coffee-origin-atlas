# Coffee Origin Atlas

一个数据驱动的精品咖啡信息卡生成工具。输入咖啡名称、产地、处理法、品种、海拔、风味、烘焙信息和冲煮方式，即可用固定设计系统生成中英文 4:3 高清 PNG 卡片。

> 适合豆单设计、咖啡包装信息视觉、产品详情页和个人咖啡收藏卡。地图仅用于咖啡产地信息展示。

## Preview

| 中文 · 手冲 | English · Espresso |
| --- | --- |
| ![耶加雪菲中文手冲示意卡](docs/images/yirgacheffe-demo-zh.png) | ![Boquete English espresso demo card](docs/images/boquete-demo-en.png) |

示意图使用演示数据，重点展示双语排版、产区点阵高亮、风味信息和冲煮图标。

## Features

- 固定 4:3 编辑设计系统，导出尺寸为 1600 × 1200 px
- 支持中文与英文内容排版
- 内置 14 个咖啡产地、21 个产区的本地 GeoJSON 资产
- 用共享点阵展示产地轮廓与产区高亮
- 支持手冲与意式冲煮图标
- 内置字体、布局 Token、输入 Schema 和资产校验脚本
- 确定性渲染：相同输入可重复得到一致结果

## Quick start

需要 Python 3 和 [Pillow](https://pillow.readthedocs.io/)。

```bash
python3 -m pip install Pillow
python3 scripts/validate_layout.py
python3 scripts/render_bean_card.py \
  --input examples/yirgacheffe-demo-zh.json \
  --output card.png
```

渲染英文示例：

```bash
python3 scripts/render_bean_card.py \
  --input examples/boquete-demo-en.json \
  --output card-en.png
```

## Input schema

每份输入 JSON 包含 12 个字段：

```json
{
  "coffee_name": "YIRGACHEFFE DEMO LOT",
  "country": "Ethiopia",
  "region": "Yirgacheffe",
  "producer": "示例合作社",
  "variety": "原生种",
  "process": "Washed",
  "altitude": "1,900–2,100 masl",
  "flavor_notes": ["茉莉", "柠檬", "白桃", "蜂蜜"],
  "roast_date": "2026-07-20",
  "roast_level": "Light Roast",
  "brew_type": "Pour Over",
  "output_language": "Chinese"
}
```

完整空白模板见 [`assets/schema/template_schema.json`](assets/schema/template_schema.json)。`output_language` 仅支持 `English` 或 `Chinese`；`flavor_notes` 支持 1–5 项。

## Project structure

```text
coffee-origin-atlas/
├── assets/       # 地图、字体、图标、布局与数据索引
├── examples/     # 可直接渲染的中英文示例输入
├── references/   # 设计、地理与本地化规范
├── scripts/      # 渲染、资产解析与校验脚本
├── agents/       # Codex / Agent 配置
└── SKILL.md      # Coffee Origin Atlas 工作流规范
```

## Validation

修改布局、Schema、字体、图标或地图资产后，请先运行：

```bash
python3 scripts/validate_layout.py
python3 scripts/validate_map_assets.py
```

两个示例输入文件也可以作为最小烟雾测试，用于确认中英文渲染链路正常。

## Design principles

- 只通过数据改变内容，不随输入重排固定模板
- 保持暖白背景、黑色正文、灰色辅助标签和完整分隔线
- 产地与产区共用同一点阵，高亮仅改变既有点的颜色
- 避免阴影、渐变、装饰插画和随机地图轮廓

## Notes

- 演示输入中的名称与生产者信息仅用于界面展示，不代表真实批次。
- 地图数据用于咖啡产地故事表达；部分产区使用稳定的行政区域代理轮廓。
- 使用或再分发仓库中的字体与地图资产前，请确认对应许可满足你的发布场景。
