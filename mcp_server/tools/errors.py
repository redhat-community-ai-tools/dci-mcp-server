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

"""Report tool failures through MCP while preserving their JSON error text."""

import json
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from fastmcp.exceptions import ToolError


@contextmanager
def report_tool_errors(**details: Any) -> Iterator[None]:
    """Translate service and validation exceptions at the tool boundary."""
    try:
        yield
    except ToolError:
        raise
    except Exception as exc:
        raise ToolError(json.dumps({**details, "error": str(exc)}, indent=2)) from exc


def raise_for_dci_error(result: dict[str, Any], collection: str) -> None:
    """DCI collection queries can return an error document instead of raising."""
    if "error" in result or ("message" in result and collection not in result):
        raise ToolError(json.dumps(result, indent=2))
