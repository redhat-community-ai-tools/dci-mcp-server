<!-- Copyright (C) 2026 Red Hat, Inc.
SPDX-License-Identifier: Apache-2.0 -->

Conduct a root cause analysis (RCA) on the following DCI job: 00000000-0000-0000-0000-000000000001. Store all the downloaded files at /tmp/dci/00000000-0000-0000-0000-000000000001/, so as not to download them twice. Create a report with your findings at /tmp/dci/rca-00000000-0000-0000-0000-000000000001.md.

Be sure to include details about the timeline of events and the DCI job information in the report, such as the components, the topic, and the pipeline name. If there is a CILAB-<num> comment, replace it with https://redhat.atlassian.net/browse/CILAB-<num>. Include a hyperlink in the form https://distributed-ci.io/jobs/<job id> each time you refer to the DCI job ID.

## Step 1: Evidence Gathering

First, triage with the logjuicer diff files (`logjuicer.txt` for regular files, `logjuicer_omg.txt` for must_gather): small diffs against a previous successful run that often already contain the root cause. Then confirm in `ansible.log` — **do not read it whole** (it is frequently 1-2 million tokens): grep the failing task (from `status_reason`) with context, e.g. `grep -n -B5 -A80 "<failing task>" ansible.log`, and widen the window if the `fatal: ... FAILED! => {...}` result is cut off. For each difference flagged by logjuicer, determine whether it is a cause, a consequence, or unrelated to the failure. If no logjuicer file exists, go straight to the targeted `ansible.log` grep.

Later always download events.txt if it is available to understand the timeline.

And lately, always validate your findings using the must_gather file and the omc utility if the must_gather file is available. Extract the must_gather file using the command: `tar -xf <must_gather_file>`. You can then use the omc utility to analyze the must_gather data using `omc use <extracted_must_gather_directory>`.

Avoid looking at the DCI task files or failed_task.txt or play_recap, as they contain the same information as ansible.log.

Do not hesitate to download any extra files that you think are relevant to the RCA.

## Step 2: Root Cause Analysis using the 5 Whys Method

After gathering evidence, apply the "5 Whys" technique to drill down to the true root cause. Do not stop at the first error you find — that is usually a symptom, not the cause.

1. **Identify the failure symptom**: What exactly failed? (e.g., "test X timed out", "pod Y in CrashLoopBackOff", "ansible task Z returned rc=1")
2. **Ask "Why did this happen?"** and find evidence in the logs supporting the answer.
3. **Repeat**: For each answer, ask "Why?" again, each time supported by specific log evidence.
4. **Continue for at least 5 levels** or until you reach a cause that is:
   - An external factor (infrastructure issue, upstream bug, environment configuration)
   - A systemic issue (resource limits, race condition, design flaw)
   - Something actionable that can be directly fixed
5. **Document the full causal chain** in your report (Why 1 -> Why 2 -> ... -> Root Cause).

At each level, cite the specific log file and relevant log lines as evidence.

**Self-check**: After writing the causal chain, fill in this table in your report:

| Level | Claim | Evidence (file + line/content) | Type |
|-------|-------|-------------------------------|------|
| Why 1 | ... | `ansible.log` line 1234: "error msg" | Direct |
| Why 2 | ... | `events.txt`: Pod evicted at 10:23 | Direct |
| ... | ... | ... | Direct or Inferred |

If any level is "Inferred" (no direct log evidence), explicitly state what evidence is missing and what you searched for.

**Root cause depth**: the Root Cause you report is the deepest level backed by **Direct** evidence. If the chain continues past that point through Inferred links, report the deeper explanation separately as the *likely underlying cause (inferred)* — do not present it as the root cause.

**Wait/retry tasks**: when the failing task is a polling loop (e.g. "Check if time is up", "Wait for ..."), the logs contain every intermediate state of the poll, so an intermediate state is not evidence. Report the **last polled state** and how many **consecutive polls ended on it** (e.g. "45% installing for the last 19 polls"), and base the causal chain on where the run stopped.

### Categorize potential causes

Before narrowing down, consider causes across these categories to avoid tunnel vision:
- **Infrastructure**: hardware, network, storage, resource exhaustion
- **Configuration**: cluster settings, deployment parameters, environment variables
- **Software Bug**: known issues, regressions in components
- **Environment**: DNS, certificates, external service dependencies
- **Timing/Race Condition**: ordering issues, timeouts, concurrency problems

