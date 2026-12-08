# Accretion v1.1 Readiness and Trace Inventory (2026-12-08)

- **Date:** 2026-12-08 (Asia/Bangkok)
- **Inspected baseline:** `develop@8e7da3015f0921701829474dab852a227af0321d`
- **Generator:** [`scripts/v11_readiness_inventory.py`](../../../scripts/v11_readiness_inventory.py)
- **Reference protocol:** [`24_V1_1_PILOT_READINESS_AND_PROTOCOL.md`](../../sdd/future/v1.1-v1.8/package/Accretion_v1x_Technical_SDD_Revision_4/24_V1_1_PILOT_READINESS_AND_PROTOCOL.md) and [`v1.1-next-study.md`](../../sdd/future/v1.1-v1.8/package/Accretion_v1x_Research_Improvements/v1.1-next-study.md)
- **Status:** **`NOT_READY_TO_EXECUTE`**

> **Scope and non-claims:** This document is a read-only static inventory of existing development fixtures, contracts, runtime adapters, and verifier modules. It executes zero provider calls, adds no empirical benchmark result, leaves locked v0.4 evaluation corpora untouched, and does not unlock `v1.1` or bypass `v0.5`–`v1.0` release gates.

## Summary of Findings

- **Zero live three-profile panels (`0`):** All five checked `evals/` development suites (`acr_arch`, `dynamic_workflow`, `search`, `experience`, `router` dev split) are synthetic deterministic replay fixtures. None record a live three-profile panel with `input_tokens`, `output_tokens`, `cost_usd`, `price_basis`, `cache_status`, `provider_wait_ms`, `reasoning_effort`, `ready_at`, or `committed_pass_at`.
- **Unforwarded `SessionConfig` in Codex adapter:** Static AST inspection shows [`claude.py`](../../../src/accretion/runtimes/claude.py) and [`opencode.py`](../../../src/accretion/runtimes/opencode.py) read `self.session_configs` during execution and forward `config.model` (and [`fake.py`](../../../src/accretion/runtimes/fake.py) tracks `config.model` via `session_models`), whereas [`codex.py`](../../../src/accretion/runtimes/codex.py) saves `self.session_configs[session.session_id] = config` in `create_session()` and never reads `session_configs`, `config.model`, `config.allowed_tools`, or `config.denied_tools` during `submit()` or `_thread_for_session()`.
- **Zero `EffectiveSettingObservation` emitters (`0`):** None of the runtime adapters emit an `EffectiveSettingObservation` artifact contrasting requested vs. accepted vs. observed settings, and [`SessionConfig`](../../../src/accretion/contracts/__init__.py) does not declare `reasoning_effort`.
- **Zero `VerifierQualificationReport` artifacts (`0`):** Five deterministic verifier modules exist under [`src/accretion/verifiers/`](../../../src/accretion/verifiers/__init__.py), but no scope-matched labeled qualification set or binomial false-acceptance report has been produced for a v1.1 target cohort.
- **Missing TTVS clock boundaries:** [`Run`](../../../src/accretion/contracts/__init__.py) tracks `created_at`/`updated_at` and `VerificationResult` tracks `executed_at`/`duration_ms`, while explicit `ready_at` and `committed_pass_at` timestamps required for capped wall-clock TTVS are absent.

## 1. Evidence and Field Availability Matrix

Mapped directly to [`v1.1-next-study.md` §1](../../sdd/future/v1.1-v1.8/package/Accretion_v1x_Research_Improvements/v1.1-next-study.md):

