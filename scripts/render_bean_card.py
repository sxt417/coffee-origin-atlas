#!/usr/bin/env python3
"""按 bean_card_layout.json 确定性渲染精品咖啡豆卡 PNG。"""

import argparse
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from render_dot_map import bounds, load, shared_dot_grid
from resolve_map_assets import match
from validate_layout import (
    validate_language_typography,
    validate_map_label_alignment,
    validate_required_alignment,
    validate_required_dividers,
)


FIELDS = (
    "coffee_name", "country", "region", "producer", "variety", "process",
    "altitude", "flavor_notes", "roast_date", "roast_level", "brew_type", "output_language",
)


def validate(data):
    missing = [field for field in FIELDS if field not in data]
    if missing:
        raise ValueError(f"缺少字段：{', '.join(missing)}")
    for field in FIELDS:
        if field == "flavor_notes":
            continue
        if not isinstance(data[field], str) or not data[field].strip():
            raise ValueError(f"{field} 必须是非空字符串")
    notes = data["flavor_notes"]
    if not isinstance(notes, list) or not 1 <= len(notes) <= 5 or not all(isinstance(x, str) and x.strip() for x in notes):
        raise ValueError("flavor_notes 必须是包含 1–5 个非空字符串的数组")
    normalize_language(data["output_language"])


def normalize_language(value):
    normalized = value.casefold().strip()
    if normalized in {"english", "en", "英文"}:
        return "English"
    if normalized in {"chinese", "zh", "zh-cn", "中文", "中文版"}:
        return "Chinese"
    raise ValueError("output_language 只支持 English 或 Chinese")


def resolve_maps(root, country, region):
    index = json.loads((root / "assets/data/coffee_regions.json").read_text(encoding="utf-8"))
    country_hit = next(((name, value) for name, value in index["countries"].items() if match(country, name, value.get("aliases", []))), None)
    if not country_hit:
        raise ValueError(f"不支持的国家：{country}")
    country_name, country_data = country_hit
    region_hit = next(((name, value) for name, value in country_data["regions"].items() if match(region, name, value.get("aliases", []))), None)
    if not region_hit:
        raise ValueError(f"{country_name} 暂不支持产区：{region}")
    region_name, region_data = region_hit
    country_path = root / "assets/maps/countries" / country_data["map"]
    region_path = root / "assets/maps/regions" / region_data["map"]
    if not country_path.is_file() or not region_path.is_file():
        raise ValueError("coffee_regions.json 引用的地图资产不存在")
    return country_name, region_name, country_path, region_path


def font(root, weight, size, scale, language="English"):
    manifest = json.loads((root / "assets/fonts/font_manifest.json").read_text(encoding="utf-8"))
    numeric_weight = "700" if str(weight).casefold() == "bold" else str(weight)
    language_fonts = manifest[language]
    name = language_fonts["weights"].get(numeric_weight, language_fonts["weights"]["400"])
    return ImageFont.truetype(str(root / "assets/fonts" / name), max(1, round(size * scale)))


def text_width(draw, value, selected_font):
    box = draw.textbbox((0, 0), value, font=selected_font)
    return box[2] - box[0]


def wrap_words(draw, value, selected_font, max_width, max_lines):
    cjk = bool(re.search(r"[\u3400-\u9fff]", value))
    words = list(value) if cjk else value.split()
    separator = "" if cjk else " "
    lines = []
    for word in words:
        candidate = word if not lines else f"{lines[-1]}{separator}{word}"
        if not lines or text_width(draw, candidate, selected_font) <= max_width:
            if lines:
                lines[-1] = candidate
            else:
                lines.append(candidate)
        elif len(lines) < max_lines:
            lines.append(word)
        else:
            return None
    if any(text_width(draw, line, selected_font) > max_width for line in lines):
        return None
    return lines


def fit_lines(draw, root, value, token, scale, rules, language="English"):
    size = token["font"]["size"]
    width = token["width"] * scale
    max_lines = token["max_lines"]
    attempts = rules.get("overflow_attempts", 1)
    for attempt in range(attempts + 1):
        selected = font(root, token["font"].get("weight", "400"), size, scale, language)
        lines = wrap_words(draw, value, selected, width, max_lines)
        if lines is not None:
            return lines, selected, size
        if attempt < attempts:
            size *= rules.get("overflow_scale", 0.95)
    raise ValueError(f"文字超出固定区域且一次 5% 缩小后仍无法容纳：{value}")


