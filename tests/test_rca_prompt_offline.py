#
# Copyright (C) 2026 Red Hat, Inc.
#
# Licensed under the Apache License, Version 2.0 (the "License"); you may
# not use this file except in compliance with the License. You may obtain
# a copy of the License at
#
#      http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS, WITHOUT
# WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied. See the
# License for the specific language governing permissions and limitations
# under the License.

"""Offline tests for the RCA prompt renderer.

``test_rca_prompt_integration.py`` verifies the RCA prompt against the real
DCI API, so it only runs with credentials and only covers the jobs it names.
These tests patch the DCI accessors and render the prompt from fixtures, so
the prompt's structure is verified on every run, offline.

Two kinds of assertions:

* structural invariants (section order, mandatory blocks, degradation paths),
  which must hold for every job;
* full-text snapshots for the standard prompt and the static fallback.

Regenerate the goldens after an intentional change::

    DCI_RCA_PROMPT_GOLDEN_UPDATE=1 pytest tests/test_rca_prompt_offline.py
"""

from __future__ import annotations

import os
from pathlib import Path

import pytest

from mcp_server.prompts import prompts as rca
from mcp_server.prompts.render import render_prompt

pytestmark = pytest.mark.unit

GOLDEN_DIR = Path(__file__).parent / "testdata" / "rca_prompt"

JOB_ID = "00000000-0000-0000-0000-000000000001"

# A standard job: no job-type tags, one must_gather, one PR-less URL.
STANDARD_METADATA = {
    "tags": ["daily", "install_type:abi"],
    "components": [
        {"type": "ocp", "name": "4.20.0-rc.1"},
        {"type": "ansible", "name": "dci-openshift-agent"},
    ],
    "pipeline_name": "openshift-vanilla",
    "status_reason": "TASK [dci-openshift-agent : Wait for install] failed",
    "status": "failure",
    "topic_name": "OCP-4.20",
    "url": "",
    "lab": "lab-a",
    "team": "team-a",
    "date": "2026-11-20",
}

STANDARD_FILES = [
    {"id": "f1", "name": "ansible.log", "mime": "text/plain", "size": 4096},
    {"id": "f2", "name": "logjuicer-abc.txt", "mime": "text/plain", "size": 512},
    {"id": "f3", "name": "ocp-events.txt", "mime": "text/plain", "size": 256},
    {
        "id": "f4",
        "name": "must_gather.tar.gz",
        "mime": "application/x-gzip",
        "size": 8192,
    },
    {"id": "f5", "name": "failed_task.txt", "mime": "text/plain", "size": 64},
    {"id": "f6", "name": "empty.log", "mime": "text/plain", "size": 0},
]


@pytest.fixture
def offline(monkeypatch):
    """Patch every DCI/network accessor used while rendering the prompt.

    Returns a callable so a test can override individual pieces (e.g. make the
    file listing fail) without re-patching the rest.
    """

    state = {
        "metadata": STANDARD_METADATA,
        "files": STANDARD_FILES,
        "staged": [],
        "staged_mg": [],
        "metadata_dump": False,
        "prs": [],
    }

    def apply(**overrides):
        state.update(overrides)
        monkeypatch.setattr(
            rca, "_fetch_job_metadata", lambda job_id: state["metadata"]
        )
        monkeypatch.setattr(rca, "_fetch_job_files", lambda job_id: state["files"])
        monkeypatch.setattr(
            rca, "_dump_job_metadata", lambda job_id: state["metadata_dump"]
        )
        monkeypatch.setattr(
            rca,
            "_autodownload_triage_files",
            lambda job_id, buckets: state["staged"],
        )
        monkeypatch.setattr(
            rca,
            "_autodownload_must_gather",
            lambda job_id, buckets: state["staged_mg"],
        )
        monkeypatch.setattr(rca, "_fetch_pr_dependencies", lambda url: state["prs"])
        return state

    return apply


