"""Regression guards keeping Python, Node, FastAPI, and /healthz versions aligned."""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

import httpx

import accretion
from accretion.api.main import app

ROOT = Path(__file__).resolve().parents[1]


def test_package_version_matches_manifests_and_fastapi_app() -> None:
    pyproject = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    root_pkg = json.loads((ROOT / "package.json").read_text(encoding="utf-8"))
    ui_pkg = json.loads((ROOT / "apps/ui/package.json").read_text(encoding="utf-8"))

    expected = str(pyproject["project"]["version"])
    assert accretion.__version__ == expected
    assert root_pkg["version"] == expected
    assert ui_pkg["version"] == expected
    assert app.version == accretion.__version__


async def test_healthz_reports_package_version() -> None:
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
    ) as client:
        response = await client.get("/healthz")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": accretion.__version__}
