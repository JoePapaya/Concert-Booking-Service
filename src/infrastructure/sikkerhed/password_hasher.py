import bcrypt

from application.ports import PasswordHasher
from domain.value_objects import Password, PasswordHash


class BcryptPasswordHasher(PasswordHasher):
    """bcrypt: langsom, saltet hash-funktion designet til adgangskoder.

    "Cost factor" (rounds) styrer hvor langsom den er: 12 rounds ≈ 2^12 iterationer.
    Det gør brute force mod en lækket database dyrt. I tests sænkes rounds for hastighed.
    Bemærk: bcrypt bruger kun de første 72 bytes - derfor begrænses adgangskoder til
    72 bytes i API-valideringen.
    """

    def __init__(self, rounds: int = 12):
        self.rounds = rounds

    def hash(self, password: Password) -> PasswordHash:
        hashed = bcrypt.hashpw(password.value.encode("utf-8"), bcrypt.gensalt(rounds=self.rounds))
        return PasswordHash(hashed.decode("utf-8"))

    def verify(self, plain_password: str, password_hash: PasswordHash) -> bool:
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"), password_hash.value.encode("utf-8")
            )
        except ValueError:
            # Ugyldigt hash-format eller for lang adgangskode -> aldrig et match.
            return False
