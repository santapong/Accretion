# Experiments and results

This page is the authoritative index for Accretion's reproducible evidence. It
separates frozen replay experiments from signed-in provider calibration and from
the release engineering gate, so a passing operational check is never presented
as a research result.

<img src="../assets/research-results.svg" alt="Accretion v0.2 experiment map showing the immutable ACR-ARCH control, positive P5 dynamic-workflow uplift, bounded P6 quality-versus-compute improvement, and passing P7 verified-experience transfer gates, followed by separate live-provider and release checks" width="100%" />

## Result at a glance

| Experiment | Frozen design | Primary result | Classification |
|---|---|---|---|
| [ACR-ARCH v0.1](acr-arch-v0.1.md) | 30 tasks, 68 balanced Claude/Codex replay scenarios | Immutable static architecture-selection control with raw quality, cost, latency, risk, and human-burden dimensions | CONTROL |
| [P5 dynamic workflows](p5/benchmark.md) | 12 tasks, 24 paired static/dynamic traces | Heterogeneous/uncertain utility uplift `+0.224631`; success `9/12 → 12/12`; predictable uplift `+0.009195`; static fallback and safety gates pass | PASS · POSITIVE |
| [P6 bounded search](p6/acceptance.md#frozen-benchmark-result) | 12 held-out tasks at N=1, 2, and 4 | Verified accepts `8/12 → 12/12`; mean quality `0.472500 → 0.768333`; explicit null-gain result preserved | PASS |
| [P7 verified experience](p7/acceptance.md#frozen-benchmark-result) | 20 tasks, 50 sources, 80 traces, four treatments | Replay quality uplift `+0.070500`; 20% fewer tool calls; 95% stale rejection (corpus-declared, see ADR3-M8-005); 3.33% negative transfer; false accepts do not increase | PASS |
| [Router benchmark v0.4](v0.4/results.md) | Locked corpus and provider-drift holdout, each 12 projects in two lineage-disjoint halves, 36 tasks, 6 configurations, 18 trials per cell, 3,888 replay traces; analysis [pre-registered](v0.4/preregistration.md) and its sha256 pinned in every corpus; [amendment 1](v0.4/amendment-1.md) FROZEN 2026-09-07, re-read once | Paired regret contrast M9 vs best fixed excludes zero — `[0.009603, 0.939517]` locked, `[0.039887, 0.320070]` drift; `g_learn` spans zero so no binary superiority is claimed and **no recovered fraction is quoted**; the original v0.4.0 pooling fails both safety gates for every policy (ADR4-M10-005); amendment 1 retains a separate per-trial analysis; priced real-provider run **not run**. [4 access-log rows](v0.4/access-log.jsonl): 2 original + 2 amendment | PASS · PARTIAL (paired only) |

The P5–P7 values above are deterministic properties of versioned fixtures. They
do not claim that a currently hosted model will reproduce those exact values.
Negative and null results remain in the corpora and are part of each gate.

The v0.4 row is the first one whose corpus was generated *after* its analysis was frozen. Its
locked test set and drift holdout were read exactly once, through a runner that refuses unless
the pre-registration on disk still hashes to the digest the corpus pinned and
`ACCRETION_ROUTER_LOCKED_TEST=1` is set, and that read is recorded in
[`v0.4/access-log.jsonl`](v0.4/access-log.jsonl) — the original read wrote two rows,
one per corpus; the amendment later added two more. The result row is
classified `PARTIAL` because one of the two endpoints cleared and the other did not, which is
the state the page reports rather than the one it rounds to.

[Amendment 1](v0.4/amendment-1.md) is **FROZEN (2026-09-07)** and was re-read once: the two safety
gates are read against each cell's per-trial rate on the locked and drift corpora, thresholds
unchanged, its sha256 pinned beside the pre-registration's in every corpus config. The re-read is
reported under "Amendment 1" in [`results.md`](v0.4/results.md) with the expectations the amendment
wrote down beside the outcome: two of four did not hold (ADR4.1-004). The v0.4.0 tables stay on the
page under their own run ids. There are four access-log rows in total through
2026-09-07. Status clarified on 2026-09-08 without rerunning either analysis;
no priced routing pilot or full preregistered routing-benefit claim is established
by these replay results.

The [2026-09-08 research handoff](../releases/v0.4/research-handoff-2026-09-08.md)
records NO-GO for the full preregistered routing-benefit claim while retaining
PARTIAL synthetic paired evidence. The separate [provider-pilot preparation](v0.4/provider-pilot-2026-09-08/README.md)
remains NOT_AUTHORIZED for live execution; its protocol and fake instrumentation
are preparation, not hosted-provider evidence.

## Evidence classes

The [v1.1–v1.8 forward-design research collection](../sdd/future/v1.1-v1.8/README.md#research-workflow-and-next-steps)
contains literature synthesis, adaptation proposals, reusable reading and
writing instructions, and the first v1.1 study's readiness protocol. These are
research plans; its synthetic document checks add no measured result to the
table above. Current release research remains authoritative in this index.

The [2026-12-08 v1.1 readiness inventory](v1.1/readiness-inventory-2026-12-08.md)
(generated read-only by [`scripts/v11_readiness_inventory.py`](../../scripts/v11_readiness_inventory.py))
audits development fixtures, contracts, runtime adapters, and verifiers and
records the current v1.1 study state as `NOT_READY_TO_EXECUTE`, adding no
measured experimental result.

| Evidence class | What it answers | Mutability | Source |
|---|---|---|---|
| Frozen replay | Does the implemented policy reproduce the preregistered result and safety gate? | Fixtures and hashes are immutable for the release | `evals/` plus the reports linked above |
| Signed-in calibration | Can the installed Codex and Claude adapters complete isolated, normalized, independently verified calls? | Environment-specific and rerunnable; never rewrites frozen metrics | [v0.2 release audit](../releases/v0.2/audit.md) |
| Release engineering | Does the exact candidate pass tests, migrations, generated contracts, dependency audits, CI, browser checks, and protected promotion? | Repeated for every release candidate | [v0.2 release audit](../releases/v0.2/audit.md) |

The latest signed-in calibration completed all 3 live-runtime cases and all
10/10 balanced ACR-ARCH sample assignments. The redacted sample used Codex CLI
`0.148.0`, Claude Code `2.1.241`, and the explicit Claude `sonnet` model; its
SHA-256 is
`f378db0cd06fc1e95cfe5527496ea98e12c216a9ebb2d1d59bebdb389c2fe76c`.
This remains calibration evidence, not a frozen benchmark replacement.

The v0.2.0 release used a documented maintainer exception because no supported
browser instance was connected. That exception is discharged for v0.3.0: a real
browser was available and axe-core 4.10.2 reported zero violations across all
seventeen routes, recorded in
[browser and accessibility evidence](../releases/v0.3/browser-a11y-evidence.md).
Rendered browser and accessibility results remain **separate from** the
deterministic research claims below, which are unchanged by them.

## Reproduce the experiments

Run commands from the repository root after `uv sync --all-groups` and
`npm ci`.

```bash
uv run --no-sync python scripts/generate_acr_arch_fixtures.py
uv run --no-sync pytest tests/test_acr_arch.py

PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 uv run --no-sync pytest \
  -p pytest_asyncio.plugin \
  tests/test_p5_dynamic_benchmark.py \
  tests/test_p6_search_benchmark.py \
  tests/test_p7_experience_benchmark.py \
  tests/test_v04_m10_locked_test.py \
  tests/test_v04_m10_locked_corpus.py
```

The v0.4 tests above regenerate every table in [`v0.4/results.md`](v0.4/results.md) from the
committed corpora and fail on a one-digit difference; they write to a temporary access log and
never to the committed one. Re-reading the locked test set for real is a deliberate act that
appends to it:

```bash
ACCRETION_ROUTER_LOCKED_TEST=1 PYTHONPATH=src uv run --no-sync python \
  scripts/router_locked_test.py --principal usr-accretion-release \
  --reason "the v0.4.0 release's locked read (M10d)"
```

For signed-in calibration, opt in explicitly and keep the output outside Git:

```bash
ACCRETION_LIVE_PROVIDERS=1 ACCRETION_CLAUDE_LIVE_MODEL=sonnet \
  uv run --no-sync python scripts/run_acr_arch_live_sample.py \
  --output artifacts/release/v0.2.0/acr-arch-live-sample.json
```

## Read the detailed evidence

- P5: [benchmark](p5/benchmark.md), [acceptance](p5/acceptance.md), and
  [decisions](p5/decisions.md).
- P6: [acceptance and results](p6/acceptance.md), [operator showcase](p6/showcase.md),
  and [decisions](p6/decisions.md).
- P7: [acceptance and results](p7/acceptance.md), [operator showcase](p7/showcase.md),
  and [decisions](p7/decisions.md).
- Operations: [P5](../runbooks/p5-dynamic-workflows.md),
  [P6](../runbooks/p6-candidate-search.md), and
  [P7](../runbooks/p7-verified-experience.md) runbooks.

When an experiment changes, follow the evidence-update checklist in the
[documentation guide](../governance/documentation.md#experiment-and-result-updates).
