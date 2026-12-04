"""Non-HDX connectors: FEWS NET FDW, World Bank, FAOSTAT bulk, CHIRPS, and
credential-gated connectors (IPC API, ACLED API, NASA Earthdata).

Credential-gated connectors never attempt access without credentials and never
attempt to bypass access controls.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from thara.config import settings
from thara.ingest import http
from thara.ingest.connectors.base import CheckResult, Connector


class FewsNetFDWConnector(Connector):
    BASE = "https://fdw.fews.net/api/ipcphase/"

    def check(self) -> CheckResult:
        try:
            http.get_json(self.BASE, params={"country_code": self.spec.params["country_code"],
                                             "format": "json", "limit": 1}, timeout=240)
            return CheckResult(self.spec.dataset_id, True, "open", "FDW ipcphase endpoint reachable")
        except Exception as e:
            return CheckResult(self.spec.dataset_id, False, "open", f"{type(e).__name__}: {e}")

    def _download(self, dest: Path):
        cc = self.spec.params["country_code"]
        files = []
        meta = http.download(self.BASE, dest / "fewsnet_ipcphase_sd.csv",
                             params={"country_code": cc, "format": "csv", "preference": "best"},
                             timeout=600)
        files.append({"filename": "fewsnet_ipcphase_sd.csv", "url": self.BASE, **meta})
        return files, {"publication_date": None, "note": "FDW ipcphase, preference=best"}


class WorldBankConnector(Connector):
    BASE = "https://api.worldbank.org/v2/country/SDN/indicator/{code}"

    def check(self) -> CheckResult:
        try:
            http.get_json(self.BASE.format(code="SP.POP.TOTL"), params={"format": "json", "per_page": 1})
            return CheckResult(self.spec.dataset_id, True, "open", "WDI API reachable")
        except Exception as e:
            return CheckResult(self.spec.dataset_id, False, "open", f"{type(e).__name__}: {e}")

    def _download(self, dest: Path):
        files = []
        for code in self.spec.params["indicators"]:
            fn = f"wdi_{code}.json"
            meta = http.download(self.BASE.format(code=code), dest / fn,
                                 params={"format": "json", "per_page": 200})
            files.append({"filename": fn, "url": self.BASE.format(code=code), "indicator": code, **meta})
        return files, {"publication_date": None}


class FaostatBulkConnector(Connector):
    BASE = "https://bulks-faostat.fao.org/production/"

    def check(self) -> CheckResult:
        try:
            with http.client() as c:
                r = c.head(self.BASE + self.spec.params["file"])
            return CheckResult(self.spec.dataset_id, r.status_code == 200, "open",
                               f"HEAD {r.status_code}, {r.headers.get('content-length')} bytes",
                               r.headers.get("last-modified"))
        except Exception as e:
            return CheckResult(self.spec.dataset_id, False, "open", f"{type(e).__name__}: {e}")

    def _download(self, dest: Path):
        fn = self.spec.params["file"]
        meta = http.download(self.BASE + fn, dest / fn, timeout=900)
        return [{"filename": fn, "url": self.BASE + fn, **meta}], {}


class ChirpsConnector(Connector):
    """Lists and (optionally) downloads CHIRPS monthly Africa GeoTIFFs.

    Disabled by default: WFP's admin2 CHIRPS aggregates (``wfp_rainfall_sdn``)
    already provide anomaly statistics. Enable to compute custom zonal statistics
    (requires ``rasterio``).
    """
    BASE = "https://data.chc.ucsb.edu/products/"

    def _listing(self) -> list[str]:
        with http.client() as c:
            r = c.get(self.BASE + self.spec.params["product"] + "/")
            r.raise_for_status()
        return sorted(set(re.findall(r'href="(chirps-v2\.0\.\d{4}\.\d{2}\.tif(?:\.gz)?)"', r.text)))

    def check(self) -> CheckResult:
        try:
            files = self._listing()
            return CheckResult(self.spec.dataset_id, bool(files), "open",
                               f"{len(files)} monthly files; latest={files[-1] if files else None}",
                               files[-1] if files else None)
        except Exception as e:
            return CheckResult(self.spec.dataset_id, False, "open", f"{type(e).__name__}: {e}")

    def _download(self, dest: Path):
        n_recent = int(self.spec.params.get("n_recent", 12))
        files = []
        for fn in self._listing()[-n_recent:]:
            url = self.BASE + self.spec.params["product"] + "/" + fn
            files.append({"filename": fn, "url": url, **http.download(url, dest / fn, timeout=900)})
        return files, {}


class _CredentialConnector(Connector):
    required: tuple[str, ...] = ()
    how_to: str = ""

    def _missing(self) -> list[str]:
        return [k for k in self.required if not getattr(settings, k)]

    def check(self) -> CheckResult:
        missing = self._missing()
        if missing:
            return CheckResult(self.spec.dataset_id, False, "credentials",
                               f"credentials not configured ({', '.join(missing)}). {self.how_to}")
        return self._check_with_credentials()

    def _check_with_credentials(self) -> CheckResult:  # pragma: no cover - needs credentials
        return CheckResult(self.spec.dataset_id, True, "credentials", "credentials present")

    def fetch(self, force: bool = False):
        from thara.ingest.connectors.base import FetchResult
        if self._missing():
            return FetchResult(self.spec.dataset_id, "skipped", None, False,
                               f"credentials not configured: {', '.join(self._missing())}")
        return super().fetch(force)


class IPCApiConnector(_CredentialConnector):
    required = ("ipc_api_key",)
    how_to = "Request a key from the IPC (https://www.ipcinfo.org/ipc-country-analysis/api/) and set IPC_API_KEY."
    BASE = "https://api.ipcinfo.org"

    def _download(self, dest: Path):  # pragma: no cover - needs credentials
        files = []
        for ep in ("population", "areas"):
            fn = f"ipc_api_{ep}_sd.json"
            meta = http.download(f"{self.BASE}/{ep}", dest / fn,
                                 params={"country": self.spec.params["country"], "format": "json",
                                         "key": settings.ipc_api_key})
            files.append({"filename": fn, "url": f"{self.BASE}/{ep}", **meta})
        return files, {}


def aggregate_acled(rows: list[dict]) -> list[dict]:
    """Event rows → counts and fatalities per (month, admin1, admin2, event_type, sub_event_type)."""
    out: dict[tuple, dict] = {}
    for r in rows:
        month = str(r.get("event_date") or "")[:7]
        k = (month, r.get("admin1"), r.get("admin2"), r.get("event_type"), r.get("sub_event_type"))
        o = out.setdefault(k, {"month": month, "admin1": k[1], "admin2": k[2], "event_type": k[3],
                               "sub_event_type": k[4], "events": 0, "fatalities": 0})
        o["events"] += 1
        try:
            o["fatalities"] += int(r.get("fatalities") or 0)
        except (TypeError, ValueError):
            pass
    return list(out.values())


class AcledApiConnector(_CredentialConnector):
    required = ("acled_email", "acled_key")
    how_to = ("Register at https://acleddata.com/, accept the EULA, then set ACLED_EMAIL and "
              "ACLED_API_KEY. Event coordinates are aggregated to admin2-month before storage.")

    def _download(self, dest: Path):  # pragma: no cover - needs credentials
        url = "https://api.acleddata.com/acled/read"
        rows, page = [], 1
        while True:
            js = http.get_json(url, params={"key": settings.acled_key, "email": settings.acled_email,
                                            "country": self.spec.params["country"], "page": page,
                                            "limit": 5000})
            data = js.get("data", [])
            if not data:
                break
            # keep only what aggregation needs; coordinates, locations, actors and notes are never retained
            rows.extend({k: d.get(k) for k in ("event_date", "event_type", "sub_event_type", "admin1",
                                                "admin2", "fatalities")} for d in data)
            page += 1
        agg = aggregate_acled(rows)
        fn = "acled_admin2_month.json"
        p = dest / fn
        p.write_text(json.dumps(agg), encoding="utf-8")
        import hashlib
        return [{"filename": fn, "url": url, "bytes": p.stat().st_size,
                 "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                 "note": "aggregated to admin2-month in memory; no event-level rows, coordinates or actors stored"}], {}


class EarthdataConnector(_CredentialConnector):
    required = ("earthdata_token",)
    how_to = ("Create an Earthdata Login account (https://urs.earthdata.nasa.gov/), generate a user "
              "token and set EARTHDATA_TOKEN. Requires rasterio/xarray for zonal statistics.")

    def _download(self, dest: Path):  # pragma: no cover - needs credentials
        cmr = "https://cmr.earthdata.nasa.gov/search/granules.json"
        js = http.get_json(cmr, params={"short_name": self.spec.params["short_name"], "page_size": 12,
                                        "sort_key": "-start_date"})
        files = []
        for g in js["feed"]["entry"]:
            for link in g.get("links", []):
                href = link.get("href", "")
                if href.endswith((".HDF5", ".nc4", ".tif")):
                    fn = Path(href).name
                    meta = http.download(href, dest / fn,
                                         headers={"Authorization": f"Bearer {settings.earthdata_token}"})
                    files.append({"filename": fn, "url": href, **meta})
                    break
        return files, {}
