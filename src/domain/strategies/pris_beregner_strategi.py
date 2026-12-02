"""Strategy pattern til prisberegning.

Hver strategi indkapsler én prisregel bag et fælles interface. Use casen kender kun
`PrisBeregningStrategi` og kan derfor få en hvilken som helst regel injiceret
(Open/Closed-princippet: nye regler kræver ingen ændring i eksisterende kode).
"""

from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from decimal import Decimal

from domain.value_objects import to_money


class PrisBeregningStrategi(ABC):
    navn: str = "abstract"

    @abstractmethod
    def beregn_pris(
        self, base_pris: Decimal | float, booking_dato: datetime, event_start: datetime
    ) -> Decimal:
        """Returnerer prisen pr. billet."""


class StandardPrisStrategi(PrisBeregningStrategi):
    navn = "standard"

    def beregn_pris(self, base_pris, booking_dato, event_start) -> Decimal:
        return to_money(base_pris)


class TidligBookingRabatStrategi(PrisBeregningStrategi):
    """20 % rabat ved booking mindst 14 dage før eventet."""

    navn = "early_bird"
    RABAT = Decimal("0.80")
    MINIMUM_DAGE = 14

    def beregn_pris(self, base_pris, booking_dato, event_start) -> Decimal:
        tid_til_event = event_start - booking_dato
        if tid_til_event.days >= self.MINIMUM_DAGE:
            return to_money(to_money(base_pris) * self.RABAT)
        return to_money(base_pris)


class SidsteMinutTillaegStrategi(PrisBeregningStrategi):
    """10 % tillæg ved booking mindre end 24 timer før eventet (dynamisk prissætning)."""

    navn = "last_minute"
    TILLAEG = Decimal("1.10")
    GRAENSE = timedelta(hours=24)

    def beregn_pris(self, base_pris, booking_dato, event_start) -> Decimal:
        if event_start - booking_dato < self.GRAENSE:
            return to_money(to_money(base_pris) * self.TILLAEG)
        return to_money(base_pris)


_STRATEGIER: dict[str, type[PrisBeregningStrategi]] = {
    cls.navn: cls
    for cls in (StandardPrisStrategi, TidligBookingRabatStrategi, SidsteMinutTillaegStrategi)
}


def vaelg_pris_strategi(navn: str) -> PrisBeregningStrategi:
    """Simpel factory der vælger strategi ud fra konfiguration (fx miljøvariabel)."""
    try:
        return _STRATEGIER[navn]()
    except KeyError:
        gyldige = ", ".join(sorted(_STRATEGIER))
        raise ValueError(f"Ukendt prisstrategi '{navn}'. Gyldige: {gyldige}") from None
