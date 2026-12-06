"""Autorisationsregler (rollebaseret + ejerskab).

Reglerne ligger i applikationslaget og ikke kun i API'et, så de gælder uanset hvordan
use casen kaldes (REST, CLI, tests) - "defense in depth" mod Broken Access Control
(OWASP A01).
"""

from application.exceptions import AuthorizationError
from domain.entities.event import Event
from domain.entities.user import User
from domain.enums import UserRole


def require_role(actor: User, *allowed: UserRole) -> None:
    if actor.role not in allowed:
        raise AuthorizationError()


def require_event_manager(actor: User, event: Event) -> None:
    """Admin må alt; en arrangør må kun ændre sine egne events."""
    if actor.role == UserRole.ADMIN:
        return
    if actor.role == UserRole.ORGANIZER and event.organizer_id == actor.id:
        return
    raise AuthorizationError("Du kan kun ændre events, du selv har oprettet")


def can_access_booking(actor: User, booking_user_id: int) -> bool:
    return actor.role == UserRole.ADMIN or actor.id == booking_user_id
