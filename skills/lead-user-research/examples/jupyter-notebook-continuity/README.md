# Jupyter notebook continuity

**Historical public desk study · SCOUT · INVESTIGATE**

A notebook can lose its live outputs while the computation keeps running. It can also lose unsaved edits, or lose the computation when its user server is shut down. Dated public reports through May 31, 2023 support following up on run continuity and testing these failure modes separately. They leave the size of the target users' benefit and the suitability of any particular fix open. The example's historical cutoff, population and decision are research choices.

[Decision Brief](study/outputs/decision-brief.md) · [Source registry](study/sources.json) · [Search log](study/search_log.json) · [Hypothesis checks](study/hypotheses.json)

## What the search changed

| Route | What the sources show | Consequence for the study |
|---|---|---|
| Start with the user's symptom | In 2015 a Keras user described a running job whose progress disappeared after the browser page was closed and reopened. A 2016 reply described the same symptom with NumPy. A 2019 remote-testing reporter described scripts that could take days. [Original issue and replies](https://github.com/jupyter/jupyter/issues/83) · [Remote-testing issue](https://github.com/jupyter/notebook/issues/4822) | Use the browser's live progress as the dated comparison baseline. Those reports establish that the symptom occurred in particular settings. |
| Follow a referral to what someone used | A July 2020 reply linked to a workaround discussion. Following that link revealed a Keras user's report of adopting CSV progress logging and a different PyTorch user's report of logging both to standard output and to a file, at the cost of inline images. The Keras user also recommended periodic CSV or text writes in March 2023. [Cross-reference](https://github.com/jupyter/notebook/issues/4822#issuecomment-664521908) · [Keras adoption](https://github.com/jupyter/jupyter/issues/83#issuecomment-667314789) · [PyTorch tradeoff](https://github.com/jupyter/jupyter/issues/83#issuecomment-671007933) · [Dated Keras reply](https://github.com/jupyter/jupyter/issues/83#issuecomment-1450460626) | Record two actor episodes in one shared discovery branch. The Keras user's two threads supply one episode. Keep adoption and reported tradeoff distinct from measured recovery or time saved. |
| Look for changes that did less than expected | The testing reporter said they lacked time to try the suggested workaround and had moved testing away from notebooks. A separate autosave incident involved a notebook on disk that was two days out of date. A different frontend kept a remote session alive but became unable to execute after laptop sleep. [Testing follow-up](https://github.com/jupyter/notebook/issues/4822#issuecomment-665455011) · [Autosave incident](https://github.com/jupyter/notebook/issues/4508) · [VS Code incident](https://github.com/microsoft/vscode-jupyter/issues/1654) | The workaround had a visible setup barrier in one report. The reporter's reason for switching and the contents of the file in the VS Code episode remain unknown. |
| Test a model-generated clue | The [simulation probe](discovery-probe.md) separated a vanished browser from a terminated server. A targeted follow-up led from a Lab culling thread to a dated report with a cull log and the operator's account of active overnight terminal work. The Jupyter forum search for terminal-session tools produced no eligible example of a worker surviving a server cull. [Lab thread](https://github.com/jupyterlab/jupyterlab/issues/6893) · [Operator issue and cull log](https://github.com/jupyterhub/zero-to-jupyterhub-k8s/issues/2244) | An active terminal process inside the same server was insufficient in one documented deployment. Keep a full server termination in the follow-up test alongside ordinary reconnect. |
| Seek an advanced analog outside the issue referrals | In August 2018 Netflix engineers reported scheduled notebook execution through Papermill without a notebook server for the runner, with isolated outputs in object storage for inspection and debugging. They described a migration in progress. [Netflix engineering account](https://netflixtechblog.com/scheduling-notebooks-348e6c14cfd6) | Separate execution and durable outputs were in reported use in a specialized workflow. Transfer requires checking whether interactive users need the same output fidelity, runtime state and low setup burden. |

A further failure check distinguished reopening a notebook pane with the browser still alive from a full page reload. The pane workaround was reported for the former. A May 2023 server-side proposal sought to retain runtime state across reloads and a project member acknowledged its demonstration at JupyterCon. The demo prompted upstream discussion. Evidence of deployment or personal benefit was missing from the dated artifacts used here. [Pane workaround](https://github.com/jupyter/jupyter/issues/83#issuecomment-1501180570) · [Server proposal](https://github.com/jupyter-server/jupyter_server/issues/1274) · [Demo acknowledgement](https://github.com/jupyter-server/jupyter_server/issues/1274#issuecomment-1545259263)

The model clue entered after the initial issue sweep and before the targeted operator search. It changed the follow-up query and the test boundary. The operator report and log supplied the observation. A different forum hit described a scheduler case dated March 2025 and was excluded by checking the actual posting date. The team-authored Netflix article is an independent search route for an analog, with the Jupyter format as a common technology. Neither route estimates how widespread the need was. [Excluded forum thread](https://discourse.jupyter.org/t/keep-juypterhub-running-in-background/33742)

## Qualification

| Episode | LU1 advancement relative to the dated baseline | LU2 unusually high expected benefit | Disposition |
|---|---|---|---|
| Keras progress logging | Adopted a callback that writes metrics outside the launching notebook. | Adoption shows setup effort. The sources give insufficient detail about the actor's interruption frequency or recovery outcomes. | Follow-up candidate |
| Remote PyTorch logging | Set up text output to a file alongside standard output. | Described the interruption as critical and accepted loss of inline images. The record gives no recurrence, recovery outcome or cost for the actor. | Follow-up candidate |
| Server execution-state demonstration | Demonstrated work on a server-side response to frontend-bound runtime state. | Engineering investment was apparent. Personal need or unusual benefit in adopting workflows remains unverified. | Technical lead |
| Scheduled notebook platform | Ran notebooks independently of an interactive server and kept durable output artifacts. | The team reported platform investment, workflow use for inspection and debugging, and an ongoing migration involving 10,000 scheduled jobs. | Qualified in its scheduled-work context. Interactive transfer remains open. |

## Decision boundary

In the historical exercise, recommend a two-week follow-up with two independently recruited remote workflows and one managed-hub operator. Reconstruct three to five interruption events. Check the saved document, browser connection, kernel and server lifetime, output recovered, work rerun and setup or resource cost. Include a case where ordinary reconnect provides acceptable recovery. Escalate only if consequential gaps and unusually strong benefit recur across unrelated target workflows. Close or narrow the inquiry if losses are explained by document saving or one culling configuration. The [follow-up record](follow-up.md) lists each phase’s contribution and what to collect from an actual interruption.

## Reproduce and inspect

The [comparison case](comparison/case.json) uses nine pinned, curator-written public-source paraphrases. It preserves issue provenance and the selected dates, and it omits much of each thread. Its four assigned workflows receive the same catalog and budget of four source opens, 500 words, three nominations and two refutations. The case caps discovery work after source curation. The operator log and scheduled-work analog above were found after the comparison corpus was pinned and sit outside it. The case supplies no held-out outcome. The [repository comparison harness](https://github.com/mattlane66/planning-skills-for-agents-and-humans/pull/192) documents the access and review controls.

### Four-arm result

Every arm used R02, R03, R04 and R09, with four opens and 429 words each.
Two blinded model reviewers evaluated 16 claims. They agreed that the PyTorch
logger was a qualifying nomination in the comparison's limited corpus and
that the Keras callback lacked actor-specific evidence of unusually high benefit.
The full desk study keeps the PyTorch case as a candidate pending recurrence,
recovery and cost evidence. These judgments are scoped differently.

| Arm | Nominations accepted by both | Refutations accepted by both | Refutation disagreements |
|---|---:|---:|---:|
| A. Conventional method | 1 of 2 | 2 of 2 | 0 |
| B. Conventional method with generic AI brainstorming | 1 of 2 | 0 of 2 | 2 |
| C. Structured simulation | 1 of 2 | 1 of 2 | 1 |
| D. Adaptive controller | 1 of 2 | 0 of 2 | 2 |

All four investigators were model sessions. Arm A followed conventional search
instructions. Use of separate sessions and a blind packet does not establish
human independence or independence across model training data. The fixed catalog
led all four arms to the same sources. Several refutations were phrased as the
claim to refute, which the raters adjudicated differently from a statement of
the observed contradiction. Keep this design flaw visible in the score. Arm D
also opened its first source after a Phase A block. It corrected the hypothesis
registry before the next open and used the controller for its remaining three.
The controller then routed analog inspection, need–solution search, and analog
inspection. D is a descriptive run with a protocol deviation.

The pilot did not measure model calls, tokens, cost or equal elapsed time. It
did not lock eligible outcome predictions or collect human ratings. The earlier
bicycle pilot and this pilot give two descriptive domains with different designs.
Neither establishes a comparative efficacy advantage. The [machine score](comparison/score.json)
preserves the acceptance and disagreement counts. The [review receipt](comparison/review-receipt.json) preserves the locked claims, source-open records and separate reviewer dispositions. One reviewer used the term insufficient for four claims. These four labels were mapped to the harness value UNKNOWN for scoring.

From the repository root:

```bash
python lead-user-research/scripts/validate_study.py \
  lead-user-research/examples/jupyter-notebook-continuity/study
python lead-user-research/scripts/render_decision_brief.py \
  lead-user-research/examples/jupyter-notebook-continuity/study
python lead-user-research/scripts/research_frontier.py \
  lead-user-research/examples/jupyter-notebook-continuity/study
python evals/lead-user-comparison/compare.py catalog \
  --case lead-user-research/examples/jupyter-notebook-continuity/comparison/case.json
python evals/lead-user-comparison/compare.py score \
  --receipt lead-user-research/examples/jupyter-notebook-continuity/comparison/review-receipt.json
```
