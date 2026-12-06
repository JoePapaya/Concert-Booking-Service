"""Factory pattern: samler al logik omkring *oprettelse* af en gyldig Booking ét sted.

Fabrikken er ren domænelogik (ingen database/IO). Den:
  1. tjekker at eventet ikke er startet,
  2. validerer antal billetter,
  3. beregner prisen via den injicerede prisstrategi (Strategy pattern),
  4. reserverer billetterne på eventet (kapacitetstjek),
  5. genererer et unikt bookingnummer,
og returnerer en ny, endnu ikke persisteret Booking.
"""

import secrets

from domain.clock import Clock, utc_now
from domain.entities.booking import Booking
from domain.entities.event import Event
from domain.exceptions import EventAlreadyStartedError
from domain.strategies.pris_beregner_strategi import PrisBeregningStrategi


class BookingFactory:
    def __init__(self, pris_strategi: PrisBeregningStrategi, clock: Clock = utc_now):
        self._pris_strategi = pris_strategi
        self._clock = clock

    def create_booking(self, event: Event, user_id: int, quantity: int) -> Booking:
        now = self._clock()
        if event.has_started(now):
            raise EventAlreadyStartedError(event.id)

        unit_price = self._pris_strategi.beregn_pris(
            base_pris=event.ticket_price.amount,
            booking_dato=now,
            event_start=event.start_time,
        )

        booking = Booking(
            id=None,
            booking_number=self.generate_booking_number(),
            assigned_event=event.id,
            assigned_user=user_id,
            quantity=quantity,  # valideres af Booking (1..MAX)
            unit_price=unit_price,
            booking_date=now,
        )
        # Reserver først når bookingen er gyldig, så eventet ikke ændres ved valideringsfejl.
        event.reserve_tickets(quantity)
        return booking

    @staticmethod
    def generate_booking_number() -> str:
        # Kryptografisk tilfældigt og ikke-gætbart (i modsætning til fortløbende numre).
        return f"BK-{secrets.token_hex(4).upper()}"
