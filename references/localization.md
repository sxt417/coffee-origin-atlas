# 中英文输出规范

## 模式选择

- 英文版：设置 `output_language: "English"`，全部内容使用英文，字体使用 Google Sans Code。
- 中文版：设置 `output_language: "Chinese"`，只把内容值转换为中文；布局和辅助标签保持不变。

## 中文版文字分层

使用方正兰亭黑体渲染：

- 咖啡名称。
- Producer、Process、Variety、Altitude、Flavor Notes 对应的内容值。
- 地图国家名与产区名。
- 烘焙度内容值。

继续使用英文与 Google Sans Code 渲染：

- `Producer`
- `Process`
- `Variety`
- `Flavor Notes`
- `Altitude`

中文版页脚使用中文与方正兰亭黑 Ultra Light 渲染：

- `烘焙日期 · YYYY.MM.DD`

英文版页脚继续显示：

- `ROAST DATE · YYYY.MM.DD`

正确示例：辅助标签显示 `Process`，内容显示 `水洗`。不要把辅助标签翻译为“处理法”。

## 字重对应

- 中英文页脚的烘焙日期与烘焙深浅 300 → 用户提供的方正兰亭黑 Ultra Light（`FZLTCXHJW.TTF`）。
- 英文 400 → 方正兰亭黑 Regular。
- 英文 500–600 → 方正兰亭黑 Medium / Demi Bold。
- 英文 700–800 → 方正兰亭黑 Bold。

不得通过描边、重复绘制、透明度或几何变形模拟字重。

## 受控词汇

优先读取 `assets/data/locale_zh.json`：

- Washed → 水洗
- Natural → 日晒
- Honey → 蜜处理
- Anaerobic → 厌氧处理
- Light Roast → 浅度烘焙
- Medium Roast → 中度烘焙
- Dark Roast → 深度烘焙

咖啡名称、生产者、品种和风味词不在受控词汇表时，根据用户内容或可靠来源翻译；不要编造中文专名。
