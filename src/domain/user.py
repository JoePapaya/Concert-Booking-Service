import re

from domain.enums import UserRole
from domain.exceptions import EmptyNameError, InvalidEmailError

# Enkel, bevidst "rummelig" kontrol. Den grundige validering sker i API-laget (EmailStr),
# domænet sikrer blot invarianten "en bruger har altid en plausibel e-mail".
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class User:
    """Entitet: en bruger af systemet.

    Bemærk at domænet kun kender til *hashet* adgangskode - aldrig klartekst.
    """

    def __init__(
        self,
        id: int | None,
        name: str,
        email: str,
        password_hash: str,
        role: UserRole = UserRole.CUSTOMER,
    ):
        self._id = id
        self._password_hash = password_hash
        self._role = UserRole(role)
        self._validate_and_set(name, email)

    @property
    def id(self) -> int | None:
        return self._id

    @property
    def name(self) -> str:
        return self._name

    @property
    def email(self) -> str:
        return self._email

    @property
    def password_hash(self) -> str:
        return self._password_hash

    @property
    def role(self) -> UserRole:
        return self._role

    @property
    def is_admin(self) -> bool:
        return self._role == UserRole.ADMIN

    def update(self, name: str, email: str) -> None:
        self._validate_and_set(name, email)

    def change_role(self, new_role: UserRole) -> None:
        self._role = UserRole(new_role)

    def change_password_hash(self, new_hash: str) -> None:
        self._password_hash = new_hash

    @staticmethod
    def normalize_email(email: str) -> str:
        return email.strip().lower()

    def _validate_and_set(self, name: str, email: str) -> None:
        if not name or name.strip() == "":
            raise EmptyNameError(name)
        if not email or not _EMAIL_PATTERN.match(email.strip()):
            raise InvalidEmailError(email)

        self._name = name.strip()
        self._email = self.normalize_email(email)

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
        return f"User(id={self._id!r}, email={self._email!r}, role={self._role})"
