"""Pure admission policy; host telemetry must come from a trusted adapter."""
from dataclasses import dataclass
import math

@dataclass(frozen=True)
class HostState:
    available_bytes: int
    cpu_percent: float
    cad_busy: bool
    interactive_busy: bool
    age_seconds: float

def admission(state):
    if not isinstance(state, HostState):
        return "missing_telemetry"
    if (type(state.available_bytes) is not int or state.available_bytes < 0
        or type(state.cad_busy) is not bool or type(state.interactive_busy) is not bool
        or not isinstance(state.cpu_percent, (int, float))
        or not isinstance(state.age_seconds, (int, float))
        or not math.isfinite(state.cpu_percent) or not math.isfinite(state.age_seconds)
        or not 0 <= state.cpu_percent <= 100 or not 0 <= state.age_seconds <= 30):
        return "invalid_telemetry"
    if state.interactive_busy or state.cad_busy:
        return "foreground_priority"
    if state.available_bytes < 2 * 1024**3:
        return "low_memory"
    if state.cpu_percent >= 60:
        return "high_cpu"
    return "eligible"