| Evidence | Needed for | Status | Observed State |
|---|---|---|---|
| Immutable task/input/environment/lineage | Repeated comparisons and leakage control | `PARTIAL` | Dev fixtures exist (`router_dev`: 12 projects, 36 tasks; `acr_arch`: 30 tasks, 5 environments); no live v1.1 target cohort pinned. |
| Requested and effective runtime/model/harness/effort/context/tool settings | Establishing that the profile intervention ran | `PARTIAL` | `claude`/`opencode` forward `config.model`; `codex.py` stores `session_configs` in `create_session()` without forwarding (`forwards_session_model=False`); zero adapters emit `EffectiveSettingObservation` and `SessionConfig` lacks `reasoning_effort`. |
| Independent verdict and verifier scope/version | Trustworthy success labels | `PARTIAL` | Five deterministic verifier modules present (`output_contract.py`, `git_diff.py`, `trajectory.py`, `command.py`, `research.py`); `0` `VerifierQualificationReport` artifacts exist. |
| READY, execution, verification and committed-PASS timestamps | Capped wall-clock TTVS, including overlapping work | `PARTIAL` | `Run` exposes `created_at`/`updated_at` and `VerificationResult` exposes `executed_at`/`duration_ms`; `ready_at` and `committed_pass_at` are absent in contracts and replay corpora. |
| All attempts, timeouts, errors, pauses and unknown invocation outcomes | Complete denominators and recovery cost | `PARTIAL` | `RunState`, `AgentEvent`, and `RoutingDecisionReceipt` track live attempts/failures; replay corpora only record post-hoc aggregate trial rows. |
| Usage, price basis, cache status, wait/quota observations and missingness | Separating resource savings from accounting changes | `PARTIAL` | [`UsageSnapshot`](../../../src/accretion/contracts/__init__.py) records `input_tokens`, `output_tokens`, `cost_usd`, `observed_usage_pressure`; missing `EffectiveSettingObservation`, `reasoning_effort`, `price_basis`, `cache_status`, `provider_wait_ms`, `measurement_quality`, `committed_pass_at`. |
| Replay eligibility and complete three-profile coverage | Determining which offline comparisons are identifiable | `ABSENT` | `0` eligible live three-profile panels (`acr_arch`/`router_dev` are synthetic replay corpora without three compatible v1.1 profile manifests). |

## 2. Development and Replay Corpora Inventory

Locked evaluation directories **`evals/router/locked`** and **`evals/router/drift`** were explicitly excluded and left unread.

| Suite | Counts | Present v1.1 Fields | Missing v1.1 Fields |
|---|---|---|---|
| `acr_arch` | 30 tasks, 5 environments, 68 traces | none (`0/9`) | `input_tokens`, `output_tokens`, `cost_usd`, `price_basis`, `cache_status`, `provider_wait_ms`, `reasoning_effort`, `ready_at`, `committed_pass_at` |
| `dynamic_workflow` | 12 tasks, 24 traces | none (`0/9`) | same 9 fields absent |
| `search` | 12 tasks, 12 traces, 48 candidate records | none (`0/9`) | same 9 fields absent |
| `experience` | 20 tasks, 50 sources, 80 traces | none (`0/9`) | same 9 fields absent |
| `router_dev` (top-level dev only) | 12 projects, 36 tasks, 6 candidates, 432 traces | none (`0/9`) | same 9 fields absent (records scalar synthetic `cost` and `latency_ms` only) |

## 3. Runtime Adapter and Verifier Audit

Compatibility pins from [`runtime_compatibility.toml`](../../../runtime_compatibility.toml) and static AST inspection of [`src/accretion/runtimes/`](../../../src/accretion/runtimes/common.py):

| Adapter | Compatibility Pin | Execution reads `session_configs` | Forwards `config.model` | Forwards `allowed_tools` / `denied_tools` | Emits `EffectiveSettingObservation` |
|---|---|---|---|---|---|
| `claude` ([`claude.py`](../../../src/accretion/runtimes/claude.py)) | `>=2.1.231,<2.2.0` (`print-stream-json`) | `True` (`_execute`) | `True` | `True` / `False` | `False` |
| `codex` ([`codex.py`](../../../src/accretion/runtimes/codex.py)) | `>=0.148.0,<0.149.0` (`app-server-stable`) | `False` | `False` | `False` / `False` | `False` |
| `opencode` ([`opencode.py`](../../../src/accretion/runtimes/opencode.py)) | `>=1.18.0,<1.19.0` (`serve-global-event`) | `True` (`_prompt_body`) | `True` | `True` / `True` | `False` |
| `fake` ([`fake.py`](../../../src/accretion/runtimes/fake.py)) | deterministic test runtime | `False` (`session_models` dict) | `True` | `False` / `False` | `False` |

