#!/usr/bin/env python3
"""从 geoBoundaries 下载、筛选并索引首批 Origin Atlas GeoJSON 资产。"""

import argparse
import json
import re
import ssl
import unicodedata
import urllib.request
from datetime import date
from pathlib import Path


COUNTRIES = {
    "China": ("CHN", "china"),
    "Colombia": ("COL", "colombia"),
    "Brazil": ("BRA", "brazil"),
    "Ethiopia": ("ETH", "ethiopia"),
    "Panama": ("PAN", "panama"),
    "Kenya": ("KEN", "kenya"),
    "Guatemala": ("GTM", "guatemala"),
    "Costa Rica": ("CRI", "costa-rica"),
    "Indonesia": ("IDN", "indonesia"),
    "Honduras": ("HND", "honduras"),
    "Peru": ("PER", "peru"),
    "Mexico": ("MEX", "mexico"),
    "Rwanda": ("RWA", "rwanda"),
    "Yemen": ("YEM", "yemen"),
}

COUNTRY_ALIASES = {
    "China": ["中国", "Taiwan", "Taiwan, China", "台湾", "中国台湾"], "Colombia": ["哥伦比亚"], "Brazil": ["巴西"],
    "Ethiopia": ["埃塞俄比亚"], "Panama": ["巴拿马"], "Kenya": ["肯尼亚"],
    "Guatemala": ["危地马拉"], "Costa Rica": ["哥斯达黎加"],
    "Indonesia": ["印尼", "印度尼西亚"], "Honduras": ["洪都拉斯"],
    "Peru": ["秘鲁"], "Mexico": ["墨西哥"], "Rwanda": ["卢旺达"], "Yemen": ["也门"],
}

REGION_ALIASES = {
    ("China", "Yunnan"): ["云南"],
    ("China", "Taiwan"): ["Taiwan Province", "Taiwan, China", "台湾", "台湾省", "中国台湾"],
    ("Colombia", "Huila"): ["惠兰"],
    ("Colombia", "Nariño"): ["Narino", "纳里尼奥"],
    ("Colombia", "Quindío"): ["Quindio", "金迪奥"],
    ("Colombia", "Antioquia"): ["安蒂奥基亚"],
    ("Brazil", "Minas Gerais"): ["米纳斯吉拉斯"],
    ("Brazil", "Espírito Santo"): ["Espirito Santo", "圣埃斯皮里图"],
    ("Ethiopia", "Yirgacheffe"): ["Yirgachefe", "耶加雪菲"],
    ("Ethiopia", "Guji"): ["谷吉"],
    ("Ethiopia", "Sidama"): ["Sidamo", "西达摩"],
    ("Panama", "Boquete"): ["波奎特"],
    ("Kenya", "Nyeri"): ["尼耶里"],
    ("Guatemala", "Antigua"): ["Antigua Guatemala", "安提瓜"],
    ("Costa Rica", "Tarrazú"): ["Tarrazu", "塔拉珠"],
    ("Indonesia", "Gayo"): ["加约"],
    ("Honduras", "Copán"): ["Copan", "科潘"],
    ("Peru", "Cajamarca"): ["卡哈马卡"],
    ("Mexico", "Chiapas"): ["恰帕斯"],
    ("Rwanda", "Western"): ["Western Province", "西部省"],
    ("Yemen", "Haraz"): ["哈拉兹"],
}

# boundary_kind 明确区分行政边界与用行政区组合表达的咖啡文化产区代理边界。
REGIONS = [
    ("China", "Yunnan", "ADM1", ["Yunnan"], "administrative"),
    ("China", "Taiwan", "ADM1", ["Taiwan Province", "Taiwan"], "administrative"),
    ("Colombia", "Huila", "ADM1", ["Huila"], "administrative"),
    ("Colombia", "Nariño", "ADM1", ["Narino", "Nariño"], "administrative"),
    ("Colombia", "Quindío", "ADM1", ["Quindio", "Quindío"], "administrative"),
    ("Colombia", "Antioquia", "ADM1", ["Antioquia"], "administrative"),
    ("Brazil", "Minas Gerais", "ADM1", ["Minas Gerais"], "administrative"),
    ("Brazil", "Espírito Santo", "ADM1", ["Espirito Santo", "Espírito Santo"], "administrative"),
    ("Ethiopia", "Sidama", "ADM2", ["Sidama"], "administrative-proxy"),
    ("Ethiopia", "Guji", "ADM2", ["Guji"], "administrative-proxy"),
    ("Ethiopia", "Yirgacheffe", "ADM3", ["Yirgachefe", "Yirgacheffe"], "administrative-proxy"),
    ("Panama", "Boquete", "ADM2", ["Boquete"], "administrative-proxy"),
    ("Kenya", "Nyeri", "ADM1", ["Nyeri"], "administrative"),
    ("Guatemala", "Antigua", "ADM2", ["Antigua Guatemala", "La Antigua Guatemala"], "administrative-proxy"),
    ("Costa Rica", "Tarrazú", "ADM2", ["Tarrazu", "Tarrazú"], "administrative-proxy"),
    ("Indonesia", "Gayo", "ADM2", ["Aceh Tengah", "Bener Meriah", "Gayo Lues"], "composite-administrative-proxy"),
    ("Honduras", "Copán", "ADM1", ["Copan", "Copán"], "administrative"),
    ("Peru", "Cajamarca", "ADM1", ["Cajamarca"], "administrative"),
    ("Mexico", "Chiapas", "ADM1", ["Chiapas"], "administrative"),
    ("Rwanda", "Western", "ADM1", ["West", "Western Province", "Western"], "administrative"),
    ("Yemen", "Haraz", "ADM2", ["Haraz", "Manakhah"], "administrative-proxy"),
]


