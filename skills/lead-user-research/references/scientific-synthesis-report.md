# Scientific synthesis report

The structured registries own the analytical record. The Decision Brief remains
the canonical human-facing decision. The synthesis and Research Frontier are
derived views meant to help a reader understand and inspect it.

## Export and verify

```sh
python lead-user-research/scripts/run_research.py --workspace STUDY export
python lead-user-research/scripts/render_research_synthesis.py STUDY
```

Open `outputs/research-synthesis.html` directly. Keep the companion
`research-synthesis.json` and `research-frontier.html` beside it for download
and cross-references. Export supports partial state and does not change phase,
qualify a case, accept requirements or record a completed study. For a study
ready to deliver, follow Phase H and export again after changing the manifest.

The verifier compares both outputs against a fresh outward projection from a
structurally valid study, including the original capture when present. It rejects
stale, altered, or incomplete output pairs. A detached HTML file shows the
revision it came from. Check it against the workspace before relying on its
freshness. Copies cannot receive later withdrawals or revisions automatically.

## Brief and change history

The initializer records `original-input.json` before adding interpreted framing.
Use `--request-file` for a separately supplied verbatim request and use repeated
`--hypothesis`, `--discovery-seed` or `--search-constraint` arguments when supplied.
The workspace keeps the capture private. To include it in both outward outputs,
review its contents for sharing and pass `export --include-original-input`.
Current public framing, omitted originals and legacy missing captures are
labeled separately. The digest checks consistency and does not authenticate a
person's consent.

Record material hypothesis and framing changes in the existing change log.
An optional `brief_revision` names a study brief field or H ID as `target`,
records exact `before` and `after` values, `evidence_refs` and an `implication`,
and declares `WORKING` or `HUMAN_ACCEPTED` authority. Accepted changes require
a recorded `approval_ref`. The existing human gates still govern. The
validator checks the chain against the original where available and against
the current record. Legacy change descriptions remain legible on their own.

## Scientific composition

- Record concrete observations, comparisons and qualifications in the native
  evidence, episode and finding registries. A finding can supply optional
  `context_evidence_refs` for evidence that provides context without direct
  support. A conflict links existing findings. The view surfaces supporting,
  opposing, contextual and unassessed observations, with both roles retained
  when a record bears on both sides.
- Record mechanisms and rival hypotheses in native principle and hypothesis
  records, and condition the proposed mechanism on cases. Record candidate
  need–solution pairs and transfer contrasts using their canonical forms.
- Keep shared or unknown source origins visible. Evidence counts are record
  counts. The report never treats distinct URLs as independent origins.
- Record actions and their positive, negative and ambiguous consequences in
  the decision outcome. Use the existing research-local design gate before
  including criteria, alternatives, a selection or Fit Check assessments.
- Record method work in the existing analysis and companion receipts. A
  recorded method name does not assert execution or empirical validity.
  Simulation statuses are displayed separately from observations.

The HTML and index allowlist reportable fields and use the Frontier's outward
screening for citations, known private source material and identities.
The study workspace and original capture should remain private. Export shares
only with the audience authorized for the selected projection.

## Method and acceptance

The reader sequence starts with the recorded question and sets conclusions
beside their limits and supporting or opposing cases. The episode matrix
compares circumstances where the canonical state contains comparable cases.
Decision arguments expose their premises, rivals and what would change them.
When design is warranted, the report shows the current situation, proposed
outcome and the basis of the recorded research-local criteria. A Fit Check
judgment and evidence of real-world effect answer different questions.

Structural validity, source and claim review, independent human review and a
prospective test of research effectiveness are separate checks. Sample
research evaluation tasks and release gates are in the repository acceptance ledger.
