# BuildMap public development study — worktree isolation

A maintainer sends multiple coding agents to change a repository concurrently. Should BuildMap prioritize direct coordination or first test whether worktree setup and explicit task boundaries solve the issue?

This focused desk study tested persistent coordination cost under intended worktree isolation. It used two public first-person reports from separate issue threads about the same product. The sources establish what the reporters said, and the same reviewer selected and coded both. Independence of the underlying deployments and representativeness are unresolved.

| Reviewed original | Model judgment | Decision implication |
|---|---|---|
| Apr 24, 2026 follow-up, Observed paragraph. [Claude Code #33045](https://github.com/anthropics/claude-code/issues/33045) | Supports. Multiple teammates reportedly shared a primary checkout and could see each other's uncommitted changes despite attempted isolation. | Verify that isolation actually holds before attributing friction to planning. |
| Mar 17, 2026 fourth follow-up, second paragraph. [Claude Code #34645](https://github.com/anthropics/claude-code/issues/34645) | Contradicts a persistent-cost claim. The contributor reported that serializing worktree creation removed contention in the subsequent parallel stage. | Try pre-created isolated worktrees before assuming a persistent coordination burden. |

The two reports concern isolation and setup, with no measured cross-task dependencies, prototype versus production comparison, independent benefit baseline, or attributable willingness to pay. The provisional product decision is to test reliable isolation and existing modular decomposition first. Compare orthogonal changes and changes that share an interface. Measure collisions remaining after setup, integration effort, recovery time and manual operator effort. Reserve the other BuildMap situations for separate observations.

The native controller initialized the focused brief and previewed the minimized source capture. Exact-digest approval ran one snapshot search, one local screening pass and two original-record reopens. Live provider calls, paid calls, qualified episodes and evidence promotions were all zero. The web acquisition and model contextual judgment were separate steps. Neither companion was invoked because the uncertainty was directly observable and these inputs could not calibrate a prediction. The contextual review called for hypothesis reassessment. Phase B discovery provenance remained open, and the frontier exported successfully.

Run the native two-round public capture and queue controls with `python -m unittest discover -s tests -p test_lead_user_field_public_replay.py -v`. The specific BuildMap originals and locators above allow a new minimized capture and independent judgment. Frozen review and evidence-basis identifiers from this execution follow.

- Review `sha256:4053dde8c673e7defa2e07b0a3ab643037046f992bd7cc528b947119ab66220e`
- Evidence queue basis `sha256:52ec8f2e532abf67a6d33f7915a37fc19fecd746289d62546bd6bad4ea55a0d6`
