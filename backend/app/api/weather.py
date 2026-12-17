from fastapi import APIRouter

from app.schemas.weather import ColdOutlookOut
from app.services import weather

router = APIRouter(prefix="/weather", tags=["cold-wave radar"])


@router.get("/cold-outlook", response_model=ColdOutlookOut)
def cold_outlook():
    """Cold-Wave Radar: each supported city's night-time low forecast, read with IMD's
    cold-wave criteria, most severe first. Public: city-level weather only.

    The source follows the WEATHER setting: the live Open-Meteo forecast, the bundled demo
    scenario, or none (typical January lows). A failed live request falls back and says why.
    """
    return weather.cold_outlook()
