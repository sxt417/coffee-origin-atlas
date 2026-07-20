#!/usr/bin/env python3
"""通过 coffee_regions.json 稳定解析 Country → Region 地图资产。"""

import argparse
import json
import unicodedata
from pathlib import Path


def key(value):
    return unicodedata.normalize("NFKC", value).casefold().strip()


def match(value, canonical, aliases):
    candidate = key(value)
    return candidate in {key(canonical), *(key(alias) for alias in aliases)}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--country", required=True)
    parser.add_argument("--region", required=True)
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()

    index = json.loads((args.root / "assets/data/coffee_regions.json").read_text(encoding="utf-8"))
    country_hit = next(((name, data) for name, data in index["countries"].items() if match(args.country, name, data.get("aliases", []))), None)
    if not country_hit:
        raise SystemExit(f"不支持的国家：{args.country}")
    country_name, country_data = country_hit
    region_hit = next(((name, data) for name, data in country_data["regions"].items() if match(args.region, name, data.get("aliases", []))), None)
    if not region_hit:
        raise SystemExit(f"{country_name} 暂不支持产区：{args.region}")
    region_name, region_data = region_hit
    result = {
        "country": country_name,
        "region": region_name,
        "country_map": str(args.root / "assets/maps/countries" / country_data["map"]),
        "region_map": str(args.root / "assets/maps/regions" / region_data["map"]),
        "boundary_kind": region_data["boundary_kind"],
    }
    for path_key in ("country_map", "region_map"):
        if not Path(result[path_key]).is_file():
            raise SystemExit(f"索引资产不存在：{result[path_key]}")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
