"""Assemble a Vercel deployment bundle in .vercel-bundle/ (gitignored).

The bundle holds only what the public site needs: the built frontend, the API package, the read-only
DuckDB database and the few files the API reads beside it. Secrets (.env), raw downloads and the data
pipeline are never copied. Deploy with:

    python scripts/vercel_bundle.py          # builds the frontend, then assembles the bundle
    cd .vercel-bundle && vercel deploy --prod

The .vercel/ project link inside the bundle is kept between runs.
"""
from __future__ import annotations

import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / ".vercel-bundle"
DATA = ROOT / "data"

# files the API reads at runtime, relative to data/
DATA_FILES = [
    "thara.duckdb",
    "processed/fewsnet_crop_production_sdn/state_staple_production.parquet",
    "processed/wfp_food_prices_sdn/market_prices.parquet",
]
DATA_GLOBS = [
    "analytical/models/*",          # model outputs and the Model B posteriors used by scenario runs
    "raw/*/*/manifest.json",        # snapshot provenance shown on the Data Observatory page
]
NEVER = {".env", ".env.local", "pipeline.lock", "pipeline_status.json"}
KEEP = {".vercel"}  # project link


def run(cmd: list[str], cwd: Path) -> None:
    print("+", " ".join(cmd))
    subprocess.run(cmd, cwd=cwd, check=True, shell=sys.platform == "win32")


def copy(src: Path, dst: Path) -> None:
    if src.name in NEVER:
        raise SystemExit(f"refusing to bundle {src}")
    dst.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(src, dst)


def main() -> None:
    if "--no-build" not in sys.argv:
        run(["npm", "run", "build"], ROOT / "frontend")
    dist = ROOT / "frontend" / "dist"
    if not (dist / "index.html").exists():
        raise SystemExit("frontend/dist is missing: run npm run build in frontend/")

    # start clean, but keep the Vercel project link
    if OUT.exists():
        for p in OUT.iterdir():
            if p.name not in KEEP:
                shutil.rmtree(p) if p.is_dir() else p.unlink()
    OUT.mkdir(exist_ok=True)

    # static site
    shutil.copytree(dist, OUT / "public", ignore=shutil.ignore_patterns("demo"))
    # API package, without caches and tests
    shutil.copytree(ROOT / "backend" / "thara", OUT / "backend" / "thara",
                    ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    # entry point and Vercel config
    dep = ROOT / "deploy" / "vercel"
    copy(dep / "index.py", OUT / "api" / "index.py")
    for f in ("requirements.txt", "vercel.json", ".python-version", ".vercelignore"):
        copy(dep / f, OUT / f)

    # data
    n = 0
    for rel in DATA_FILES:
        src = DATA / rel
        if not src.exists():
            raise SystemExit(f"missing {src}: run the pipeline first")
        copy(src, OUT / "data" / rel); n += 1
    for pat in DATA_GLOBS:
        for src in sorted(DATA.glob(pat)):
            if src.is_file():
                copy(src, OUT / "data" / src.relative_to(DATA)); n += 1

    size = sum(p.stat().st_size for p in OUT.rglob("*") if p.is_file() and ".vercel" not in p.parts)
    print(f"bundle ready: {OUT}  ({n} data files, {size / 1e6:.0f} MB before dependencies)")


if __name__ == "__main__":
    main()
