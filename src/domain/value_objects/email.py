import re
from dataclasses import dataclass

from domain.exceptions import InvalidEmailError

# Enkel, bevidst "rummelig" kontrol. Den grundige validering sker i API-laget (EmailStr),
# domænet sikrer blot invarianten "en e-mail er altid plausibel og normaliseret".
_EMAIL_PATTERN = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


@dataclass(frozen=True)
class Email:
    """En gyldig e-mailadresse, altid gemt normaliseret (trimmet og med små bogstaver)."""

    value: str

    def __post_init__(self):
        if not self.value or not _EMAIL_PATTERN.match(self.value.strip()):
            raise InvalidEmailError(self.value)
        object.__setattr__(self, "value", Email.normalize(self.value))

    @staticmethod
    def normalize(raw: str) -> str:
        """Normaliserer uden at validere - bruges til opslag (fx ved login), hvor en
        ugyldig e-mail blot skal give "ikke fundet" og ikke en valideringsfejl."""
        return raw.strip().lower()

    def __str__(self) -> str:
        return self.value
