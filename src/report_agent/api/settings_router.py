"""Settings API endpoints (replaces Profiles)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends

from report_agent.core.workbench_store import WorkbenchStore
from report_agent.services.deps import get_workbench

router = APIRouter(prefix="/api/settings", tags=["settings"])


@router.get("")
async def get_settings(
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    return workbench.get_settings()


@router.put("")
async def update_settings(
    payload: dict[str, Any],
    workbench: WorkbenchStore = Depends(get_workbench),
) -> dict[str, Any]:
    return workbench.update_settings(payload)
