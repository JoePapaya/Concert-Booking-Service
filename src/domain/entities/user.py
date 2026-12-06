from domain.enums import UserRole
from domain.value_objects import Email, Name, PasswordHash


class User:
    """Entitet: en bruger af systemet.

    Reglerne for de enkelte værdier ligger i value objects (`Name`, `Email`,
    `PasswordHash`), så en User kun kan oprettes med allerede gyldige værdier.
    Entiteten selv håndterer identitet, rolle og tilstandsændringer.

    Bemærk at domænet kun kender til *hashet* adgangskode - aldrig klartekst.
    """

    def __init__(
        self,
        id: int | None,
        name: Name,
        email: Email,
        password_hash: PasswordHash,
        role: UserRole = UserRole.CUSTOMER,
    ):
        self._id = id
        self._name = name
        self._email = email
        self._password_hash = password_hash
        self._role = UserRole(role)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def name(self) -> Name:
        return self._name

    @property
    def email(self) -> Email:
        return self._email

    @property
    def password_hash(self) -> PasswordHash:
        return self._password_hash

    @property
    def role(self) -> UserRole:
        return self._role

    @property
    def is_admin(self) -> bool:
        return self._role == UserRole.ADMIN

    def update(self, name: Name, email: Email) -> None:
        self._name = name
        self._email = email

    def change_role(self, new_role: UserRole) -> None:
        self._role = UserRole(new_role)

    def change_password_hash(self, new_hash: PasswordHash) -> None:
        self._password_hash = new_hash

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, User):
            return NotImplemented
        if self._id is None or other._id is None:
            return self is other
        return self._id == other._id

    def __hash__(self) -> int:
        return hash(("User", self._id)) if self._id is not None else id(self)

    def __repr__(self) -> str:
        # Password-hash udelades bevidst fra repr, så den ikke havner i logs.
        return f"User(id={self._id!r}, email={self._email.value!r}, role={self._role})"
