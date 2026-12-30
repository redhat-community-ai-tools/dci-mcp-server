# DCI MCP Server - Change Log

## [2026-12-30]

### Dependencies

- Refresh Python dependencies, including FastMCP 4.2.12 and MCP 2.4.1. Both container images now use uv 0.14.0.

### Fixes

- Set the MCP `isError` flag for failed tool operations across all integrations and return structured case data from `get_support_case`.
- Use the Red Hat Case Management v3 API to retrieve support cases, comments, and attachment metadata.

## [2026-11-19]

### Improvements

- DCI failures now reach the agent with their cause: `search_dci_jobs` kept only "Failed to list jobs." and dropped the service's `error`, and a non-JSON body (a gateway or proxy HTML error page) was reported as the bare "Expecting value: line 1 column 1". Errors now name the HTTP status and quote the body, so a transient outage can be told from bad credentials

## [2026-11-17]

### Improvements

- `/dci/rca`: pre-download triage files, the job metadata and must_gather in SSE/HTTP mode too when `DCI_DOWNLOAD_DIR_SHARED=true` says the download directory is shared with the MCP client (e.g. a volume mounted in both containers)

## [2026-09-08]

### Improvements

- `/dci/rca`: cut token cost by no longer reading `ansible.log` whole. The prompt now guides a hybrid triage (status_reason → logjuicer → targeted `ansible.log` grep with context)
- `/dci/rca`: pre-download triage files (ansible.log, logjuicer, junit, events, diff-jobs) to `/tmp/dci/<job_id>/` at render time (stdio only)
- `/dci/rca`: download and extract must_gather archives at render time into `/tmp/dci/<job_id>/<archive>/` (wrapper dir stripped, ready for `omc use`), so the agent no longer spends time downloading and untarring them mid-investigation
- `/dci/rca`: dump the full DCI job record to `/tmp/dci/<job_id>/job-metadata.json` at render time so the agent can query components, tags, jobstates, keys_values, and results with `jq` without extra API calls
- Add `DCIJobService.get_job(job_id)` returning the full embedded job record

## [2026-07-03]

### New Features

- Add `add_jira_issue_link` tool: create typed links between Jira tickets (e.g., "Blocks", "Clones", "Duplicates")
- Add `list_jira_issue_link_types` tool: discover available link types for the Jira instance

## [2026-06-07]

### New Features

- Add prompt rendering CLI (`python -m mcp_server.prompts` / `dci-render-prompt`) for debugging and inspecting MCP prompts outside the server
- Add `render_prompt()` and `list_prompts()` library functions in `mcp_server/prompts/render.py`
- Add integration tests for RCA prompt dynamic section selection using real DCI job IDs, verifying correct job-type guidance (ACM, ZTP, upgrade, day2, SNO, standard)

## [2026-05-06]

### New Features

- Add `search_jira_child_tickets` tool: traverses a 2-level Jira parent-child hierarchy (e.g. TELCOSTRAT → Epics → Stories) in a single call, returning leaf tickets with full ancestry context. Auto-paginates all three levels.

## [2026-04-05]

### Improvements

- Clarify `search_dci_jobs` response shape, `total` (int or Elasticsearch-style object), and pagination (limit/offset are request-only). Server instructions now distinguish job search totals from `_meta.count` on other tools.
- Integration test `test_job_search_total_field_shape` asserts the live DCI analytics response includes `total` in a supported shape; when `total` is a dict, optional `relation` must be `eq` or `gte` if present.
- `search_dci_jobs` docs explain `total.relation` (`eq` exact vs `gte` lower bound) and pagination when `gte`.

## [2026-04-02]

### Improvements

- Add Jira write tools: `create_jira_ticket`, `update_jira_ticket`, `add_jira_comment`, and `list_jira_transitions`
- Jira write operations are disabled by default; set `JIRA_WRITE_ENABLED=true` to enable

## [2026-02-27]

### Improvements

- Add `get_github_pr_diff` tool to retrieve per-file diffs/patches for GitHub pull requests
- `get_jira_ticket` now includes custom fields in the response under a `custom_fields` key with human-readable field names

### Bug Fixes

- Fix crash in `get_jira_ticket` when changelog entries have no author

## [2026-02-18]

### Improvements

