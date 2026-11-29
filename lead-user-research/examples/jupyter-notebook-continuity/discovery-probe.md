# Search probe for hosted notebook continuity

**SIMULATED_ESTIMATE.** This is a model-generated pathway hypothesis, written after the initial issue sweep and before the targeted follow-up below. It represents no human interview or empirical observation.

**Scenario.** A researcher closes their laptop during an hours-long run on a resource-limited shared hub. In one case the kernel stays alive and only the browser loses output. In a second case the operator's server lifetime policy terminates the process. An external execution worker could outlive the interactive server and write progress to durable storage. Alternatively, keeping the interactive server alive could solve the second case if background activity is measured accurately and resource cost stays acceptable. With neither adaptation, the user may rerun, leave the browser connected, or move the run elsewhere.

**Clue to test.** Search operator and advanced-analog forums for a dated report of someone running notebook work outside the interactive server lifecycle. Search for a separate execution worker or durable job identifier and ask whether an ordinary disconnected server was actually culled. A process-in-terminal workaround with no surviving server evidence is a weaker observation. A controlled case of continuous execution, durable output and acceptable cost on an ordinary appropriately configured user server would undercut the need for a separate worker.

**Limits.** If a source describes only a prototype, suggested tool, or process started in another shell, record that status and carry the missing end-to-end outcome forward.
