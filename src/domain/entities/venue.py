from domain.exceptions import CapacityError, EmptyAddressError, EmptyNameError


class Venue:
    """Entitet: et spillested. Identificeres ved sit id."""

    def __init__(self, id: int | None, name: str, address: str, capacity: int):
        self._id = id
        # Genbruger valideringslogikken ved oprettelse og opdatering
        self._validate_and_set(name, address, capacity)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def address(self) -> str:
        return self._address

    @property
    def capacity(self) -> int:
        return self._capacity

    def update(
        self, name: str, address: str, capacity: int, largest_event_capacity: int = 0
    ) -> None:
        """Opdaterer venue'et og validerer, at ændringerne overholder reglerne.

        `largest_event_capacity` er kapaciteten på det største event på venue'et (hentes
        af use casen). Venue'et må ikke skrumpe, så et eksisterende event ikke længere passer.
        """
        if capacity < largest_event_capacity:
            raise CapacityError(
                capacity,
                f"Kapaciteten ({capacity}) er mindre end et eksisterende events "
                f"kapacitet ({largest_event_capacity})",
            )
        self._validate_and_set(name, address, capacity)

    def ensure_can_host(self, event_capacity: int) -> None:
        """Et event kan ikke have flere pladser, end venue'et har."""
        if event_capacity > self._capacity:
            raise CapacityError(
                event_capacity,
                f"Eventets kapacitet ({event_capacity}) overstiger venue'ets kapacitet "
                f"({self._capacity})",
            )

    def _validate_and_set(self, name: str, address: str, capacity: int) -> None:
        if not name or name.strip() == "":
            raise EmptyNameError(name)
        if not address or address.strip() == "":
            raise EmptyAddressError(address)
        if capacity < 1:
            raise CapacityError(capacity)

        self._name = name.strip()
        self._address = address.strip()
        self._capacity = capacity

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Venue):
            return NotImplemented
        if self._id is None or other._id is None:
            return self is other
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(("Venue", self._id)) if self._id is not None else id(self)

    def __repr__(self) -> str:
        return f"Venue(id={self._id!r}, name={self._name!r}, capacity={self._capacity})"
