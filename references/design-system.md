# 固定设计系统

## 画布与区域

- 逻辑画布：1000 × 750 px，4:3；导出倍率 1.6，最终 PNG 为 1600 × 1200 px。
- 背景：暖白 `#F7F4ED`。
- 五个区域：Header、Coffee Information Grid、Origin Map、Roast Information Footer、Brewing Method Icon。
- 坐标、分隔线、字号、区域尺寸与导出倍率只以 `assets/layout/bean_card_layout.json` 为准；不得重排或在渲染器中复制另一套常量。
- 信息网格内部两条横向分隔线属于固定模板：`y=373, x=50–650` 分隔 Producer/Process 与 Variety/Flavor Notes，`y=493, x=50–350` 分隔 Variety 与 Altitude。两条线不得缺失、缩短、延长、移动或随内容隐藏。

## 字体与排版

- 固定字体：`assets/fonts/GoogleSansCode-Regular.ttf` 与 `assets/fonts/GoogleSansCode-Bold.ttf`；授权见同目录 `OFL.txt`。
- 中文内容仅打包下列四个实际使用的方正兰亭黑字体；源文件名、Skill 内文件名和校验摘要以 `assets/fonts/font_manifest.json` 为准：

  | 布局字重 | 字体角色 | 用户源文件 | Skill 内资产 |
  |---|---|---|---|
  | 300 | Ultra Light（页脚专用） | `FZLTCXHJW.TTF` | `FZLantingHei-UltraLight.ttf` |
  | 400 | Regular | `FZLTHJW.TTF` | `FZLantingHei-Regular.ttf` |
  | 500–600 | Medium / Demi Bold | `FZLTZHJW.TTF` | `FZLantingHei-Medium.ttf` |
  | 700–800 | Bold | `FZLTCHJW.TTF` | `FZLantingHei-Bold.ttf` |

- 不复制未被布局和渲染器调用的其他方正兰亭字体文件。
- 中文内容不得回退到其他字体；方正兰亭黑资产缺失或不可加载时停止渲染并报错。
- 英文版信息内容固定为 20 px、400，不随中文版变化。中文版 Producer、Process、Variety 与 Flavor Notes 内容使用 24 px、600；Altitude 为容纳长数字固定使用 20 px、600。
- 中英文版本的烘焙日期整行与烘焙深浅统一使用用户提供的 `FZLTCXHJW.TTF`（方正兰亭黑 Ultra Light，布局字重 300）。英文页脚字号为 20 px，与英文信息内容一致；中文页脚字号为 24 px，与中文主要信息内容一致。禁止回退到 Google Sans Code，也禁止用描边、透明度或几何变形伪造细体。
- 页脚区域固定为 `y=630–700`。烘焙日期与烘焙度都必须按真实字形包围盒在各自页脚单元格内上下居中，视觉中心为 `y=665`；不得使用固定文字基线。烘焙日期保持左对齐，烘焙度保持水平居中。
- 咖啡名：区域宽 500 px，Google Sans Code Bold 52 px，固定行高 65 px，最多两行。
- 信息标签：竖排，`#8C8C8C`。
- 信息内容：`#111111`，左对齐。
- 信息文字左对齐；地图国家名和产区名只在布局指定坐标居中。
- 地图国家名与产区名必须作为一个文字组排版：组内水平居中、间距固定为 12 px，整个文字组按真实字形包围盒底对齐到 `y=590`，与 Altitude 区域的蓝色参考线一致。中英文共用同一底线；禁止分别设置两个独立 Y 坐标。
- 标题及每个信息单元格中的内容块必须相对各自固定区域上下居中，并保持固定左起点左对齐；多行文字应作为一个整体计算高度后居中，不得逐行分别居中。
- Producer、Process、Variety、Flavor Notes、Altitude 的竖排辅助标签也必须在各自单元格内上下居中。
- 中文版只切换内容字体与内容文字；英文辅助标签的位置、语言、字号和字体不得改变。

## 字段呈现

- 标题：`coffee_name`，优先断成两行。
- 信息网格：Producer、Process、Variety、Altitude、Flavor Notes。
- 海拔格式：`1,850–2,000 masl`；统一使用 en dash。
- 方正兰亭黑中文内容字重不包含 U+2013 en dash 时，仅该字符使用 Google Sans Code Regular 回退绘制；数字、逗号和 `masl` 仍保持中文版信息字体。禁止把 en dash 删除、留空或改成普通空格。
- 风味：最多 5 个，一行一个；按强度排序，无强度信息时保持输入顺序。
- 烘焙日期：英文版显示 `ROAST DATE · YYYY.MM.DD`；中文版显示 `烘焙日期 · YYYY.MM.DD`。
- 烘焙度：`LIGHT ROAST`、`MEDIUM ROAST` 或 `DARK ROAST`。
- 冲煮：只允许 Pour Over 或 Espresso，并使用对应本地图标。

## 禁止项

禁止阴影、渐变、插画、咖啡豆装饰、额外装饰元素、额外色彩、写实/卫星地图、地图边框，以及对模板分隔线、间距或模块结构的修改。任何固定分隔线缺失都视为渲染失败。

## 渲染链路

严格执行：`template_schema.json → 规范化输入 JSON → coffee_regions.json → bean_card_layout.json → render_bean_card.py → PNG`。

文字超出区域时只允许按 `text_rules` 缩小 5% 一次；仍然超出就报告字段错误。禁止增加行数、扩高模块、挤压地图或移动分隔线。
