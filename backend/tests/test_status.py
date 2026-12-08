import pytest

from app.services.status import classify


@pytest.mark.parametrize(
    ("free", "capacity", "expected"),
    [
        (120, 150, "available"),
        (45, 150, "available"),
        (34, 200, "filling"),
        (12, 200, "full"),
        (0, 100, "full"),
        (5, 0, "unknown"),
    ],
)
def test_classify(free: int, capacity: int, expected: str) -> None:
    assert classify(free, capacity) == expected