def fit_content(draw, root, value, typography, token, scale, rules, language="English"):
    size = typography["size"]
    width = token["width"] * scale
    max_lines = token["max_lines"]
    for attempt in range(rules.get("overflow_attempts", 1) + 1):
        selected = font(root, typography.get("weight", "400"), size, scale, language)
        lines = list(value) if isinstance(value, list) else wrap_words(draw, value, selected, width, max_lines)
        if lines is not None and len(lines) <= max_lines and all(text_width(draw, line, selected) <= width for line in lines):
            return lines, selected, typography["line_height"] * (size / typography["size"]) * scale
        if attempt < rules.get("overflow_attempts", 1):
            size *= rules.get("overflow_scale", 0.95)
    raise ValueError(f"文字超出固定区域且一次 5% 缩小后仍无法容纳：{value}")


def language_typography(base, token, language):
    resolved = {key: value for key, value in base.items() if key != "language_overrides"}
    resolved.update(base.get("language_overrides", {}).get(language, {}))
    resolved.update(token.get("language_overrides", {}).get(language, {}))
    return resolved


def centered_text_origin(draw, lines, selected_font, line_height, area, scale):
    boxes = [
        draw.textbbox((0, index * line_height), line, font=selected_font, anchor="la")
        for index, line in enumerate(lines)
    ]
    block_top = min(box[1] for box in boxes)
    block_bottom = max(box[3] for box in boxes)
    area_center = (area["y"] + area["height"] / 2) * scale
    return area_center - (block_top + block_bottom) / 2


def draw_centered_left_lines(draw, lines, selected_font, line_height, area, position, color, scale):
    origin_y = centered_text_origin(draw, lines, selected_font, line_height, area, scale)
    x = position["x"] * scale
    for index, line in enumerate(lines):
        draw.text((x, origin_y + index * line_height), line, font=selected_font, fill=color, anchor="la")


def draw_centered_left_lines_with_fallback(
    draw, root, lines, selected_font, line_height, area, position, color, scale, fallback_glyphs,
):
    fallback_fonts = {
        glyph: font(
            root, config.get("weight", "400"), selected_font.size / scale, scale,
            config.get("language", "English"),
        )
        for glyph, config in fallback_glyphs.items()
    }

    def glyph_font(character):
        return fallback_fonts.get(character, selected_font)

    boxes = []
    for index, line in enumerate(lines):
        cursor_x = 0
        for character in line:
            current_font = glyph_font(character)
            boxes.append(draw.textbbox((cursor_x, index * line_height), character, font=current_font, anchor="la"))
            cursor_x += draw.textlength(character, font=current_font)
    block_top = min(box[1] for box in boxes)
    block_bottom = max(box[3] for box in boxes)
    origin_y = (area["y"] + area["height"] / 2) * scale - (block_top + block_bottom) / 2
    start_x = position["x"] * scale
    for index, line in enumerate(lines):
        cursor_x = start_x
        for character in line:
            current_font = glyph_font(character)
            draw.text(
                (cursor_x, origin_y + index * line_height), character,
                font=current_font, fill=color, anchor="la",
            )
            cursor_x += draw.textlength(character, font=current_font)


def draw_single_line_in_area(draw, value, selected_font, area, position, color, scale, alignment):
    anchor = "la" if alignment == "left" else "ma"
    box = draw.textbbox((0, 0), value, font=selected_font, anchor=anchor)
    y = (area["y"] + area["height"] / 2) * scale - (box[1] + box[3]) / 2
    x_key = "x" if alignment == "left" else "center_x"
    draw.text((position[x_key] * scale, y), value, font=selected_font, fill=color, anchor=anchor)


def draw_vertical_label(image, root, value, token, position, area, scale):
    selected = font(root, token.get("weight", "400"), token["size"], scale)
    box = selected.getbbox(value)
    layer = Image.new("RGBA", (box[2] - box[0] + 12, box[3] - box[1] + 12), (0, 0, 0, 0))
    ImageDraw.Draw(layer).text((6 - box[0], 6 - box[1]), value, font=selected, fill=token["color"])
    layer = layer.rotate(token.get("rotation", 90), expand=True, resample=Image.Resampling.BICUBIC)
    y = area["y"] * scale + (area["height"] * scale - layer.height) / 2
    image.alpha_composite(layer, (round(position["x"] * scale), round(y)))


