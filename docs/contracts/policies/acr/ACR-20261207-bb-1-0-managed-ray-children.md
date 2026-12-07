# ACR-20261207-bb-1-0-managed-ray-children

- `acr_id`: `ACR-20261207-bb-1-0-managed-ray-children`
- `title`: Managed local Ray children bind to their owning head; `bb --json local` keeps stdout pure JSON
- `author`: BreadBoard 1.0 release (operator-attested)
- `date`: 2026-12-07
- `status`: implemented

## 1) Problem Statement

BreadBoard 1.0 runs product children under a managed local Ray head. Before this change:
- recovery after a restart could create or replace a managed actor that the current head does not own;
- managed children wrote bytecode into shared trees;
- `bb --json local` interleaved progress lines into stdout, so consumers could not parse stdout as JSON;
- reading a pristine session store raised instead of listing nothing.

Merged in #170 (merge `326a1405`) as `559d5b36`, `f9ccf9b0` and `0bbc6456`, plus the generated `routes.ts` header refresh `973f32fc`. The 1.0 Linux x64 wheel receipts pin `0bbc6456`. This record was missing from #170, and the danger-zone ACR guard flagged it after the branch update.

## 2) Scope and Surfaces

- Kernel danger-zone: yes. 13 of the 16 changed files match protected globs:
  - `breadboard/__init__.py` and `breadboard_engine/__init__.py`: `sys.dont_write_bytecode = True`.
  - `breadboard/product/runtime/{_child_ray_adapter,children,process_child,research_world,session_store}.py`:
    - a bound-tree check runs before every mutating child path;
    - recovery refuses to create or replace a managed actor;
    - the created head is recorded;
    - missing session dirs read as empty, while a missing workspace still raises.
  - `breadboard/product/cli/harness.py`:
    - `--json local` sends progress to stderr;
    - ancestor mode exits 4, naming the path and the fix.
  - `breadboard/product/evidence/replay/ipc.py`, `breadboard_engine/security/{launch_policy,stock_worktree}.py`: small wiring for the above.
  - `breadboard_engine/api/cli_bridge/app.py`: after local `ray.init`, records the created head, only when a launch bootstrap verifier is configured.
  - `breadboard_engine/api/cli_bridge/service.py`: passes `managed_local=` to the internal `RayJobAdapter`.
- Unchanged: HTTP routes, the OpenAPI schema (`openapi.v1.json` is byte-identical) and public SDK signatures.

## 3) Coupling and Generalization Impact

- Ownership checks depend on the recorded head identity and the bound tree, not on a harness name.
- Unmanaged (non-local) Ray use keeps the existing adapter path, because `managed_local` defaults to false.

## 4) Change Classification

- Classification: `breaking`

These are behavioral changes in observable CLI output and in recovery refusals, not API changes:
- `bb --json local` stdout no longer carries progress lines;
- ancestor mode exits 4;
- managed recovery refuses actor replacement.

## 5) Evidence and Validation Plan

- Tests added in `tests/product/runtime/test_durable_children.py` and `tests/test_cli_private_workspace.py`.
- Wheels built from `0bbc6456` passed the installed-SDK and CLI journeys in release staging, and the operator re-attested the source (decisions 1697 and 1702).
- #170 passed `product-spine`. A scratch `git merge-tree` of `main` (8e1fcd01) with the branch produced the merged tree `56b6e8ab`, which equals the tree of merge `326a1405`.

## 6) Rollout Plan

- Ships in BreadBoard 1.0 (Linux x64). Release notes disclose the stdout/stderr split and the exit code 4.

## 7) Rollback Plan

- Revert merge `326a1405` with `git revert -m 1`. Keep `release/bb-1.0-source` (= `0bbc6456`) so receipts keep resolving.

## 8) Approvals

- This artifact records the implementation decision and its evidence. It does not assert external acceptance or promotion.
