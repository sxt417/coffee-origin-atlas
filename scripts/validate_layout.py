#!/usr/bin/env python3
"""校验输入模板、布局 Token 与渲染资产的一致性。"""

import hashlib
import json
from pathlib import Path

from PIL import ImageFont

from validate_map_assets import main as validate_map_assets


FIELDS = [
    "coffee_name", "country", "region", "producer", "variety", "process",
    "altitude", "flavor_notes", "roast_date", "roast_level", "brew_type", "output_language",
]


REQUIRED_HORIZONTAL_DIVIDERS = {
    "header_bottom": {"y": 250, "x_start": 50, "x_end": 950},
    "info_top": {"y": 263, "x_start": 50, "x_end": 950},
    "info_producer_variety_split": {"y": 373, "x_start": 50, "x_end": 650},
    "info_variety_altitude_split": {"y": 493, "x_start": 50, "x_end": 350},
    "info_bottom": {"y": 615, "x_start": 50, "x_end": 950},
    "footer_top": {"y": 630, "x_start": 50, "x_end": 950},
}

REQUIRED_INFO_AREAS = {
    "producer": {"x": 50, "y": 263, "width": 300, "height": 110},
    "process": {"x": 350, "y": 263, "width": 300, "height": 110},
    "variety": {"x": 50, "y": 373, "width": 300, "height": 120},
    "flavor_notes": {"x": 350, "y": 373, "width": 300, "height": 242},
    "altitude": {"x": 50, "y": 493, "width": 300, "height": 122},
}

REQUIRED_FOOTER_AREAS = {
    "roast_date": {"x": 50, "y": 630, "width": 600, "height": 70},
    "roast_level": {"x": 650, "y": 630, "width": 300, "height": 70},
}


def validate_required_dividers(layout):
    actual_horizontal_dividers = {
        line["name"]: {"y": line["y"], "x_start": line["x_start"], "x_end": line["x_end"]}
        for line in layout["divider"]["horizontal"]
    }
    assert actual_horizontal_dividers == REQUIRED_HORIZONTAL_DIVIDERS, (
        "水平分隔线必须完整保持固定模板；禁止缺失、增删或移动"
    )


def validate_required_alignment(layout):
    title = layout["header"]["coffee_name"]
    assert title["alignment"] == "left" and title["vertical_alignment"] == "center", (
        "标题必须在固定区域内上下居中并左对齐"
    )
    assert title["area"] == {"x": 50, "y": 50, "width": 600, "height": 200}
    for field, expected_area in REQUIRED_INFO_AREAS.items():
        token = layout["information_grid"][field]
        assert token["area"] == expected_area, f"{field} 单元格范围必须保持固定模板"
        assert token["label"]["vertical_alignment"] == "center", f"{field} 标签必须上下居中"
        assert token["content"]["vertical_alignment"] == "center", f"{field} 内容必须上下居中"
        assert token["content"]["alignment"] == "left", f"{field} 内容必须左对齐"


