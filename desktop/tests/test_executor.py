from __future__ import annotations

from typing import Any

import pytest

from desktop.executor import (
    ApiError,
    AuthenticationError,
    DesktopExecutor,
    ExecutorError,
    SUPPORTED_CAPABILITIES,
    UnsupportedCapability,
)
