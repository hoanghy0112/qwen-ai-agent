"""Deprecated — simulation alert endpoints were moved to the CRM API.

See `qwen-ai-crm/apps/api/src/simulation/` for the current implementation.
This module is kept only to surface a clear error if anything still tries
to import the old router.
"""

raise ImportError(
    "app.routers.simulation has been removed. "
    "Simulation alert endpoints now live in the CRM API under "
    "`apps/api/src/simulation/` (POST /simulation/alert, GET /simulation/check)."
)
