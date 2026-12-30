<!-- Copyright (C) 2026 Red Hat, Inc.
SPDX-License-Identifier: Apache-2.0 -->

Conduct a root cause analysis (RCA) on DCI job [00000000-0000-0000-0000-000000000001](https://distributed-ci.io/jobs/00000000-0000-0000-0000-000000000001).

Store all downloaded files at `/tmp/dci/00000000-0000-0000-0000-000000000001/` to avoid re-downloading.
Create a report at `/tmp/dci/rca-00000000-0000-0000-0000-000000000001.md`.

## Job Context

| Field | Value |
|-------|-------|
| **Job ID** | [00000000-0000-0000-0000-000000000001](https://distributed-ci.io/jobs/00000000-0000-0000-0000-000000000001) |
| **Status** | failure |
| **Pipeline** | openshift-vanilla |
| **Topic** | OCP-4.20 |
| **Job type** | standard |
| **Tags** | daily, install_type:abi |
| **Components** | ocp:4.20.0-rc.1, ansible:dci-openshift-agent |
| **URL** | none |

**Status reason** (use this to locate the failure point in ansible.log):
```
TASK [dci-openshift-agent : Wait for install] failed
```

## Available Files

Below are the files attached to this job, organized by investigation priority. Use the **file ID** to download each file.


### 1. Entry Point: ansible.log

Authoritative full run log, but large — **do not read it whole**. After triaging logjuicer, grep the failing task from `status_reason` with context (see Step 1).

  - `ansible.log` (id: `f1`, 4 KB, text/plain)

### 2. Logjuicer diffs and component diffs (read these first)

Small diffs vs the last successful run — read these before `ansible.log` for cheap triage; they often already contain the root cause. Note: logjuicer echoes `status_reason` (its presence is not independent evidence) and may include noise or leaked secrets, so confirm findings against `ansible.log`. `diff-jobs.txt` shows component differences (OCP, RPM, git).

  - `logjuicer-abc.txt` (id: `f2`, 0 KB, text/plain)

### 3. must_gather archives

Cluster state snapshots. Extract with `tar -xf <file>` and inspect with `omc use <extracted_dir>`.

  - `must_gather.tar.gz` (id: `f4`, 8 KB, application/x-gzip)

### 4. Event logs

Kubernetes events timeline. Use to verify causal ordering.

  - `ocp-events.txt` (id: `f3`, 0 KB, text/plain)

## Step 1: Evidence Gathering

Download each file you need by its **file ID** from the list above, storing it under `/tmp/dci/00000000-0000-0000-0000-000000000001/`.

**Do not read `ansible.log` in full** — it is frequently 1-2 million tokens. Investigate in this order:

1. **Start from `status_reason`** (in the Job Context above): it names the failing task and is the most reliable pointer to where the run failed.
2. **Triage with logjuicer** (`logjuicer*.txt`, and `logjuicer_omg*.txt` for must_gather) when present: these are small diffs against the last successful run and often already contain the root cause. Caveats: logjuicer echoes `status_reason` verbatim (its mere presence is not independent evidence) and may include noise or leaked secrets — treat it as a lead and confirm against `ansible.log`.
3. **Read the failing block in `ansible.log` with context** — locate it, then read a generous window; do not ingest the whole file and do not rely on the matched line alone. An Ansible failure spans the `TASK [role : name]` header through the `fatal: [host]: FAILED! => {...}` result that carries the real error/`stdout`:
   - locate: `grep -n "<failing task from status_reason>" /tmp/dci/00000000-0000-0000-0000-000000000001/ansible.log`
   - read context: `grep -n -B5 -A80 "<failing task>" /tmp/dci/00000000-0000-0000-0000-000000000001/ansible.log`
   - if the `fatal:`/`FAILED!` result or its `stdout`/`msg` is cut off, widen the window (increase `-A`, or read further); if the task name matches many times (per-host or retries), narrow by grepping `fatal:` / `FAILED!` near it.
4. **For each difference flagged by logjuicer**, determine whether it is a **cause**, a **consequence**, or **unrelated** to the failure.
5. **Fallbacks**: if no logjuicer file exists, go straight to the targeted `ansible.log` grep. If the failing task is censored (`no_log: true`), escalate to `logjuicer_omg.txt`, `events.txt`, and the must_gather archives (`omc`).

**MANDATORY — must_gather inspection:**
You MUST inspect ALL must_gather archives listed above. Do NOT skip this step.
1. Download each must_gather archive using its file ID.
2. Extract it: `tar -xf <file>`
3. Inspect with: `omc use <extracted_dir>`
Then investigate:
- Use `omc` to investigate cluster state as **primary evidence** in your causal chain, not just for verification. Check:
   - Node conditions and resource usage (`omc get nodes -o wide`, `omc describe node`)
   - Pod status across namespaces (`omc get pods -A`, focus on failing/pending/evicted pods)
   - ClusterOperator health (`omc get co`)
   - Any resources specific to the failure mode (see job-type guidance above)
- Integrate must_gather findings directly into your 5 Whys causal chain — cite `omc` output as evidence alongside log files.

must_gather captures cluster state at a point in time. Use it to find evidence that **supports or refutes** your hypotheses, not just to confirm what the logs already told you.

**Avoid** looking at DCI task files, `failed_task.txt`, or `play_recap` — they duplicate ansible.log content.

Do not hesitate to read any extra files from the "Other files" or "Supporting files" sections that may be relevant (download them by file ID if not already present).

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
date: 2026-11-20
lab: lab-a
team: team-a
component: 4.20.0-rc.1
status_reason: "TASK [dci-openshift-agent : Wait for install] failed"
job_type: standard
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