def _golden(name: str, text: str) -> None:
    """Compare against, or record, the golden file for a scenario."""
    path = GOLDEN_DIR / f"{name}.md"
    text = (
        "<!-- Copyright (C) 2026 Red Hat, Inc.\n"
        "SPDX-License-Identifier: Apache-2.0 -->\n\n" + text
    )
    if os.environ.get("DCI_RCA_PROMPT_GOLDEN_UPDATE") == "1":
        path.write_text(text)
        return
    assert path.exists(), (
        f"missing golden {path}; regenerate with DCI_RCA_PROMPT_GOLDEN_UPDATE=1"
    )
    expected = path.read_text()
    if text != expected:  # keep the assertion message readable
        import difflib

        diff = "\n".join(
            difflib.unified_diff(
                expected.splitlines(),
                text.splitlines(),
                "golden",
                "rendered",
                lineterm="",
            )
        )
        pytest.fail(f"RCA prompt drifted from {path.name}:\n{diff}")


class TestStructure:
    """Invariants that must hold for any job, online or offline."""

    async def test_sections_are_ordered(self, offline):
        offline()
        text = await render_prompt("rca", dci_job_id=JOB_ID)

        markers = [
            "## Job Context",
            "## Available Files",
            "## Step 1: Evidence Gathering",
            "## Step 2: Root Cause Analysis using the 5 Whys Method",
            "## Step 3: Adversarial Challenge",
            "## Step 4: Report",
            "## Machine-readable summary",
        ]
        positions = [text.find(m) for m in markers]
        assert all(p >= 0 for p in positions), dict(
            zip(markers, positions, strict=True)
        )
        assert positions == sorted(positions), dict(
            zip(markers, positions, strict=True)
        )

    async def test_skipped_files_are_not_offered(self, offline):
        """failed_task.txt and zero-byte files must not be listed as available."""
        offline()
        text = await render_prompt("rca", dci_job_id=JOB_ID)
        inventory = text[text.index("## Available Files") : text.index("## Step 1")]

        assert "failed_task.txt" not in inventory
        assert "empty.log" not in inventory
        # ...but the file that was kept is still offered.
        assert "ansible.log" in inventory

    async def test_rendering_is_deterministic(self, offline):
        offline()
        first = await render_prompt("rca", dci_job_id=JOB_ID)
        second = await render_prompt("rca", dci_job_id=JOB_ID)
        assert first == second


class TestDegradation:
    """What the agent is told when evidence is missing or unstaged."""

    async def test_total_fetch_failure_falls_back_to_static(self, offline):
        offline(metadata=None, files=None)
        text = await render_prompt("rca", dci_job_id=JOB_ID)

        assert "## Job Context" not in text
        assert str(JOB_ID) in text  # the static prompt still names the job

    async def test_job_without_must_gather(self, offline):
        offline(files=[f for f in STANDARD_FILES if "must_gather" not in f["name"]])
        text = await render_prompt("rca", dci_job_id=JOB_ID)
        inventory = text[text.index("## Available Files") : text.index("## Step 1")]

        assert "ansible.log" in inventory
        assert "must_gather archives" not in inventory
        assert "MANDATORY — must_gather inspection" not in text

    async def test_file_listing_failure_is_stated(self, offline):
        offline(files=None)
        text = await render_prompt("rca", dci_job_id=JOB_ID)

        assert "_File list could not be pre-fetched." in text

    async def test_unstaged_files_point_at_file_ids(self, offline):
        offline(staged=[])
        text = await render_prompt("rca", dci_job_id=JOB_ID)

        assert "Download each file you need by its **file ID**" in text

    async def test_staged_files_point_at_disk(self, offline):
        offline(staged=["ansible.log", "logjuicer-abc.txt"])
        text = await render_prompt("rca", dci_job_id=JOB_ID)

        assert "pre-downloaded" in text
        assert f"/tmp/dci/{JOB_ID}/" in text

    async def test_must_gather_instructions_require_staged_dirs(self, offline):
        offline(staged_mg=[f"must_gather-{JOB_ID}"])
        text = await render_prompt("rca", dci_job_id=JOB_ID)

        assert "MANDATORY — must_gather inspection" in text
        assert f"/tmp/dci/{JOB_ID}/must_gather-{JOB_ID}/" in text


class TestGolden:
    """Full rendered prompt per scenario, diffed against a committed file."""

    async def test_standard_job(self, offline):
        offline()
        _golden("standard", await render_prompt("rca", dci_job_id=JOB_ID))

    async def test_degraded_render(self, offline):
        offline(metadata=None, files=None)
        _golden("static-fallback", await render_prompt("rca", dci_job_id=JOB_ID))
