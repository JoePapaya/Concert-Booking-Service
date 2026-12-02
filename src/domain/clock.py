"""Tidshjælpere for domænet.

Alle tidspunkter i domænet er tidszone-bevidste (UTC). Det undgår fejl ved
sammenligning af "naive" og "aware" datetimes og gør løsningen uafhængig af,
hvilken tidszone cloud-serveren kører i.
"""

from collections.abc import Callable
from datetime import UTC, datetime

Clock = Callable[[], datetime]


def utc_now() -> datetime:
    return datetime.now(UTC)


def ensure_utc(value: datetime) -> datetime:
    """Gør en datetime tidszone-bevidst. Naive datetimes tolkes som UTC."""
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)
