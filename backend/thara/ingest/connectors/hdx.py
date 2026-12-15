"""HDX (CKAN) connector: dataset discovery + resource download."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from thara.ingest import http
from thara.ingest.connectors.base import CheckResult, Connector, safe_filename

CKAN = "https://data.humdata.org/api/3/action"


def package_show(package: str) -> dict:
    return http.get_json(f"{CKAN}/package_show", params={"id": package})["result"]


def search_country(iso3: str = "sdn", rows: int = 1000) -> list[dict]:
    """Discovery: list all HDX datasets tagged with a country group."""
    res = http.get_json(f"{CKAN}/package_search", params={
        "fq": f"groups:{iso3.lower()}", "rows": rows,
        "fl": "name,title,organization,metadata_modified,dataset_date,license_title,num_resources"})
    return res["result"]["results"]


class HDXConnector(Connector):
    def _package(self) -> dict:
        if not hasattr(self, "_pkg"):
            self._pkg = package_show(self.spec.params["package"])
        return self._pkg

    def _matched_resources(self) -> list[dict]:
        pkg = self._package()
        out, seen = [], set()
        for pattern in self.spec.params["resources"]:
            rx = re.compile(pattern, re.I)
            for r in pkg["resources"]:
                key = r["name"]
                if (rx.search(r["name"]) or rx.search(r.get("url", ""))) and key not in seen:
                    seen.add(key)
                    out.append(r)
        return out

    def check(self) -> CheckResult:
        try:
            pkg = self._package()
            res = self._matched_resources()
            return CheckResult(self.spec.dataset_id, bool(res), "open",
                               f"{len(res)} matching resource(s); dataset_date={pkg.get('dataset_date')}; "
                               f"modified={pkg.get('metadata_modified')}", self.remote_version())
        except Exception as e:
            return CheckResult(self.spec.dataset_id, False, "open", f"{type(e).__name__}: {e}")

    def remote_version(self) -> str | None:
        res = self._matched_resources()
        token = json.dumps([(r["id"], r.get("last_modified"), r.get("size")) for r in res], sort_keys=True)
        return hashlib.sha1(token.encode()).hexdigest()

    def _download(self, dest: Path):
        pkg = self._package()
        files = []
        for r in self._matched_resources():
            url = r["url"]
            fname = safe_filename(Path(url.split("?")[0]).name or r["name"])
            if not Path(fname).suffix and r.get("format"):
                fname += "." + r["format"].lower()
            # avoid collisions when two resources share a filename
            if any(f["filename"] == fname for f in files):
                fname = f"{Path(fname).stem}_{r['id'][:8]}{Path(fname).suffix}"
            meta = http.download(url, dest / fname)
            files.append({"filename": fname, "resource_id": r["id"], "resource_name": r["name"],
                          "url": url, "format": r.get("format"),
                          "resource_last_modified": r.get("last_modified"), **meta})
        org = pkg.get("organization") or {}
        return files, {
            "hdx_package": pkg.get("name"), "hdx_title": pkg.get("title"),
            "publisher": org.get("title") if isinstance(org, dict) else org,
            "dataset_source": pkg.get("dataset_source"), "methodology": pkg.get("methodology_other")
            or pkg.get("methodology"), "caveats": pkg.get("caveats"),
            "license_title": pkg.get("license_title"), "dataset_date": pkg.get("dataset_date"),
            "publication_date": pkg.get("last_modified") or pkg.get("metadata_modified"),
            "metadata_modified": pkg.get("metadata_modified"),
        }


class OchaThreeWConnector(HDXConnector):
    """OCHA Sudan consolidated 3W: each release is cumulative from January, so only the newest monthly
    workbook of each year is needed. CSV releases without a reporting month are skipped."""

    def _matched_resources(self) -> list[dict]:
        pkg = self._package()
        out = []
        for year in self.spec.params["years"]:
            cands = [r for r in pkg["resources"]
                     if re.match(rf"{year}-consolidated-3w-data", r["name"], re.I)
                     and str(r.get("format", "")).upper() in ("XLSX", "XLS")]
            if cands:
                # same-day re-uploads are common: the larger workbook covers more months
                out.append(max(cands, key=lambda r: ((r.get("last_modified") or "")[:10], r.get("size") or 0)))
        return out
