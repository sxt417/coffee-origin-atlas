#!/usr/bin/env python3
"""校验地图索引，并确保所有中国地图资产包含台湾省级区域。"""

import json
from pathlib import Path

from render_dot_map import bounds, load, shared_dot_grid


def polygon_bounds(polygon):
    points = [point for ring in polygon for point in ring]
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def polygons(geometry):
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"]]
    if geometry["type"] == "MultiPolygon":
        return geometry["coordinates"]
    raise AssertionError(f"不支持的几何类型：{geometry['type']}")


def contains_bounds(outer, inner, tolerance=0.05):
    return outer[0] <= inner[0] + tolerance and outer[1] <= inner[1] + tolerance and outer[2] >= inner[2] - tolerance and outer[3] >= inner[3] - tolerance


def main():
    root = Path(__file__).resolve().parents[1]
    index = json.loads((root / "assets/data/coffee_regions.json").read_text(encoding="utf-8"))
    countries = index["countries"]
    assert "China" in countries, "缺少 China 国家索引"
    assert "Taiwan" not in countries, "Taiwan 不得作为独立国家索引"

    china = countries["China"]
    assert "Taiwan" in china["regions"], "China 下缺少 Taiwan 省级产区索引"
    assert any(alias in china.get("aliases", []) for alias in ("Taiwan", "台湾", "中国台湾")), "China 缺少台湾输入别名"
    taiwan_entry = china["regions"]["Taiwan"]
    assert taiwan_entry["boundary_kind"] == "administrative", "Taiwan 必须标记为中国省级行政区域"

    country_path = root / "assets/maps/countries" / china["map"]
    region_path = root / "assets/maps/regions" / taiwan_entry["map"]
    assert country_path.is_file(), "缺少中国国家地图"
    assert region_path.is_file(), "缺少中国台湾省级地图"

    country_data = json.loads(country_path.read_text(encoding="utf-8"))
    region_data = json.loads(region_path.read_text(encoding="utf-8"))
    country_polygons = [polygon for feature in country_data["features"] for polygon in polygons(feature["geometry"])]
    taiwan_polygons = [polygon for feature in region_data["features"] for polygon in polygons(feature["geometry"])]
    assert taiwan_polygons, "台湾省级地图没有有效多边形"

    taiwan_bounds = [polygon_bounds(polygon) for polygon in taiwan_polygons]
    country_bounds = [polygon_bounds(polygon) for polygon in country_polygons]
    assert all(any(contains_bounds(country_box, taiwan_box) for country_box in country_bounds) for taiwan_box in taiwan_bounds), "中国国家地图未完整包含台湾轮廓"

    for country_name, country_entry in countries.items():
        indexed_country_path = root / "assets/maps/countries" / country_entry["map"]
        country_render_polygons = load(indexed_country_path)
        country_view = bounds(country_render_polygons)
        for region_name, indexed_region in country_entry["regions"].items():
            indexed_region_path = root / "assets/maps/regions" / indexed_region["map"]
            region_render_polygons = load(indexed_region_path)
            country_dots, region_dots = shared_dot_grid(
                country_render_polygons, region_render_polygons, country_view, 250, 245, 8, 5,
            )
            assert region_dots, f"{country_name} / {region_name} 在豆卡地图尺寸下没有可见高亮点"
            assert set(region_dots) <= set(country_dots), (
                f"{country_name} / {region_name} 的产区点脱离国家点阵"
            )

    assert sum(len(value["regions"]) for value in countries.values()) == 21, "首批产区数量应为 21"
    print("Map assets are valid; every region recolors points on the shared country grid")


if __name__ == "__main__":
    main()
