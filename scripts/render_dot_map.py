#!/usr/bin/env python3
"""把真实 GeoJSON 国家与产区边界渲染为共享网格的点阵 SVG。"""

import argparse
import json
from pathlib import Path


def collect_polygons(obj):
    if obj.get("type") == "FeatureCollection":
        result = []
        for feature in obj.get("features", []):
            result.extend(collect_polygons(feature))
        return result
    if obj.get("type") == "Feature":
        return collect_polygons(obj.get("geometry") or {})
    if obj.get("type") == "Polygon":
        return [obj.get("coordinates", [])]
    if obj.get("type") == "MultiPolygon":
        return obj.get("coordinates", [])
    raise ValueError(f"不支持的 GeoJSON 类型：{obj.get('type')}")


def inside_ring(x, y, ring):
    inside = False
    previous = ring[-1]
    for current in ring:
        x1, y1 = previous[:2]
        x2, y2 = current[:2]
        crosses = (y1 > y) != (y2 > y)
        if crosses and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            inside = not inside
        previous = current
    return inside


def inside_polygon(x, y, polygon):
    if not polygon or not inside_ring(x, y, polygon[0]):
        return False
    return not any(inside_ring(x, y, hole) for hole in polygon[1:])


def load(path):
    with Path(path).open(encoding="utf-8") as handle:
        return collect_polygons(json.load(handle))


def bounds(polygons):
    points = [point for polygon in polygons for ring in polygon for point in ring]
    xs = [point[0] for point in points]
    ys = [point[1] for point in points]
    return min(xs), min(ys), max(xs), max(ys)


def projection(view, width, height, padding):
    min_x, min_y, max_x, max_y = view
    scale = min((width - 2 * padding) / (max_x - min_x), (height - 2 * padding) / (max_y - min_y))
    draw_width = (max_x - min_x) * scale
    draw_height = (max_y - min_y) * scale
    offset_x = (width - draw_width) / 2
    offset_y = (height - draw_height) / 2
    return scale, draw_width, draw_height, offset_x, offset_y


def point_in_rect(point, rect, epsilon=1e-12):
    x, y = point[:2]
    min_x, min_y, max_x, max_y = rect
    return min_x - epsilon <= x <= max_x + epsilon and min_y - epsilon <= y <= max_y + epsilon


def cross(a, b, c):
    return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])


def segments_intersect(a, b, c, d, epsilon=1e-12):
    ab_c, ab_d = cross(a, b, c), cross(a, b, d)
    cd_a, cd_b = cross(c, d, a), cross(c, d, b)
    if ((ab_c > epsilon and ab_d < -epsilon) or (ab_c < -epsilon and ab_d > epsilon)) and (
        (cd_a > epsilon and cd_b < -epsilon) or (cd_a < -epsilon and cd_b > epsilon)
    ):
        return True
    return (
        abs(ab_c) <= epsilon and point_in_rect(c, (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
        or abs(ab_d) <= epsilon and point_in_rect(d, (min(a[0], b[0]), min(a[1], b[1]), max(a[0], b[0]), max(a[1], b[1])))
        or abs(cd_a) <= epsilon and point_in_rect(a, (min(c[0], d[0]), min(c[1], d[1]), max(c[0], d[0]), max(c[1], d[1])))
        or abs(cd_b) <= epsilon and point_in_rect(b, (min(c[0], d[0]), min(c[1], d[1]), max(c[0], d[0]), max(c[1], d[1])))
    )


def polygon_intersects_rect(polygon, rect):
    min_x, min_y, max_x, max_y = rect
    corners = [(min_x, min_y), (max_x, min_y), (max_x, max_y), (min_x, max_y)]
    center = ((min_x + max_x) / 2, (min_y + max_y) / 2)
    if any(inside_polygon(x, y, polygon) for x, y in [*corners, center]):
        return True
    outer_ring = polygon[0] if polygon else []
    if any(point_in_rect(point, rect) for point in outer_ring):
        return True
    rect_edges = list(zip(corners, corners[1:] + corners[:1]))
    return any(
        segments_intersect(start, end, rect_start, rect_end)
        for start, end in zip(outer_ring, outer_ring[1:] + outer_ring[:1])
        for rect_start, rect_end in rect_edges
    )


def shared_dot_grid(country_polygons, region_polygons, view, width, height, padding, spacing, origin_x=0, origin_y=0):
    """仅生成一次国家点阵；产区通过沾染相交网格单元的既有国家点高亮。"""
    min_x, min_y, max_x, max_y = view
    scale, draw_width, draw_height, local_x, local_y = projection(view, width, height, padding)
    offset_x, offset_y = origin_x + local_x, origin_y + local_y
    country_points = []
    projected_points = []
    py = offset_y
    while py <= offset_y + draw_height:
        px = offset_x
        geo_y = max_y - (py - offset_y) / scale
        while px <= offset_x + draw_width:
            geo_x = min_x + (px - offset_x) / scale
            if any(inside_polygon(geo_x, geo_y, polygon) for polygon in country_polygons):
                country_points.append((px, py))
                projected_points.append((px, py, geo_x, geo_y))
            px += spacing
        py += spacing

    half_cell = spacing / (2 * scale)
    region_points = []
    for px, py, geo_x, geo_y in projected_points:
        cell = (geo_x - half_cell, geo_y - half_cell, geo_x + half_cell, geo_y + half_cell)
        if any(polygon_intersects_rect(polygon, cell) for polygon in region_polygons):
            region_points.append((px, py))
    return country_points, region_points


def render_shared_grid(country_points, region_points, radius, country_color, region_color):
    highlighted = set(region_points)
    return "".join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{region_color if (x, y) in highlighted else country_color}"/>'
        for x, y in country_points
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--width", type=int, default=600)
    parser.add_argument("--height", type=int, default=600)
    parser.add_argument("--spacing", type=float)
    parser.add_argument("--layout", type=Path, default=Path(__file__).resolve().parents[1] / "assets/layout/bean_card_layout.json")
    args = parser.parse_args()

    country = load(args.country)
    region = load(args.region)
    layout = json.loads(args.layout.read_text(encoding="utf-8"))["map"]
    country_token = layout["country_layer"]
    region_token = layout["region_layer"]
    spacing = args.spacing or country_token["dot_spacing"]
    view = bounds(country)
    if spacing != (args.spacing or region_token["dot_spacing"]):
        raise ValueError("国家与产区必须共用同一点阵间距")
    if country_token["dot_radius"] != region_token["dot_radius"]:
        raise ValueError("国家与产区必须共用同一点径")
    country_points, region_points = shared_dot_grid(country, region, view, args.width, args.height, 16, spacing)
    dots = render_shared_grid(
        country_points, region_points, country_token["dot_radius"],
        country_token["dot_color"], region_token["dot_color"],
    )
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {args.width} {args.height}">{dots}</svg>\n'
    Path(args.output).write_text(svg, encoding="utf-8")


if __name__ == "__main__":
    main()