def draw_map(draw, layout, country_polygons, region_polygons, scale):
    token = layout["map"]
    area = token["plot_area"]
    view = bounds(country_polygons)
    country_layer = token["country_layer"]
    region_layer = token["region_layer"]
    if country_layer["dot_spacing"] != region_layer["dot_spacing"]:
        raise ValueError("国家与产区必须共用同一点阵间距")
    if country_layer["dot_radius"] != region_layer["dot_radius"]:
        raise ValueError("国家与产区必须共用同一点径")
    country_points, region_points = shared_dot_grid(
        country_polygons, region_polygons, view,
        area["width"], area["height"], 8, country_layer["dot_spacing"],
        origin_x=area["x"], origin_y=area["y"],
    )
    highlighted = set(region_points)
    radius = country_layer["dot_radius"] * scale
    for x, y in country_points:
        cx, cy = x * scale, y * scale
        color = region_layer["dot_color"] if (x, y) in highlighted else country_layer["dot_color"]
        draw.ellipse((cx - radius, cy - radius, cx + radius, cy + radius), fill=color)


def draw_map_label_group(draw, root, country, region, token, scale, language="English"):
    group = token["label_group"]
    country_token = token["country_label"]
    region_token = token["region_label"]
    country_font = font(
        root, country_token["font"].get("weight", "400"),
        country_token["font"]["size"], scale, language,
    )
    region_font = font(
        root, region_token["font"].get("weight", "400"),
        region_token["font"]["size"], scale, language,
    )
    country_box = draw.textbbox((0, 0), country, font=country_font, anchor="ma")
    region_box = draw.textbbox((0, 0), region, font=region_font, anchor="ma")
    region_y = group["bottom_y"] * scale - region_box[3]
    region_top = region_y + region_box[1]
    country_y = region_top - group["gap"] * scale - country_box[3]
    x = group["center_x"] * scale
    draw.text((x, country_y), country, font=country_font, fill=country_token["color"], anchor="ma")
    draw.text((x, region_y), region, font=region_font, fill=region_token["color"], anchor="ma")


def normalize_date(value):
    compact = re.sub(r"[^0-9]", "", value)
    if len(compact) != 8:
        raise ValueError("roast_date 必须包含 YYYY MM DD")
    return f"{compact[:4]}.{compact[4:6]}.{compact[6:]}"


def normalize_altitude(value):
    return re.sub(r"(?<=\d)\s*[-‐–—−－]\s*(?=\d)", "–", value)


def localized_controlled(value, table):
    normalized = value.casefold().strip()
    for source, translated in table.items():
        if normalized in {source.casefold(), translated.casefold()}:
            return translated
    return value


