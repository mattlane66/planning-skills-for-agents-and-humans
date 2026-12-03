# Review-driven public investigation continuation

The first public investigation was previously locked to its initial plan. A contextual review could recommend searching again, but the runner could not start another bound round inside the same study.

This candidate adds an opt-in review-driven continuation. It preserves the first round and its legacy CLI, requires an explicit next search plan, revalidates the preceding review and current evidence basis, and binds approval to the exact new plan and caps. Each round has its own private directory and can be resumed with the same plan. A contradiction requires a revised hypothesis; a refutation recommendation requires a refutation route. Unreviewed originals stop continuation. The study caps reserve declared allocations, not just successful calls; the system permits at most eight rounds.

## Usage

1. Complete the initial investigation and `review-public --request review.json --review-id RV1`.
2. Construct a minimized semantic search plan using the existing discovery plan schema. Its `routes` include a new query, and a `purpose: REFUTATION` route when the preceding review recommends refutation.
3. Preview: `run_research.py --workspace study investigate --round 2 --after-review RV1 --plan next.json --preview`. For reassessment add `--revised-hypothesis` with the revised local hypothesis.
4. Execute the identical inputs without `--preview`, with `--allow-public-search --approve-plan-digest <digest from preview>`. Use `--resume` for interruption recovery.
5. Review the second round with `review-public --round 2` and record the next local review. Continue only when the evidence basis and the controller allow it.

The study-level ceiling on continuation is 120 allocated calls and 1,000 allocated results, including exact-original inspection allocations. Per-round limits remain explicit. This is a conservative software safety limit, not a scientific sampling design.

## Acceptance and limitations

The tests use deterministic provider fixtures to drive two rounds, check revised-hypothesis and refutation requirements, reject stale evidence and excess allocations, and verify exact preview/approval, private review and zero-call resume. The tests do not establish that the generated search queries are relevant or that reviewer judgments are correct. Content digests remain reviewer attestations. No automatic qualification, evidence promotion, paid execution, or human approval is introduced.

The semantic planner and reviewer are still external agent/researcher responsibilities. This is a step toward O1-R02 and O3, not closure of either. The next step is a content-bearing, provider-neutral semantic review adapter and matched-budget prospective evaluation. The master completion ledger remains authoritative; the seven acceptance gates remain open.