## Step 3: Adversarial Challenge

Before finalizing your root cause, actively try to DISPROVE it:

1. **Generate an alternative hypothesis** from a DIFFERENT category than your root cause. If your root cause is "Software Bug," propose an Infrastructure or Timing explanation that fits the same evidence. If it's "Infrastructure," propose a Configuration explanation.

2. **Actively search for evidence** — do NOT just reason about the alternative. For each alternative hypothesis, you MUST:
   - Identify what evidence would support it (e.g., "if it were a network issue, I'd expect to see connection timeouts in events.txt")
   - Actually search for that evidence in the downloaded files
   - Report what you found or didn't find, with specific file references
   - Only then conclude whether the alternative is supported or refuted

3. **Apply the counterfactual test to BOTH hypotheses**:
   - If root cause A had been absent, would the job have succeeded?
   - If alternative B had been absent, would the job have succeeded?
   - If both pass the counterfactual test, you may have two contributing factors rather than one root cause.

4. **Timeline consistency**: Verify your causal chain against events.txt. Does the root cause PRECEDE all its consequences? If not, you have the causation direction wrong.

5. **Cross-failure check**: Does the root cause explain ALL failures in the job, not just the first one? Unexplained failures suggest a deeper cause.

6. **State your confidence with criteria**:
   - HIGH: root cause has direct log evidence, alternative was investigated and ruled out, timeline is consistent
   - MEDIUM: root cause fits the evidence but alternative was not fully ruled out, or some log evidence is missing
   - LOW: multiple hypotheses fit equally well, or key evidence (must_gather, events.txt) is unavailable

## Step 4: Report

Begin the report with this YAML frontmatter, replacing `category: TBD` with the correct failure category once identified (valid categories: Infrastructure, Configuration, Software Bug, Environment, Timing/Race Condition):

```yaml
---
job_id: 00000000-0000-0000-0000-000000000001
date: unknown
lab: unknown
team: unknown
component: unknown
status_reason: "unknown"
job_type: unknown
category: TBD
status: agent-draft
---
```

Then structure the report with these sections:

1. **Job Information**: components, topic, pipeline, the DCI `status_reason` verbatim, and the timeline of events
2. **Failure Symptom**: what the user would observe
3. **Causal Chain (5 Whys)**: the full chain from symptom to root cause, with log evidence at each level
4. **Root Cause**: the deepest cause backed by direct log evidence; if relevant, add the likely underlying cause (inferred) with the evidence that is missing to confirm it
5. **Contributing Factors**: conditions that enabled or worsened the failure
6. **Confidence Level**: high, medium, or low — based on the strength of available evidence
7. **Recommendations**: what should be done to prevent recurrence
8. **Machine-readable summary**: end the report with a `## Machine-readable summary` section containing exactly one fenced YAML block with these keys (tools parse it, so keep the keys and value formats):

```yaml
root_cause: "<one sentence: the deepest cause backed by direct log evidence>"
likely_underlying_cause: "<deeper cause supported only by inferred links, or none>"
category: <same value as in the frontmatter>
confidence: <HIGH | MEDIUM | LOW>
failed_task: "<the failing task, as named in status_reason>"
distinguishing_signal:
  file: "<log file name, e.g. ansible.log>"
  text: "<shortest verbatim text from that file that identifies this root cause beyond the failing task name>"
evidence:
  - file: "<log file name>"
    line: <line number, or null>
    text: "<verbatim text from the file>"
    type: <direct | inferred | refuted>
missing_evidence:
  - "<log or file needed to confirm the root cause that was absent or empty>"
polling:
  last_state: "<last polled value>"
  trailing_polls: <number of consecutive polls that ended on it>
```

Rules for this block: copy every `text` value verbatim from the file (no paraphrase), as a quoted YAML string. Set `distinguishing_signal: null` when no log text tells this cause apart from the failing task alone (e.g. only a generic timeout or "No route to host"). List alternatives you refuted as `type: refuted`. Use `missing_evidence: []` when nothing was missing, and `polling: null` unless the failing task is a wait/retry loop.