def render(data, root, output):
    validate(data)
    layout = json.loads((root / "assets/layout/bean_card_layout.json").read_text(encoding="utf-8"))
    validate_required_dividers(layout)
    validate_required_alignment(layout)
    validate_language_typography(layout)
    validate_map_label_alignment(layout)
    language = normalize_language(data["output_language"])
    locale_zh = json.loads((root / "assets/data/locale_zh.json").read_text(encoding="utf-8"))
    scale = layout["export"]["scale"]
    if round(layout["canvas"]["width"] * scale) != layout["export"]["width"] or round(layout["canvas"]["height"] * scale) != layout["export"]["height"]:
        raise ValueError("export 尺寸与 canvas × scale 不一致")
    country_name, region_name, country_path, region_path = resolve_maps(root, data["country"], data["region"])
    image = Image.new("RGBA", (layout["export"]["width"], layout["export"]["height"]), layout["canvas"]["background"])
    draw = ImageDraw.Draw(image)

    line_color = layout["color"]["line"]
    line_width = max(1, round(layout["divider"]["stroke_width"] * scale))
    for line in layout["divider"]["horizontal"]:
        draw.line((line["x_start"] * scale, line["y"] * scale, line["x_end"] * scale, line["y"] * scale), fill=line_color, width=line_width)
    for line in layout["divider"]["vertical"]:
        draw.line((line["x"] * scale, line["y_start"] * scale, line["x"] * scale, line["y_end"] * scale), fill=line_color, width=line_width)

    title = layout["header"]["coffee_name"]
    lines, title_font, _ = fit_lines(draw, root, data["coffee_name"], title, scale, layout["text_rules"], language)
    line_height = title["font"]["line_height"] * scale
    draw_centered_left_lines(
        draw, lines, title_font, line_height, title["area"], title["position"],
        layout["color"]["primary_text"], scale,
    )

    brew = data["brew_type"].casefold().replace("-", " ").replace("_", " ").strip()
    icon_manifest = json.loads((root / "assets/icons/icon_manifest.json").read_text(encoding="utf-8"))
    icon_name = None
    for icon_data in icon_manifest.values():
        aliases = {alias.casefold().replace("-", " ").replace("_", " ").strip() for alias in icon_data["aliases"]}
        if brew in aliases:
            icon_name = icon_data["png"]
            break
    if not icon_name:
        raise ValueError("brew_type 只支持 Pour Over 或 Espresso")
    icon_token = layout["header"]["brew_icon"]
    icon_size = round(icon_token["size"] * scale)
    icon = Image.open(root / "assets/icons" / icon_name).convert("RGBA").resize((icon_size, icon_size), Image.Resampling.LANCZOS)
    image.alpha_composite(icon, (round(icon_token["position"]["center_x"] * scale - icon_size / 2), round(icon_token["position"]["center_y"] * scale - icon_size / 2)))

    grid = layout["information_grid"]
    process_value = localized_controlled(data["process"], locale_zh["process"]) if language == "Chinese" else data["process"]
    values = {
        "producer": data["producer"],
        "process": process_value,
        "variety": data["variety"],
        "altitude": normalize_altitude(data["altitude"]),
    }
    labels = {"producer": "Producer", "process": "Process", "variety": "Variety", "flavor_notes": "Flavor Notes", "altitude": "Altitude"}
    for field, label in labels.items():
        token = grid[field]
        draw_vertical_label(image, root, label, grid["typography"]["label"], token["label"]["position"], token["area"], scale)
        field_value = data["flavor_notes"] if field == "flavor_notes" else values[field]
        content_typography = language_typography(grid["typography"]["content"], token["content"], language)
        lines_to_draw, content_font, line_height = fit_content(draw, root, field_value, content_typography, token["content"], scale, layout["text_rules"], language)
        if token["content"].get("fallback_glyphs"):
            draw_centered_left_lines_with_fallback(
                draw, root, lines_to_draw, content_font, line_height, token["area"],
                token["content"]["position"], content_typography["color"], scale,
                token["content"]["fallback_glyphs"],
            )
        else:
            draw_centered_left_lines(
                draw, lines_to_draw, content_font, line_height, token["area"], token["content"]["position"],
                content_typography["color"], scale,
            )

    draw_map(draw, layout, load(country_path), load(region_path), scale)
    country_display = locale_zh["countries"].get(country_name, country_name) if language == "Chinese" else country_name.upper()
    region_display = locale_zh["regions"].get(region_name, region_name) if language == "Chinese" else region_name
    draw_map_label_group(draw, root, country_display, region_display, layout["map"], scale, language)

    roast_date = layout["footer"]["roast_date"]
    roast_date_typography = language_typography(roast_date["font"], roast_date, language)
    roast_date_font = font(root, roast_date_typography.get("weight", "300"), roast_date_typography["size"], scale, "Chinese")
    date_format = roast_date.get("language_formats", {}).get(language, roast_date["format"])
    date_text = date_format.replace("YYYY.MM.DD", normalize_date(data["roast_date"]))
    draw_single_line_in_area(
        draw, date_text, roast_date_font, roast_date["area"], roast_date["position"],
        layout["color"]["primary_text"], scale, roast_date["alignment"],
    )
    roast_level = layout["footer"]["roast_level"]
    roast_level_typography = language_typography(roast_level["font"], roast_level, language)
    roast_level_font = font(root, roast_level_typography.get("weight", "300"), roast_level_typography["size"], scale, "Chinese")
    roast_level_value = localized_controlled(data["roast_level"], locale_zh["roast_level"]) if language == "Chinese" else data["roast_level"].upper()
    draw_single_line_in_area(
        draw, roast_level_value, roast_level_font, roast_level["area"], roast_level["position"],
        layout["color"]["primary_text"], scale, roast_level["alignment"],
    )

    output.parent.mkdir(parents=True, exist_ok=True)
    image.convert("RGB").save(output, "PNG", optimize=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    render(json.loads(args.input.read_text(encoding="utf-8")), args.root, args.output)


if __name__ == "__main__":
    main()
