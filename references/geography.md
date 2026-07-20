# 地理资产与地图规范

## 资产解析

1. 运行 `scripts/resolve_map_assets.py`，从 `assets/data/coffee_regions.json` 解析标准化国家和产区；支持中英文及常见无重音拼写。
2. 验证返回的 `country_map` 与 `region_map` 文件实际存在。
3. 若缺失，从政府开放数据、geoBoundaries、Natural Earth、GADM 或其他可核验来源获取；优先政府或官方来源。
4. 核验边界、行政层级、许可和产区名称后，保存本地文件并更新 `coffee_regions.json` 与 `map_sources.json`。

不得绕过索引让生成式模型临时找图、猜测轮廓，或把点阵截图、PNG 当作地图源。

## 数据要求

- 只接受 GeoJSON `Feature`、`FeatureCollection`、`Polygon` 或 `MultiPolygon`。
- 国家资产放入 `assets/maps/countries/`，产区资产放入 `assets/maps/regions/`。
- 文件名使用小写 kebab-case，例如 `colombia.geojson`、`colombia-huila.geojson`。
- 一个卡片只显示两级：国家作为底层，精品咖啡主要产区作为高亮层；不再向省、城市、庄园下钻。
- `administrative-proxy` 表示咖啡文化产区用单个真实行政区表达；`composite-administrative-proxy` 表示用多个真实行政区组合表达。两者都不得声称为官方咖啡产区边界。
- 对只有点坐标、没有可追溯面边界的产区，不得伪装成区域面。

## 部分覆盖示例

- Colombia：Huila、Nariño、Quindío、Antioquia。
- Brazil：Minas Gerais、Espírito Santo。
- Ethiopia：Yirgacheffe、Guji、Sidama。
- Panama：Boquete。
- Kenya：Nyeri。
- Guatemala：Antigua。
- Costa Rica：Tarrazú。
- Indonesia：Gayo。
- Honduras：Copán。
- Peru：Cajamarca。
- Mexico：Chiapas。
- Rwanda：Western。
- Yemen：Haraz。

扩展第二批时再加入 Bolivia、Ecuador、El Salvador、India、Vietnam、Thailand、Laos、Tanzania、Uganda；第三批再评估 Australia、Hawaii、Jamaica Blue Mountain、Philippines、Papua New Guinea。不要预先创建空 GeoJSON。

## 点阵算法

将国家与产区几何投影到同一视窗并保持纵横比。只以国家几何生成一次 5 px 规则网格，采用点在国家多边形内判断保留圆点。国家点同时是产区高亮唯一允许使用的点集：

- 国家基础点：半径 1 px，间距 5 px，`#999999`。
- 产区高亮：不另建点层；把对应的国家基础点改为 `#333333`，半径仍为 1 px。
- 将每个国家点视为以该点为中心的 5×5 px 网格单元。产区多边形只要与单元相交，就高亮该单元的国家点。这使得位于两点或多点之间的小产区能沾染周边的国家点，而不是在网格空隙中插入新点。
- 禁止产区层使用独立网格原点、任何相位偏移或“确保可见”的补点逻辑。产区高亮坐标必须是国家点坐标的严格子集。
- 不绘制地图边框或渐变；国家和产区标签使用布局中独立的文本 Token。

解析示例：

```bash
python3 scripts/resolve_map_assets.py --country 哥伦比亚 --region 惠兰
```

渲染示例：

```bash
python3 scripts/render_dot_map.py \
  --country assets/maps/countries/colombia.geojson \
  --region assets/maps/regions/colombia-huila.geojson \
  --output /tmp/colombia-huila-map.svg
```
