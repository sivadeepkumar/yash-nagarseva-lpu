"""Load ward boundaries from a GeoJSON file so complaints get a ward automatically.

Usage:
    docker compose cp data/wards.geojson api:/tmp/wards.geojson
    docker compose exec api python /app/scripts/load_wards.py /tmp/wards.geojson \
        --code-field ward_no --name-field ward_name

Each feature must be a Polygon or MultiPolygon in WGS84 (EPSG:4326).
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))

from sqlalchemy import text  # noqa: E402

from app.db import engine, init_db  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("geojson")
    ap.add_argument("--code-field", default="ward_code")
    ap.add_argument("--name-field", default="name")
    a = ap.parse_args()

    init_db()
    fc = json.loads(Path(a.geojson).read_text())
    n = 0
    with engine.begin() as conn:
        for f in fc["features"]:
            props = f.get("properties", {})
            code = str(props.get(a.code_field) or props.get("id") or n + 1)
            name = str(props.get(a.name_field) or code)
            conn.execute(text("""
                INSERT INTO wards (ward_code, name, geom)
                VALUES (:c, :n, ST_Multi(ST_SetSRID(ST_GeomFromGeoJSON(:g), 4326))::geography)
                ON CONFLICT (ward_code) DO UPDATE SET name = EXCLUDED.name, geom = EXCLUDED.geom
            """), {"c": code, "n": name, "g": json.dumps(f["geometry"])})
            n += 1
    print(f"Loaded {n} wards.")


if __name__ == "__main__":
    main()
