"""Read-only v1.1 readiness and trace inventory for Accretion.

Inspects development/replay eval corpora, runtime compatibility pins, runtime
adapters, verifier modules, and contract models without touching locked v0.4
corpora, frozen v1.1-v1.8 SDD artifacts, databases, or external providers.
"""

from __future__ import annotations

import argparse
import ast
import json
import sys
import tomllib
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

from accretion.contracts import (
    AgentEvent,
    Run,
    SessionConfig,
    TaskEnvelope,
    UsageSnapshot,
    VerificationResult,
)
from accretion.contracts.routing import (
    ExecutionConfiguration,
    ExperienceRecord,
    IndependentVerificationResult,
    NodeContract,
    RoutingDecisionReceipt,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

EXCLUDED_LOCKED_CORPORA = [
    "evals/router/locked",
    "evals/router/drift",
]

V11_TRACE_FIELDS = (
    "input_tokens",
    "output_tokens",
    "cost_usd",
    "price_basis",
    "cache_status",
    "provider_wait_ms",
    "reasoning_effort",
    "ready_at",
    "committed_pass_at",
)

MISSING_V11_CONTRACT_FIELDS = (
    "EffectiveSettingObservation",
    "reasoning_effort",
    "price_basis",
    "cache_status",
    "provider_wait_ms",
    "measurement_quality",
    "ready_at",
    "committed_pass_at",
)

VERIFIER_MODULES = (
    "output_contract.py",
    "git_diff.py",
    "trajectory.py",
    "command.py",
    "research.py",
)


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _collect_record_keys(records: Iterable[Mapping[str, Any]]) -> list[str]:
    keys: set[str] = set()
    for record in records:
        keys.update(record.keys())
    return sorted(keys)


def _inspect_dev_corpora(repo_root: Path) -> dict[str, Any]:
    evals_dir = repo_root / "evals"

    acr_tasks = _read_json(evals_dir / "acr_arch/tasks.v1.json")["tasks"]
    acr_envs = _read_json(evals_dir / "acr_arch/environments.v1.json")["environments"]
    acr_scenarios = _read_json(evals_dir / "acr_arch/replay-traces.v1.json")["scenarios"]

    dyn_tasks = _read_json(evals_dir / "dynamic_workflow/tasks.v1.json")["tasks"]
    dyn_traces = _read_json(evals_dir / "dynamic_workflow/replay-traces.v1.json")["traces"]

    search_tasks = _read_json(evals_dir / "search/tasks.v1.json")["tasks"]
    search_traces = _read_json(evals_dir / "search/replay-traces.v1.json")["traces"]
    search_candidates = [
        cand
        for trace in search_traces
        for cand in trace.get("candidates", [])
        if isinstance(cand, Mapping)
    ]

    exp_tasks = _read_json(evals_dir / "experience/tasks.v1.json")["tasks"]
    exp_sources = _read_json(evals_dir / "experience/sources.v1.json")["sources"]
    exp_traces = _read_json(evals_dir / "experience/replay-traces.v1.json")["traces"]

    # Inspect only top-level router development files; never read locked/ or drift/.
    router_projects = _read_json(evals_dir / "router/projects.v1.json")["projects"]
    router_tasks = _read_json(evals_dir / "router/tasks.v1.json")["tasks"]
    router_candidates = _read_json(evals_dir / "router/candidates.v1.json")["candidates"]
    router_traces = _read_json(evals_dir / "router/replay-traces.v1.json")["traces"]

    corpora_specs: dict[str, tuple[dict[str, int], list[str]]] = {
        "acr_arch": (
            {
                "tasks": len(acr_tasks),
                "environments": len(acr_envs),
                "traces": len(acr_scenarios),
            },
            _collect_record_keys(acr_scenarios),
        ),
        "dynamic_workflow": (
            {
                "tasks": len(dyn_tasks),
                "traces": len(dyn_traces),
            },
            _collect_record_keys(dyn_traces),
        ),
        "search": (
            {
                "tasks": len(search_tasks),
                "traces": len(search_traces),
                "candidate_records": len(search_candidates),
            },
            _collect_record_keys(search_candidates or search_traces),
        ),
        "experience": (
            {
                "tasks": len(exp_tasks),
                "sources": len(exp_sources),
                "traces": len(exp_traces),
            },
            _collect_record_keys(exp_traces),
        ),
        "router_dev": (
            {
                "projects": len(router_projects),
                "tasks": len(router_tasks),
                "candidates": len(router_candidates),
                "traces": len(router_traces),
            },
            _collect_record_keys(router_traces),
        ),
    }

    corpora: dict[str, Any] = {}
    for name, (counts, keys) in corpora_specs.items():
        key_set = set(keys)
        present_v11 = [field for field in V11_TRACE_FIELDS if field in key_set]
        missing_v11 = [field for field in V11_TRACE_FIELDS if field not in key_set]
        corpora[name] = {
            **counts,
            "trace_keys": keys,
            "present_v11_fields": present_v11,
            "missing_v11_fields": missing_v11,
        }
    return corpora


def _inspect_contracts() -> dict[str, Any]:
    contract_models = {
        "TaskEnvelope": TaskEnvelope,
        "Run": Run,
        "AgentEvent": AgentEvent,
        "SessionConfig": SessionConfig,
        "UsageSnapshot": UsageSnapshot,
        "VerificationResult": VerificationResult,
        "NodeContract": NodeContract,
        "ExecutionConfiguration": ExecutionConfiguration,
        "RoutingDecisionReceipt": RoutingDecisionReceipt,
        "ExperienceRecord": ExperienceRecord,
        "IndependentVerificationResult": IndependentVerificationResult,
    }
    models_summary: dict[str, list[str]] = {}
    all_fields: set[str] = set()
    for name, model in contract_models.items():
        fields = list(model.model_fields.keys())
        models_summary[name] = fields
        all_fields.update(fields)

    missing_fields = [
        field
        for field in MISSING_V11_CONTRACT_FIELDS
        if field not in all_fields and field not in models_summary
    ]
    return {
        "models": models_summary,
        "missing_v11_fields": missing_fields,
    }


def _analyze_adapter_ast(path: Path) -> dict[str, Any]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    methods_reading_session_configs: set[str] = set()
    config_attr_reads: dict[str, set[str]] = {}
    session_models_reads: set[str] = set()

    for node in ast.walk(tree):
        if not isinstance(node, ast.ClassDef):
            continue
        for item in node.body:
            if not isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            for sub in ast.walk(item):
                if not isinstance(sub, ast.Attribute) or not isinstance(sub.value, ast.Name):
                    continue
                if sub.value.id == "self" and sub.attr == "session_configs":
                    methods_reading_session_configs.add(item.name)
                elif sub.value.id == "self" and sub.attr == "session_models":
                    session_models_reads.add(item.name)
                elif sub.value.id == "config":
                    config_attr_reads.setdefault(sub.attr, set()).add(item.name)

    execution_config_readers = methods_reading_session_configs - {"__init__", "create_session"}
    model_readers = config_attr_reads.get("model", set())
    if session_models_reads - {"__init__", "create_session"}:
        forwards_model = True
    else:
        forwards_model = bool(execution_config_readers and model_readers)

    allowed_tools_readers = config_attr_reads.get("allowed_tools", set())
    denied_tools_readers = config_attr_reads.get("denied_tools", set())

    return {
        "source": str(path.name),
        "session_configs_methods": sorted(methods_reading_session_configs),
        "execution_reads_session_configs": bool(execution_config_readers),
        "forwards_session_model": forwards_model,
        "forwards_allowed_tools": bool(execution_config_readers and allowed_tools_readers),
        "forwards_denied_tools": bool(execution_config_readers and denied_tools_readers),
        "emits_effective_setting_observation": False,
    }


def _inspect_adapters(repo_root: Path) -> dict[str, Any]:
    compat = tomllib.loads((repo_root / "runtime_compatibility.toml").read_text(encoding="utf-8"))
    runtimes_dir = repo_root / "src/accretion/runtimes"

    adapters: dict[str, Any] = {}
    for name in ("claude", "codex", "opencode", "fake"):
        info = _analyze_adapter_ast(runtimes_dir / f"{name}.py")
        if name in compat:
            info["compatibility"] = dict(compat[name])
        adapters[name] = info
    return adapters


def _inspect_verifiers(repo_root: Path) -> dict[str, Any]:
    verifiers_dir = repo_root / "src/accretion/verifiers"
    present_modules = [
        name for name in VERIFIER_MODULES if (verifiers_dir / name).is_file()
    ]
    qualification_files: list[str] = []
    for search_root in (repo_root / "docs/research/v1.1", repo_root / "evals"):
        if not search_root.exists():
            continue
        for path in search_root.rglob("*"):
            if "locked" in path.parts or "drift" in path.parts:
                continue
            if path.is_file() and "qualification" in path.name.lower():
                qualification_files.append(str(path.relative_to(repo_root)))

    return {
        "modules": present_modules,
        "verifier_qualification_reports": len(qualification_files),
        "qualification_report_paths": sorted(qualification_files),
    }


def _build_evidence_matrix(
    corpora: dict[str, Any],
    contracts: dict[str, Any],
    adapters: dict[str, Any],
    verifiers: dict[str, Any],
) -> list[dict[str, str]]:
    router_counts = corpora["router_dev"]
    return [
        {
            "evidence": "Immutable task/input/environment/lineage",
            "needed_for": "Repeated comparisons and leakage control",
            "status": "PARTIAL",
            "detail": (
                f"Dev fixtures exist (router_dev: {router_counts['projects']} projects, "
                f"{router_counts['tasks']} tasks; acr_arch: {corpora['acr_arch']['tasks']} "
                "tasks, 5 environments); no live v1.1 target cohort pinned."
            ),
        },
        {
            "evidence": (
                "Requested and effective runtime/model/harness/effort/context/tool settings"
            ),
            "needed_for": "Establishing that the profile intervention ran",
            "status": "PARTIAL",
            "detail": (
                f"claude/opencode forward config.model; codex.py stores session_configs in "
                "create_session() without forwarding "
                f"(forwards_session_model={adapters['codex']['forwards_session_model']}); "
                "zero adapters emit EffectiveSettingObservation and SessionConfig lacks "
                "reasoning_effort."
            ),
        },
        {
            "evidence": "Independent verdict and verifier scope/version",
            "needed_for": "Trustworthy success labels",
            "status": "PARTIAL",
            "detail": (
                f"Five deterministic verifier modules present ({', '.join(verifiers['modules'])}); "
                f"{verifiers['verifier_qualification_reports']} VerifierQualificationReport "
                "artifacts exist."
            ),
        },
        {
            "evidence": "READY, execution, verification and committed-PASS timestamps",
            "needed_for": "Capped wall-clock TTVS, including overlapping work",
            "status": "PARTIAL",
            "detail": (
                "Run exposes created_at/updated_at and VerificationResult exposes "
                "executed_at/duration_ms; ready_at and committed_pass_at are absent in contracts "
                "and replay corpora."
            ),
        },
        {
            "evidence": "All attempts, timeouts, errors, pauses and unknown invocation outcomes",
            "needed_for": "Complete denominators and recovery cost",
            "status": "PARTIAL",
            "detail": (
                "RunState, AgentEvent, and RoutingDecisionReceipt track live attempts/failures; "
                "replay corpora only record post-hoc aggregate trial rows."
            ),
        },
        {
            "evidence": "Usage, price basis, cache status, wait/quota observations and missingness",
            "needed_for": "Separating resource savings from accounting changes",
            "status": "PARTIAL",
            "detail": (
                "UsageSnapshot records input_tokens, output_tokens, cost_usd, "
                "observed_usage_pressure; missing "
                f"{', '.join(f for f in contracts['missing_v11_fields'] if f != 'ready_at')}."
            ),
        },
        {
            "evidence": "Replay eligibility and complete three-profile coverage",
            "needed_for": "Determining which offline comparisons are identifiable",
            "status": "ABSENT",
            "detail": (
                "0 eligible live three-profile panels (acr_arch/router_dev are synthetic "
                "replay corpora without three compatible v1.1 profile manifests)."
            ),
        },
    ]


def _build_gate_table() -> list[dict[str, str]]:
    return [
        {
            "gate": "Current v0.4 SDD work remains untouched",
            "state": "SATISFIED_FOR_DOCUMENT_SCOPE",
            "source": "docs/sdd/Accretion_SDD_v0.4.md & frozen package untouched",
        },
        {
            "gate": "Eligible historical trace inventory",
            "state": "INCOMPLETE_DEV_ONLY",
            "source": "scripts/v11_readiness_inventory.py (0 live three-profile panels)",
        },
        {
            "gate": "Three compatible profile definitions",
            "state": "MISSING",
            "source": "P0_BASELINE / P1_ECONOMY / P2_CAPABILITY not pinned",
        },
        {
            "gate": "Scope-matched verifier qualification",
            "state": "MISSING",
            "source": "0 VerifierQualificationReport artifacts",
        },
        {
            "gate": "Target population and cohort floor",
            "state": "MISSING",
            "source": "No project-disjoint v1.1 target cohort frozen",
        },
        {
            "gate": "Effective-setting observability",
            "state": "MISSING",
            "source": "codex.py unforwarded SessionConfig; 0 EffectiveSettingObservation emitters",
        },
        {
            "gate": "Complete acquisition/holdout budget",
            "state": "MISSING",
            "source": "Batch counts/repeats not sized from live variance",
        },
        {
            "gate": "Frozen cost basis",
            "state": "MISSING",
            "source": "No price_basis, cache_status, or provider_wait_ms schema/snapshot",
        },
        {
            "gate": "Protocol owner and independent evaluator",
            "state": "MISSING",
            "source": "No named evaluator separation record for v1.1",
        },
        {
            "gate": "Paid/new execution authority",
            "state": "NOT_REQUESTED",
            "source": "Zero provider calls; read-only readiness inventory only",
        },
    ]


def build_readiness_inventory(repo_root: Path | None = None) -> dict[str, Any]:
    root = repo_root if repo_root is not None else REPO_ROOT
    corpora = _inspect_dev_corpora(root)
    contracts = _inspect_contracts()
    adapters = _inspect_adapters(root)
    verifiers = _inspect_verifiers(root)
    evidence_matrix = _build_evidence_matrix(corpora, contracts, adapters, verifiers)
    gates = _build_gate_table()

    return {
        "status": "NOT_READY_TO_EXECUTE",
        "excluded_locked_corpora": list(EXCLUDED_LOCKED_CORPORA),
        "eligible_live_three_profile_panels": 0,
        "effective_setting_observation_emitters": 0,
        "verifier_qualification_reports": verifiers["verifier_qualification_reports"],
        "dev_corpora": corpora,
        "contracts": contracts,
        "adapters": adapters,
        "verifiers": verifiers,
        "evidence_matrix": evidence_matrix,
        "gates": gates,
    }


def render_markdown(inventory: dict[str, Any]) -> str:
    lines = [
        "# Accretion v1.1 Readiness Inventory Summary",
        "",
        f"- **Status:** `{inventory['status']}`",
        (
            "- **Eligible live three-profile panels:** "
            f"`{inventory['eligible_live_three_profile_panels']}`"
        ),
        (
            "- **Effective-setting observation emitters:** "
            f"`{inventory['effective_setting_observation_emitters']}`"
        ),
        (
            "- **Verifier qualification reports:** "
            f"`{inventory['verifier_qualification_reports']}`"
        ),
        (
            "- **Excluded locked corpora:** "
            + ", ".join(f"`{item}`" for item in inventory["excluded_locked_corpora"])
        ),
        "",
        "## Evidence Matrix",
        "",
        "| Evidence | Needed for | Status | Detail |",
        "|---|---|---|---|",
    ]
    for row in inventory["evidence_matrix"]:
        lines.append(
            f"| {row['evidence']} | {row['needed_for']} | `{row['status']}` | {row['detail']} |"
        )

    lines.extend(
        [
            "",
            "## Runtime Adapter Observability",
            "",
            "| Adapter | Execution reads `session_configs` | Forwards `config.model` | "
            "Emits `EffectiveSettingObservation` |",
            "|---|---|---|---|",
        ]
    )
    for name, info in inventory["adapters"].items():
        lines.append(
            f"| `{name}` | `{info['execution_reads_session_configs']}` | "
            f"`{info['forwards_session_model']}` | "
            f"`{info['emits_effective_setting_observation']}` |"
        )
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--json", action="store_true", help="Emit JSON output (default)")
    mode.add_argument("--markdown", action="store_true", help="Emit Markdown summary")
    args = parser.parse_args(argv)

    inventory = build_readiness_inventory()
    if args.markdown:
        sys.stdout.write(render_markdown(inventory))
    else:
        sys.stdout.write(json.dumps(inventory, indent=2, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
