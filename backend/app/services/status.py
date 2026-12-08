"""Business rules for colour-coded availability (blue / amber / red on the map)."""

from app.schemas import Status

FILLING_BELOW = 0.30  # share of free spaces
FULL_BELOW = 0.10


def classify(free_spaces: int, capacity: int) -> Status:
    if capacity <= 0:
        return "unknown"
    share_free = free_spaces / capacity
    if share_free < FULL_BELOW:
        return "full"
    if share_free < FILLING_BELOW:
        return "filling"
    return "available"