- When DCI credentials are not set, the server no longer fails at startup; DCI tools are simply omitted so Jira- or GitHub-only usage is possible.

## [2026-01-27]

### Improvements

- Simplified prompt implementations to use FastMCP's modern API (direct string returns instead of PromptMessage/TextContent wrappers)

### Dependencies

- Updated all project dependencies to their latest versions:
  - black: 25.1.0 → 26.1.0
  - ruff: 0.12.8 → 0.14.14
  - pytest: 8.4.1 → 9.0.2
  - fastapi: 0.116.1 → 0.128.0
  - fastmcp: 2.11.3 → 2.14.4
  - mcp: 1.12.4 → 1.26.0
  - pydantic: 2.11.7 → 2.12.5
  - isort: 6.0.1 → 7.0.0
  - cryptography: 45.0.6 → 46.0.3
  - dciclient: 4.1.0.post202509100810 → 4.1.0.post202510221005
  - google-api-python-client: 2.181.0 → 2.188.0
  - uvicorn: 0.35.0 → 0.40.0
  - pre-commit: 4.3.0 → 4.5.1
  - And many other dependency updates

## [2025-11-21]

### Improvements

- Restored `query_dci_teams` and `query_dci_remotecis` tools that were previously removed

## [2025-09-15] - 0.3.0

### Improvements

- Use the search API
- Removed most of the tools as the search API is now covering everything

### Dependencies

- Updated dciclient dependency to version 4.1.0 or higher (to get access to the search API)

## [2025-09-10] - 0.2.0

### Improvements

- Add new Google drive tools to convert MarkDown files to Google docs

## [2025-08-12]

### Dependencies

- Updated all project dependencies to their latest versions:
  - fastmcp: 2.10.6 → 2.11.3
  - fastapi: 0.104.0 → 0.116.1
  - uvicorn: 0.24.0 → 0.35.0
  - pytest: 7.0.0 → 8.4.1
  - pytest-asyncio: 0.21.0 → 1.1.0
  - pytest-mock: 3.10.0 → 3.14.1
  - pre-commit: 4.2.0 → 4.3.0
  - ruff: 0.12.5 → 0.12.8
  - bandit: 1.7.8 → 1.8.6
  - detect-secrets: 1.4.0 → 1.5.0
  - types-python-dateutil: 2.9.0.20250708 → 2.9.0.20250809

### Improvements

- Standardized all query tools to use `fields` parameter instead of `only_fields` for consistency across the codebase.
- Updated parameter type from `list[str] | None` to `list[str]` for better type safety.
- Changed default behavior: empty list `[]` now returns no fields, instead of `None` returning no fields.

## [2025-08-05]

### Bug Fixes

- Fixed `query_dci_components` tool by using the correct `component.base.list` method instead of the non-existent `component.list` method.
- Fixed `query_dci_files` tool by using the correct `job.list_files()` method instead of `dci_file.list()` to properly query files for a specific job.
- Fixed JSON parsing errors in `query_dci_files` tool by improving error handling and response structure validation.
- Fixed `test_file_download_tools` integration test to correctly access file ID from the response structure.

### Improvements

- Replaced `list_dci_components` with `query_dci_components` using the same advanced query language model as `query_dci_jobs`.
- Replaced `list_dci_products` with `query_dci_products` using the same advanced query language model as `query_dci_jobs`.
- Replaced `list_dci_teams` with `query_dci_teams` using the same advanced query language model as `query_dci_jobs`.
- Replaced `list_dci_pipelines` with `query_dci_pipelines` using the same advanced query language model as `query_dci_jobs`.
- Replaced `list_dci_files` with `query_dci_files` using the same advanced query language model as `query_dci_jobs`.
- Enhanced `query_dci_topics` with field filtering capabilities to match other query tools.
- Removed individual `get_dci_*` tools for products, teams, topics, pipelines, and files in favor of query-based tools.
- Added `query_dci_remotecis` tool for querying remote CI labs with advanced query language.

## [2025-08-04]

### Improvements

- `query_dci_jobs` MCP tool can now filter non needed fields.

## [2025-07-29]

### Tests

- Added comprehensive integration tests for all MCP tools in `tests/integration_test.py`

### Bootstrap

Used https://github.com/redhat-ai-tools/prow-mcp-server as the starting point to create an MCP server for the DCI API.
