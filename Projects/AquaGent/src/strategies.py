"""Strategy interface from Lab 5 §7.2, delegating to the preserved models."""
from typing import Protocol
from .model import Inputs, fog_water_liters, mof_water_liters, ENERGY_RATE_KWH
class ForecastStrategy(Protocol):
    method: str
    def predict(self, data: Inputs, hours: int, probability: float) -> float: ...
class FogStrategy:
    method = 'Fog Collector'
    def predict(self, data, hours, probability): return fog_water_liters(data, hours, probability)
class MOFStrategy:
    method = 'MOF Collector'
    def predict(self, data, hours, probability): return mof_water_liters(data, hours)
STRATEGIES = {s.method:s for s in (FogStrategy(),MOFStrategy())}
def forecast(method,data,hours,probability):
    return STRATEGIES[method].predict(data,hours,probability)