def validate_language_typography(layout):
    content = layout["information_grid"]["typography"]["content"]
    assert {key: content[key] for key in ("weight", "size", "line_height")} == {
        "weight": "400", "size": 20, "line_height": 27,
    }, "英文信息字号与字重必须保持不变"
    assert content["language_overrides"]["Chinese"] == {
        "family": "方正兰亭黑体", "weight": "600", "size": 24, "line_height": 32,
    }, "中文信息内容必须使用 24 px、600 字重"
    altitude_override = layout["information_grid"]["altitude"]["content"]["language_overrides"]["Chinese"]
    assert altitude_override == {"weight": "600", "size": 20, "line_height": 27}, (
        "中文海拔字段必须保持可容纳长数字的专用字号"
    )
    assert layout["information_grid"]["altitude"]["content"]["fallback_glyphs"] == {
        "–": {"language": "English", "weight": "400"},
    }, "中文海拔的 en dash 必须使用包含该字形的 Google Sans Code 回退"
    expected_footer_font = {"family": "方正兰亭黑体 Ultra Light", "size": 20, "weight": "300"}
    for field in ("roast_date", "roast_level"):
        footer_token = layout["footer"][field]
        assert footer_token["font"] == expected_footer_font, (
            f"{field} 英文版必须使用与英文信息内容一致的 20 px Ultra Light"
        )
        assert footer_token["language_overrides"] == {"Chinese": {"size": 24}}, (
            f"{field} 中文版必须使用与中文主要信息内容一致的 24 px"
        )
        assert footer_token["area"] == REQUIRED_FOOTER_AREAS[field], f"{field} 页脚区域必须保持固定模板"
        assert footer_token["vertical_alignment"] == "center", f"{field} 必须在页脚区域内上下居中"
        assert "y" not in footer_token["position"], f"{field} 不得使用固定 Y 坐标"
    assert layout["footer"]["roast_date"]["alignment"] == "left", "烘焙日期必须左对齐"
    assert layout["footer"]["roast_date"]["format"] == "ROAST DATE · YYYY.MM.DD", (
        "英文版烘焙日期格式必须保持不变"
    )
    assert layout["footer"]["roast_date"]["language_formats"] == {
        "Chinese": "烘焙日期 · YYYY.MM.DD",
    }, "中文版烘焙日期必须使用中文标签"
    assert layout["footer"]["roast_level"]["alignment"] == "center", "烘焙度必须水平居中"


def validate_map_label_alignment(layout):
    group = layout["map"]["label_group"]
    assert group == {
        "center_x": 800,
        "bottom_y": 590,
        "gap": 12,
        "horizontal_alignment": "center",
        "vertical_alignment": "bottom",
        "bottom_reference": "information_grid.altitude",
    }, "地图国家名与产区名必须作为整体底对齐到 Altitude 参考线"
    assert group["bottom_y"] == REQUIRED_INFO_AREAS["altitude"]["y"] + 97, (
        "地图文字组底线必须保持在 Altitude 区域的固定参考位置"
    )
    assert "position" not in layout["map"]["country_label"], "国家名不得使用独立 Y 坐标"
    assert "position" not in layout["map"]["region_label"], "产区名不得使用独立 Y 坐标"


