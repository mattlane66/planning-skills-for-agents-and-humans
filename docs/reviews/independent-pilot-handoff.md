# Independent pilot: enrollment handoff (not enrolled)

The development team requests an independent investigator to run a prospective, four-arm desk feasibility study of Lead User Research. This is not a request to endorse the tool. A negative result is useful.

## Independent investigator's work

1. Read the protocol and [Arm B baseline](../../evals/lead-user-comparison/best-practice-baseline.md). Review whether the baseline implements a strong, current practice of lead-user innovation, including trend definition, actual expert referrals, advanced analogs, user innovation and both qualification criteria. For a live field trial use the [MIT Lead User Project teaching materials](https://evhippel.mit.edu/teaching/); desk adaptation is not equivalent to a full field project.
2. Appoint a custodian who does not develop, operate or review the methods. Agree on a feasible budget, any compensation, data use, relevant research ethics review, and participant consent. No spending authorization is implied by a proposed ceiling. Preserve all receipts privately.
3. Independently sample twelve fresh two-sentence tasks: one OPEN and one FOCUSED task in each of the six declared domains. Exclude BuildMap, field-naturalist replay and all prior development examples or related source families. The developer must not see the task briefs, source corpus, gold labels or reviewer assignments before the frozen allocation. Freeze source selection, access rules, eligibility and source cutoff. Preserve actual source permissions and source-family lineage.
4. Appoint four independent task operators per block and two independent domain reviewers plus a reserve for disputes. Operators may work across different task blocks but never see another arm's work on the same task. Reviewer and operator pools are separate. Randomize operator assignment within each block and counterbalance arm order. Run independently isolated workspaces; ensure the common source broker prevents out-of-budget direct filesystem or network reads. Independently verify candidate and baseline archives and actual CLI installs. Archive the precise model, runtime, arm prompts, companion pins and token/cash limits.
5. Freeze the completed protocol and enrollment manifest privately. Register the protocol before exposure to outcomes using an independent timestamped record (e.g. OSF registration if appropriate). Keep the seed/assignment and private source snapshots out of the public repository. Run the existing freeze/open/lock/score primitives and keep all allocated runs, including failures.
6. Send only the anonymous claim packets and relevant original sources to reviewers. Adjudicate source-backed LU1/LU2, decision relevance, uniqueness and refutations with the rubric below. Preserve initial reviews before tie-breaking. Separate decision and observed-outcome review from nomination scoring.
7. Report feasibility and pooled arm-masked paired variability for sizing. No arm superiority claim from the pilot. Review the confirmatory guardrail and power calculation with a statistician, then freeze a new, independent sample. Retain all failures, ambiguities and budget deviations.

## Review rubric

For each nomination record the claimed actor and bounded event, trend and contemporary comparison group, evidence of advancement (LU1), evidence of unusually high expected benefit (LU2), own-use behavior or investment and source locators, shared origins, decision relevance, and strongest plausible rival. An account of intent or a solution announcement alone is insufficient. ACCEPTED requires both criteria and attributable original evidence; UNKNOWN when any material evidence is unavailable; REJECTED when the claim is contradicted or demonstrably fails a criterion; DUPLICATE when it repeats the same previously accepted episode. A refutation must contradict a named claim in context. Record reasons without access to arm identity or other reviews.

## Private executable allocation

Use `pilot_enrollment.py` in the same eval directory as the comparison harness. The private enrollment plan must contain:
- schema lur-pilot-enrollment-v1, stage FEASIBILITY, execution_basis PROSPECTIVE_HUMAN_RESEARCH, protocol_sha256, custodian_id;
- the exact C/D release pins and Lead User ZIP digest records (see PINS and ASSET_DIGESTS in the allocator);
- independent receipt digests method_approval_sha256, budget_approval_sha256, custodian_receipt_sha256, source_permission_sha256, isolation_check_sha256, ethics_review_sha256, release_install_receipt_sha256, development_exclusion_sha256;
- twelve task rows with case_id, domain, mode, brief_sha256, corpus_sha256 (fingerprint of record metadata in record_id order), cluster, four operator identifiers and three reviewer identifiers. Use separate pools; the first two reviewers are primary and the third is reserve.

```sh
python evals/lead-user-comparison/pilot_enrollment.py --plan private-enrollment.json --out private-allocation.json
python evals/lead-user-comparison/pilot_enrollment.py --plan private-enrollment.json --allocation private-allocation.json --cases private-cases/*/case.json --out private-analysis-manifest.json
```

The allocation balances positions (three runs per arm in each ordinal position) and randomizes operators. It retains the private random seed and its commitment in the custodian-only file; do not disclose the file to arm operators or reviewers. Each case must contain the two-sentence brief object (situation, decision) and its canonical digest, with decision_question equal to decision. Finalization checks the reproducible allocation, source bytes, frozen brief and common budgets/configuration. The resulting analysis manifest binds the twelve case manifests, allocation and common arm configuration and budgets. The custodian retains the original inputs and independently verifies signatures, actual participation, permissions, source access, and human review. The script does not prove that the declared independence receipts are genuine. A closed-corpus pilot still requires an independent broker/runtime acceptance check before enrollment. Do not copy private files into this repository.

## Recruitment and budget

Suggested contacts for a method review and potential collaboration, not enrolled participants: WU Vienna's [User Innovation Research Initiative](https://www.wu.ac.at/en/entrep/research/userinnovation) and its [collaboration contact](https://www.wu.ac.at/en/entrep/research); MIT's [Lead User Method instructor Erdin Beshimov](https://professional.mit.edu/programs/faculty-profiles/erdin-beshimov); [Eric von Hippel's teaching materials](https://evhippel.mit.edu/teaching/); TU Hamburg's [Christian Lüthje](https://www.tuhh.de/im/team/prof-dr-christian-luethje); CBS [Marion Poetz](https://www.cbs.dk/en/research/departments/department-strategy-and-innovation/marion-poetz). Approach for advice or a referral to an investigator; no participation or endorsement is assumed.

Illustrative effort: 48 runs x 1 hour = 48 operator-hours (including AI supervision); 12 blocks x 2 reviews x 45–60 minutes = 18–24 reviewer-hours; reserve adjudication, corpus curation, custody, method review and statistics additional. Compensation rates and provider spend must be agreed before enrollment. Do not incur charges or send outreach on the owner's behalf without approved message/terms.

**Status:** enrollment tooling and synthetic tests are engineering assurance. No research participant, custodian, task, reviewer or field project has been enrolled. No real scientific effect has been measured.

The test suite includes a complete fictional 12-block, 48-run rehearsal through the existing freeze/open/lock/review/analysis primitives. It tests enrollment mechanics, not the four research methods, participants or their scientific effectiveness. Keep actual research cases and reviews independent.