def normalized(value):
    value = unicodedata.normalize("NFKD", str(value)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def fetch_json(url):
    request = urllib.request.Request(url, headers={"User-Agent": "origin-atlas-skill/1.0"})
    ca_file = "/etc/ssl/cert.pem" if Path("/etc/ssl/cert.pem").exists() else None
    context = ssl.create_default_context(cafile=ca_file)
    with urllib.request.urlopen(request, timeout=90, context=context) as response:
        return json.load(response)


def metadata(iso, level):
    return fetch_json(f"https://www.geoboundaries.org/api/current/gbOpen/{iso}/{level}/")


def geometry(meta):
    return fetch_json(meta["simplifiedGeometryGeoJSON"])


def feature_name(feature):
    props = feature.get("properties", {})
    for key in ("shapeName", "shapeNameAlt", "NAME_1", "NAME_2", "name", "NAME"):
        if props.get(key):
            return str(props[key])
    return ""


def select_features(collection, aliases, require_all=False):
    wanted = {normalized(alias) for alias in aliases}
    selected = []
    found = set()
    for feature in collection.get("features", []):
        candidate = normalized(feature_name(feature))
        for alias in wanted:
            if candidate == alias or candidate.startswith(alias + " ") or candidate.endswith(" " + alias):
                selected.append(feature)
                found.add(alias)
                break
    missing = wanted - found
    if (require_all and missing) or (not require_all and not selected):
        available = sorted(feature_name(feature) for feature in collection.get("features", []))
        raise ValueError(f"未找到 {sorted(missing)}；可用名称：{available}")
    return selected


def slug(value):
    return normalized(value).replace(" ", "-")


def save_feature_collection(path, features, metadata_block):
    payload = {"type": "FeatureCollection", "metadata": metadata_block, "features": features}
    path.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")


def build(root):
    countries_dir = root / "assets/maps/countries"
    regions_dir = root / "assets/maps/regions"
    countries_dir.mkdir(parents=True, exist_ok=True)
    regions_dir.mkdir(parents=True, exist_ok=True)
    cache = {}
    sources = {}
    index = {"schema_version": 2, "map_hierarchy": ["country", "region"], "countries": {}}

    def dataset(iso, level):
        key = (iso, level)
        if key not in cache:
            print(f"下载 {iso} {level}", flush=True)
            meta = metadata(iso, level)
            cache[key] = (meta, geometry(meta))
        return cache[key]

    for country, (iso, country_slug) in COUNTRIES.items():
        file_name = f"{country_slug}.geojson"
        target = countries_dir / file_name
        if target.exists():
            meta_block = json.loads(target.read_text(encoding="utf-8")).get("metadata", {})
            print(f"复用 countries/{file_name}", flush=True)
        else:
            meta, collection = dataset(iso, "ADM0")
            meta_block = {"source": "geoBoundaries gbOpen", "boundary_level": "ADM0", "source_url": meta["gjDownloadURL"], "license": meta["boundaryLicense"], "retrieved_at": date.today().isoformat()}
            save_feature_collection(target, collection.get("features", []), meta_block)
            print(f"写入 countries/{file_name}", flush=True)
        sources[file_name] = meta_block
        index["countries"][country] = {"map": file_name, "iso3": iso, "aliases": COUNTRY_ALIASES.get(country, []), "regions": {}}

    for country, region, level, aliases, boundary_kind in REGIONS:
        iso, country_slug = COUNTRIES[country]
        file_name = f"{country_slug}-{slug(region)}.geojson"
        target = regions_dir / file_name
        if target.exists():
            meta_block = json.loads(target.read_text(encoding="utf-8")).get("metadata", {})
            print(f"复用 regions/{file_name}", flush=True)
        else:
            meta, collection = dataset(iso, level)
            features = select_features(collection, aliases, require_all=boundary_kind.startswith("composite"))
            meta_block = {"source": "geoBoundaries gbOpen", "boundary_level": level, "boundary_kind": boundary_kind, "selected_units": [feature_name(feature) for feature in features], "source_url": meta["gjDownloadURL"], "license": meta["boundaryLicense"], "retrieved_at": date.today().isoformat()}
            save_feature_collection(target, features, meta_block)
            print(f"写入 regions/{file_name}", flush=True)
        sources[file_name] = meta_block
        index["countries"][country]["regions"][region] = {"map": file_name, "aliases": REGION_ALIASES.get((country, region), []), "boundary_kind": boundary_kind}

    (root / "assets/data/coffee_regions.json").write_text(json.dumps(index, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (root / "assets/data/map_sources.json").write_text(json.dumps({"schema_version": 1, "assets": sources}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def inspect(iso, level):
    meta = metadata(iso, level)
    collection = geometry(meta)
    for name in sorted(feature_name(feature) for feature in collection.get("features", [])):
        print(name)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--inspect", nargs=2, metavar=("ISO3", "LEVEL"))
    args = parser.parse_args()
    if args.inspect:
        inspect(*args.inspect)
    else:
        build(args.root)


if __name__ == "__main__":
    main()
