from app.config import Settings
from app.providers.base import OccupancyProvider
from app.providers.simulated import SimulatedProvider
from app.providers.warsaw import WarsawOpenDataProvider


def build_provider(settings: Settings) -> OccupancyProvider:
    if settings.data_provider == "warsaw":
        return WarsawOpenDataProvider(settings)
    return SimulatedProvider()
