"""Ask public registries when a specific version was published."""

from __future__ import annotations

import gzip
import json
import os
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Callable

from . import __version__

UA = f"too-fresh/{__version__} (+https://github.com/TanbirRamim/too-fresh)"

Fetch = Callable[[str, dict], object]  # (url, headers) -> parsed JSON, or None on 404


def http_json(url: str, headers: dict | None = None, timeout: float = 20.0):
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/json", "Accept-Encoding": "gzip", **(headers or {})})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            body = r.read()
            if r.headers.get("Content-Encoding") == "gzip":
                body = gzip.decompress(body)
            return json.loads(body)
    except urllib.error.HTTPError as e:
        if e.code in (404, 410):
            return None
        raise


def parse_time(s: str) -> datetime:
    s = s.strip().replace("Z", "+00:00")
    # crates.io and go have nanoseconds sometimes; fromisoformat in 3.11 handles up to 6 digits
    if "." in s:
        head, _, rest = s.partition(".")
        frac = "".join(c for c in rest if c.isdigit())
        tz = rest[len(frac):]
        s = f"{head}.{frac[:6]}{tz}"
    dt = datetime.fromisoformat(s)
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class Registry:
    def __init__(self, fetch: Fetch = http_json):
        self.fetch = fetch
        self._npm_cache: dict[str, object] = {}
        self._packagist_cache: dict[str, object] = {}
        self.npm_base = os.environ.get("TOO_FRESH_NPM_REGISTRY", "https://registry.npmjs.org").rstrip("/")

    def published(self, ecosystem: str, name: str, version: str) -> datetime | None:
        return getattr(self, f"_{ecosystem}")(name, version)

    def _npm(self, name: str, version: str):
        if name not in self._npm_cache:
            self._npm_cache[name] = self.fetch(f"{self.npm_base}/{urllib.parse.quote(name, safe='@')}", {})
        doc = self._npm_cache[name]
        t = (doc or {}).get("time", {}).get(version)
        return parse_time(t) if t else None

    def _pypi(self, name: str, version: str):
        doc = self.fetch(f"https://pypi.org/pypi/{urllib.parse.quote(name)}/{urllib.parse.quote(version)}/json", {})
        times = [u["upload_time_iso_8601"] for u in (doc or {}).get("urls", []) if u.get("upload_time_iso_8601")]
        return min(parse_time(t) for t in times) if times else None

    def _crates(self, name: str, version: str):
        doc = self.fetch(f"https://crates.io/api/v1/crates/{urllib.parse.quote(name)}/{urllib.parse.quote(version)}", {})
        t = ((doc or {}).get("version") or {}).get("created_at")
        return parse_time(t) if t else None

    def _go(self, module: str, version: str):
        esc = "".join("!" + c.lower() if c.isupper() else c for c in module)
        doc = self.fetch(f"https://proxy.golang.org/{esc}/@v/{version}.info", {})
        t = (doc or {}).get("Time")
        return parse_time(t) if t else None

    def _packagist(self, name: str, version: str):
        if name not in self._packagist_cache:
            self._packagist_cache[name] = self.fetch(f"https://repo.packagist.org/p2/{name}.json", {})
        doc = self._packagist_cache[name]
        current: dict = {}
        want = version.lstrip("v")
        for entry in ((doc or {}).get("packages") or {}).get(name, []):
            # composer/2.0 minified metadata: each entry only lists what changed since the previous one
            current = {**current, **entry}
            if str(current.get("version", "")).lstrip("v") == want and current.get("time"):
                return parse_time(current["time"])
        return None

    def _rubygems(self, name: str, version: str):
        number, _, platform = version.partition("-")
        query = f"?platform={urllib.parse.quote(platform)}" if platform else ""
        doc = self.fetch(f"https://rubygems.org/api/v2/rubygems/{urllib.parse.quote(name)}/versions/{urllib.parse.quote(number)}.json{query}", {})
        t = (doc or {}).get("version_created_at") or (doc or {}).get("created_at")
        return parse_time(t) if t else None

    def _pub(self, name: str, version: str):
        doc = self.fetch(f"https://pub.dev/api/packages/{urllib.parse.quote(name)}/versions/{urllib.parse.quote(version)}", {})
        t = (doc or {}).get("published")
        return parse_time(t) if t else None

    def _nuget(self, name: str, version: str):
        # The semver2 hive also has SemVer 2.0.0 versions (like 8.0.0-preview.1.23110.8), which
        # registration5-semver1 answers with a 404. It is always gzipped; http_json handles that.
        # NuGet drops build metadata ("+sha") from its URLs.
        number = version.split("+", 1)[0].lower()
        doc = self.fetch(
            f"https://api.nuget.org/v3/registration5-gz-semver2/{urllib.parse.quote(name.lower())}/{urllib.parse.quote(number)}.json",
            {},
        )
        t = (doc or {}).get("published")
        if not t:
            return None
        dt = parse_time(t)
        return None if dt.year <= 1900 else dt

    def _hex(self, name: str, version: str):
        doc = self.fetch(
            f"https://hex.pm/api/packages/{urllib.parse.quote(name)}/releases/{urllib.parse.quote(version)}",
            {},
        )
        t = (doc or {}).get("inserted_at")
        return parse_time(t) if t else None