Verifier modules verified present under `src/accretion/verifiers/`: `output_contract.py`, `git_diff.py`, `trajectory.py`, `command.py`, and `research.py`. Qualified `VerifierQualificationReport` count: `0`.

Contract models inspected in [`contracts/__init__.py`](../../../src/accretion/contracts/__init__.py) and [`contracts/routing.py`](../../../src/accretion/contracts/routing.py): `TaskEnvelope`, `Run`, `AgentEvent`, `SessionConfig`, `UsageSnapshot`, `VerificationResult`, `NodeContract`, `ExecutionConfiguration`, `RoutingDecisionReceipt`, `ExperienceRecord`, `IndependentVerificationResult`.

## 4. Ten-Gate Disposition

Mirrors [`24_V1_1_PILOT_READINESS_AND_PROTOCOL.md` §1](../../sdd/future/v1.1-v1.8/package/Accretion_v1x_Technical_SDD_Revision_4/24_V1_1_PILOT_READINESS_AND_PROTOCOL.md):

| Gate | Disposition | Basis |
|---|---|---|
| Current v0.4 SDD work remains untouched | `SATISFIED_FOR_DOCUMENT_SCOPE` | `docs/sdd/Accretion_SDD_v0.4.md` & frozen package untouched |
| Eligible historical trace inventory | `INCOMPLETE_DEV_ONLY` | `scripts/v11_readiness_inventory.py` (`0` live three-profile panels) |
| Three compatible profile definitions | `MISSING` | `P0_BASELINE` / `P1_ECONOMY` / `P2_CAPABILITY` not pinned |
| Scope-matched verifier qualification | `MISSING` | `0` `VerifierQualificationReport` artifacts |
| Target population and cohort floor | `MISSING` | No project-disjoint v1.1 target cohort frozen |
| Effective-setting observability | `MISSING` | `codex.py` unforwarded `SessionConfig`; `0` `EffectiveSettingObservation` emitters |
| Complete acquisition/holdout budget | `MISSING` | Batch counts/repeats not sized from live variance |
| Frozen cost basis | `MISSING` | No `price_basis`, `cache_status`, or `provider_wait_ms` schema/snapshot |
| Protocol owner and independent evaluator | `MISSING` | No named evaluator separation record for v1.1 |
| Paid/new execution authority | `NOT_REQUESTED` | Zero provider calls; read-only readiness inventory only |

## 5. Next Prerequisites Before Any Prospective Pilot or Meta-Harness Trial

1. **Adapter parity & CLI refresh:** Update `runtime_compatibility.toml` after qualifying current installed CLIs, wire `SessionConfig` forwarding (including `model` and `reasoning_effort`) inside `codex.py`, and emit a structured `EffectiveSettingObservation` receipt per call.
2. **TTVS & cost accounting schema:** Add `ready_at` / `committed_pass_at` timestamps and `price_basis`, `cache_status`, `provider_wait_ms`, and `measurement_quality` fields to the runtime/usage contracts.
3. **Verifier qualification:** Construct a labeled set (correct, incomplete, subtly incorrect, corrupted, adversarial outputs) and publish a `VerifierQualificationReport` with an upper false-acceptance bound before admitting candidate outcomes.
4. **Prospective cohort & budget freeze:** Pin three immutable profile manifests, project-disjoint cohort splits, and complete three-profile batch budgets before requesting execution authority.

## Reproduce

```bash
UV_PROJECT_ENVIRONMENT="$HOME/.local/share/accretion-venv" \
  uv run --no-sync python scripts/v11_readiness_inventory.py --json
```

Return to the [research evidence index](../README.md).
