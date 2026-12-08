"""Unit tests for the read-only v1.1 readiness and trace inventory."""

from __future__ import annotations

import hashlib
import importlib.util
from pathlib import Path
from types import ModuleType

ROOT = Path(__file__).resolve().parents[1]
ACCESS_LOG = ROOT / "docs/research/v0.4/access-log.jsonl"
EXPECTED_ACCESS_LOG_SHA256 = (
    "976f3357bc6b4850a9183a5d497158a8c1dafaf284546bc5dfbd2d553d04ca9e"
)


def _load_inventory_module() -> ModuleType:
    script = ROOT / "scripts/v11_readiness_inventory.py"
    spec = importlib.util.spec_from_file_location("v11_readiness_inventory", script)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_readiness_inventory_counts_adapters_and_preserves_access_log() -> None:
    before_hash = hashlib.sha256(ACCESS_LOG.read_bytes()).hexdigest()
    assert before_hash == EXPECTED_ACCESS_LOG_SHA256

    mod = _load_inventory_module()
    inventory = mod.build_readiness_inventory(ROOT)

    assert inventory["status"] == "NOT_READY_TO_EXECUTE"
    assert inventory["eligible_live_three_profile_panels"] == 0
    assert inventory["effective_setting_observation_emitters"] == 0
    assert inventory["verifier_qualification_reports"] == 0
    assert inventory["excluded_locked_corpora"] == [
        "evals/router/locked",
        "evals/router/drift",
    ]

    corpora = inventory["dev_corpora"]
    assert corpora["acr_arch"]["tasks"] == 30
    assert corpora["acr_arch"]["traces"] == 68
    assert corpora["dynamic_workflow"]["tasks"] == 12
    assert corpora["dynamic_workflow"]["traces"] == 24
    assert corpora["search"]["tasks"] == 12
    assert corpora["search"]["traces"] == 12
    assert corpora["experience"]["tasks"] == 20
    assert corpora["experience"]["traces"] == 80
    assert corpora["router_dev"]["projects"] == 12
    assert corpora["router_dev"]["tasks"] == 36
    assert corpora["router_dev"]["candidates"] == 6
    assert corpora["router_dev"]["traces"] == 432

    adapters = inventory["adapters"]
    assert adapters["claude"]["forwards_session_model"] is True
    assert adapters["opencode"]["forwards_session_model"] is True
    assert adapters["fake"]["forwards_session_model"] is True
    assert adapters["codex"]["forwards_session_model"] is False
    assert adapters["codex"]["execution_reads_session_configs"] is False

    assert len(inventory["evidence_matrix"]) == 7
    assert len(inventory["gates"]) == 10

    markdown = mod.render_markdown(inventory)
    assert "NOT_READY_TO_EXECUTE" in markdown
    for row in inventory["evidence_matrix"]:
        assert row["evidence"] in markdown

    after_hash = hashlib.sha256(ACCESS_LOG.read_bytes()).hexdigest()
    assert after_hash == EXPECTED_ACCESS_LOG_SHA256