def main():
    root = Path(__file__).resolve().parents[1]
    layout = json.loads((root / "assets/layout/bean_card_layout.json").read_text(encoding="utf-8"))
    schema = json.loads((root / "assets/schema/template_schema.json").read_text(encoding="utf-8"))
    canvas = layout["canvas"]
    export = layout["export"]
    grid = layout["grid"]
    margin = grid["margin"]

    assert canvas["width"] * 3 == canvas["height"] * 4, "canvas 不是 4:3"
    assert grid["content_width"] == canvas["width"] - margin["left"] - margin["right"], "content_width 与边距不一致"
    assert grid["content_height"] == canvas["height"] - margin["top"] - margin["bottom"], "content_height 与边距不一致"
    assert round(canvas["width"] * export["scale"]) == export["width"], "导出宽度与倍率不一致"
    assert round(canvas["height"] * export["scale"]) == export["height"], "导出高度与倍率不一致"
    assert list(schema) == FIELDS, "template_schema 字段或顺序不正确"
    assert isinstance(schema["flavor_notes"], list), "flavor_notes 模板必须是数组"
    assert schema["output_language"] == "English", "output_language 默认值必须为 English"
    assert layout["font_system"]["Chinese"]["content_family"] == "方正兰亭黑体"
    assert layout["font_system"]["auxiliary_labels"] == {"language": "English", "family": "Google Sans Code"}

    validate_required_dividers(layout)
    validate_required_alignment(layout)
    validate_language_typography(layout)
    validate_map_label_alignment(layout)

    for line in layout["divider"]["horizontal"]:
        assert 0 <= line["x_start"] < line["x_end"] <= canvas["width"] and 0 <= line["y"] <= canvas["height"], f"水平分隔线越界：{line['name']}"
    for line in layout["divider"]["vertical"]:
        assert 0 <= line["x"] <= canvas["width"] and 0 <= line["y_start"] < line["y_end"] <= canvas["height"], f"垂直分隔线越界：{line['name']}"

    title = layout["header"]["coffee_name"]
    assert title["width"] == 500 and title["max_lines"] == 2
    assert title["font"]["size"] == 52 and title["font"]["line_height"] == 65
    assert layout["text_rules"]["overflow_scale"] == 0.95 and layout["text_rules"]["overflow_attempts"] == 1
    country_layer = layout["map"]["country_layer"]
    region_layer = layout["map"]["region_layer"]
    assert country_layer["dot_spacing"] == region_layer["dot_spacing"], "国家与产区必须共用同一点阵间距"
    assert country_layer["dot_radius"] == region_layer["dot_radius"], "产区只能把现有国家点变黑，不得改变点径"

    manifest = json.loads((root / "assets/icons/icon_manifest.json").read_text(encoding="utf-8"))
    assert set(manifest) == {"pour_over", "espresso"}, "冲煮图标状态必须且只能是手冲和意式"
    for icon in ("pour_over.svg", "espresso.svg", "pour_over.png", "espresso.png"):
        assert (root / "assets/icons" / icon).is_file(), f"缺少图标：{icon}"
    for icon_data in manifest.values():
        assert icon_data["placement"] == "header.brew_icon"
        assert (root / "assets/icons" / icon_data["svg"]).is_file()
        assert (root / "assets/icons" / icon_data["png"]).is_file()
    for weight in ("Regular", "Bold"):
        assert (root / "assets/fonts" / f"GoogleSansCode-{weight}.ttf").is_file(), f"缺少字体：{weight}"
    font_manifest = json.loads((root / "assets/fonts/font_manifest.json").read_text(encoding="utf-8"))
    assert font_manifest["Chinese"]["family"] == "方正兰亭黑体"
    expected_sources = {
        "300": "FZLTCXHJW.TTF", "400": "FZLTHJW.TTF", "500": "FZLTZHJW.TTF", "600": "FZLTZHJW.TTF",
        "700": "FZLTCHJW.TTF", "800": "FZLTCHJW.TTF",
    }
    assert font_manifest["Chinese"]["source_files"] == expected_sources, "中文字体源文件映射不正确"
    expected_files = set(font_manifest["Chinese"]["weights"].values())
    bundled_chinese_files = {
        path.name for path in (root / "assets/fonts").iterdir()
        if path.suffix.lower() in {".ttf", ".otf"} and not path.name.startswith("GoogleSansCode-")
    }
    assert bundled_chinese_files == expected_files, "只能打包渲染器实际使用的四个方正兰亭黑字体"
    assert set(font_manifest["Chinese"]["sha256"]) == expected_files, "中文字体摘要表与资产不一致"
    for file_name in expected_files:
        path = root / "assets/fonts" / file_name
        assert path.is_file(), f"缺少中文字体：{file_name}"
        family_name = ImageFont.truetype(str(path), 20).getname()[0]
        assert "FZLanTingHei" in family_name, f"中文字体不是方正兰亭黑：{file_name}"
        if file_name == "FZLantingHei-UltraLight.ttf":
            assert "-UL-" in family_name, "页脚字体必须是用户指定的方正兰亭黑 Ultra Light"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert digest == font_manifest["Chinese"]["sha256"][file_name], f"中文字体文件摘要不匹配：{file_name}"

    locale = json.loads((root / "assets/data/locale_zh.json").read_text(encoding="utf-8"))
    region_index = json.loads((root / "assets/data/coffee_regions.json").read_text(encoding="utf-8"))["countries"]
    assert set(locale["countries"]) == set(region_index), "中文国家名称表与地图索引不一致"
    indexed_regions = {name for country in region_index.values() for name in country["regions"]}
    assert set(locale["regions"]) == indexed_regions, "中文产区名称表与地图索引不一致"
    validate_map_assets()
    print("Layout token system is valid")


if __name__ == "__main__":
    main()
