from dataclasses import dataclass

from domain.exceptions import EmptyNameError


@dataclass(frozen=True)
class Name:
    """Et navn, der aldrig er tomt. Gemmes uden omkringliggende mellemrum."""

    value: str

    def __post_init__(self):
        if not self.value or self.value.strip() == "":
            raise EmptyNameError(self.value)
        object.__setattr__(self, "value", self.value.strip())

    def __str__(self) -> str:
        return self.value
