---
name: coffee-origin-atlas
description: 将咖啡豆名称、产地、处理法、品种、海拔、风味、烘焙信息和冲煮方式整理为固定设计系统的中英文 4:3 精品咖啡豆信息卡，并通过输入 Schema、Layout Token、本地 GeoJSON 和确定性渲染器导出高分辨率 PNG。用于制作中文或英文咖啡豆卡、烘焙商豆单卡、咖啡包装信息视觉和产区点阵地图卡；支持中文版内容值使用方正兰亭黑、英文辅助标签保持 Google Sans Code、固定模块比例、产区高亮、中国地图包含台湾校验、冲煮图标和导出质检。
---

# Coffee Origin Atlas

把任务视为“数据驱动的精品咖啡卡系统”，不要视为可自由发挥的 AI 海报。

## 执行流程

1. 读取 `assets/schema/template_schema.json`，把用户资料整理成字段完全一致的输入 JSON：`coffee_name`、`country`、`region`、`producer`、`variety`、`process`、`altitude`、`flavor_notes`、`roast_date`、`roast_level`、`brew_type`、`output_language`。`output_language` 只允许 `English` 或 `Chinese`。
2. 一次性询问用户尚未提供的字段。若用户希望直接生成，先从烘焙商、庄园/生产者官网或可信精品咖啡数据库补全，并标注推断或仍未知的字段；不要编造。
3. 读取 [references/localization.md](references/localization.md)。英文版使用英文内容；中文版只把内容值转换为中文，所有小字辅助标签继续使用英文。保留专有名词的可靠中文名或官方拼写；把处理法、烘焙度和冲煮方式规范化。
4. 把风味词限制为最多 5 个，每行一个，按用户给出的强度排序；没有强度依据时保留输入顺序。
5. 读取 [references/design-system.md](references/design-system.md) 与 `assets/layout/bean_card_layout.json`，严格使用固定坐标、分隔线、模块比例、字号和溢出规则；禁止在渲染代码中另建一套布局常量。
6. 读取 [references/geography.md](references/geography.md)，只渲染国家和精品咖啡主要产区两个层级。运行 `scripts/resolve_map_assets.py --country <country> --region <region>`，通过 `assets/data/coffee_regions.json` 解析本地 GeoJSON；禁止绕过索引临时找图。
7. 读取 `assets/icons/icon_manifest.json`：手冲使用用户提供的 `pour_over.svg/png`，意式使用用户提供的 `espresso.svg/png`，统一放置在 `header.brew_icon`。禁止临时绘制替代图标。
8. 将规范化输入保存为 JSON，运行 `python3 scripts/render_bean_card.py --input <input.json> --output <card.png>`。渲染器必须依次消费输入 Schema、地图索引和布局 Token；不要用图像生成模型重画模板。
9. 以 1000×750 逻辑画布渲染，并按布局中的 `export.scale=1.6` 导出 1600×1200 PNG；按质量清单复核。

修改布局、Schema、字体或图标资产后，先运行 `python3 scripts/validate_layout.py`。验证失败时不要继续渲染。

## 输出约束

- 只改变数据内容，不重新设计、不改变区块、间距或颜色。
- 固定模板的全部分隔线必须完整保留，尤其是信息网格内部 `Producer/Process → Variety/Flavor Notes` 与 `Variety → Altitude` 两条横线；不得因内容长度、语言或地图状态隐藏、删除或移动。
- 背景固定为 `#F7F4ED`；正文固定为 `#111111`；标签固定为 `#8C8C8C`。
- 全部信息文字左对齐。地图国家名与产区名只按布局 Token 在指定位置居中，不得自行移动。
- 地图国家名与产区名必须作为一个整体按真实字形底边对齐到 Altitude 区域参考线 `y=590`，组内间距固定为 12 px；中英文共用该底线，不得分别使用独立 Y 坐标。
- 标题和每个信息单元格的文字块必须在各自区域内上下居中并左对齐；多行内容按整块高度居中。五个竖排辅助标签也必须在对应单元格内上下居中。
- 除页脚外，英文版内容与所有英文辅助标签使用 Google Sans Code。中文版的标题、字段值和地图国家/产区名使用方正兰亭黑体；信息区辅助标签仍使用 Google Sans Code。中文版页脚烘焙日期显示 `烘焙日期 · YYYY.MM.DD`，英文版显示 `ROAST DATE · YYYY.MM.DD`。中英文页脚的烘焙日期与烘焙深浅统一使用用户提供的 `FZLTCXHJW.TTF`（方正兰亭黑 Ultra Light）。只使用并打包 `assets/fonts/font_manifest.json` 登记的四个中文字体资产：300=Ultra Light、400=Regular、500–600=Medium、700–800=Bold；不得加入未被调用的其他字重。
- 英文信息内容固定保持 20 px、400。中文版 Producer、Process、Variety、Flavor Notes 放大为 24 px、600；Altitude 使用 20 px、600 以容纳长数字。页脚两个字段必须使用真实方正兰亭黑 Ultra Light 300，英文页脚字号 20 px，中文页脚字号 24 px，分别与对应版本上方内容字号一致。
- 海拔范围必须规范化为 en dash（例如 `1,600–1,800 masl`）。若中文版方正兰亭黑缺少 U+2013，只允许该横杆使用 Google Sans Code Regular 字形回退；禁止出现空白横杆。
- 烘焙日期与烘焙度必须按真实字形包围盒在 `y=630–700` 的页脚区域内上下居中，视觉中心固定为 `y=665`；不得使用固定基线造成偏下。
- 禁止阴影、渐变、插画、咖啡豆装饰、额外图形、写实地图和随机轮廓。
- 地图不得超过“国家 → 产区”两级，不显示城市、山脉、庄园等更深层级。

