from fastapi import APIRouter, Body
from typing import Optional, Dict
from pydantic import BaseModel

router = APIRouter(prefix="/api/simulation", tags=["simulation"])

# In-memory storage for the active simulation alert
# In a real app, this would be a database or a websocket broadcast
active_alert: Dict[str, Optional[dict]] = {"current": None}

class SimulationAlert(BaseModel):
    stock_code: str
    status: str
    message: str

@router.post("/alert")
async def trigger_alert(alert: SimulationAlert):
    """Trigger a mock market volatility alert."""
    active_alert["current"] = alert.dict()
    return {"status": "success", "alert": active_alert["current"]}

@router.get("/check")
async def check_alert():
    """Poll for the current active simulation alert."""
    alert = active_alert["current"]
    # We clear the alert after it's been fetched once to simulate a push
    # This way the frontend only sees it once
    active_alert["current"] = None
    return {"alert": alert}