## 地图资产处理

先查 `assets/data/coffee_regions.json`。首批资产固定支持 14 个国家、21 个产区；每个索引项包含标准名称、别名、国家图、产区图和边界类型。若登记文件不存在，停止地图渲染并修复资产；不要生成近似边界。新增 GeoJSON 必须在 `assets/data/map_sources.json` 记录来源 URL、许可和获取日期，然后再更新索引。

涉及中国时执行硬性规则：任何中国地图都必须包含台湾轮廓，不得裁掉或遗漏。若咖啡产区为台湾，把规范化字段写为 `country: "China"`、`region: "Taiwan"`；国家层显示中国完整地图，产区层高亮台湾，并将台湾作为中国的省级区域处理，不把 Taiwan 建为独立国家索引。地图资产更新后必须运行 `python3 scripts/validate_map_assets.py`，校验失败时禁止渲染。

固定共享点阵算法：从布局 Token 读取参数，只生成一次国家点阵。国家与产区点必须共用同一坐标、半径 1 px 和间距 5 px。每个国家点代表一个 5 px 网格单元；只要产区几何与该单元相交，就把这个既有国家点从 `#999999` 改为 `#333333`。产区层禁止独立生成点、偏移网格相位、在国家点之间插点或放大点径；小产区位于多个点之间时，把它沾染的所有国家网格单元对应点改为黑色。不画地图边框或渐变；国家与产区标签由独立文本 Token 渲染。

`boundary_kind` 为 `administrative-proxy` 或 `composite-administrative-proxy` 时，把几何视为稳定的地图表达代理，不声称它是官方咖啡产区边界。若用户要求地理严谨说明，明确披露对应行政单元；例如 Gayo 使用 Aceh Tengah、Bener Meriah 与 Gayo Lues 的组合，Haraz 使用 Manakhah 代理。

## 质量检查

- 确认逻辑画布为 1000×750，最终输出为 1600×1200 PNG、暖白背景。
- 确认五个区域完整：标题、信息网格、产地地图、烘焙页脚、冲煮图标。
- 确认布局 Token 登记的全部分隔线均已渲染；信息网格内部两条横线必须可见，缺失即判定失败。
- 确认 12 个字段均存在，且 `output_language` 为 `English` 或 `Chinese`。
- 确认左对齐、字号层级、换行和最多 5 个风味词符合规范。
- 确认标题、五个信息内容块和五个竖排标签都在各自固定区域内上下居中；任何内容不得沿用固定顶部坐标造成偏上或压线。
- 确认英文信息字号与字重未变；中文版主要信息内容已放大加粗，海拔未溢出；中英文页脚的烘焙日期和烘焙深浅均使用用户指定的 Ultra Light 300，英文为 20 px、中文为 24 px，且没有回退或伪细体。
- 确认烘焙日期和烘焙度的真实字形中心都落在页脚区域中心 `y=665`，中英文均不得偏上或偏下。
- 中文版确认内容值使用中文和方正兰亭黑；`Producer / Process / Variety / Flavor Notes / Altitude` 等信息区辅助标签保持英文和 Google Sans Code。例如标签显示 `Process`，字段值显示 `水洗`。页脚烘焙日期必须显示 `烘焙日期 · YYYY.MM.DD`，并使用用户指定的方正兰亭黑 Ultra Light。
- 确认标题区域宽 500 px、字号 52 px、最多两行；溢出时最多只缩小 5% 一次，仍超出则报错，不改变布局。
- 确认地图真实、点阵一致、层级正确，并与国家/产区标签相符；产区高亮点必须是国家点集的子集，坐标与点径完全相同，不得出现脱离国家网格的独立黑点。
- 确认地图国家名与产区名组成的文字组底边精确落在 Altitude 参考线 `y=590`；中文版与英文版必须一致。
- 确认国家名与产区名间距为 12 px；海拔范围中的 en dash 在中英文版本均清晰可见。
- 中国地图必须包含台湾；台湾咖啡在英文版显示 `CHINA → Taiwan`，在中文版显示 `中国 → 台湾`，并以中国省级区域高亮。
- 确认冲煮图标来自本地资产且状态正确。
- 确认没有任何禁用视觉效果。
