from application.authorization import require_role
from application.exceptions import AuthorizationError
from application.ports import PasswordHasher
from application.unit_of_work import UnitOfWork
from domain.entities.user import User
from domain.enums import UserRole
from domain.exceptions import EmailAlreadyExistsError


class RegisterUserUseCase:
    """Offentlig brugeroprettelse. Rollen er ALTID customer (forhindrer at en angriber
    opretter sig selv som admin - "mass assignment", OWASP A01/API6)."""

    def __init__(self, uow: UnitOfWork, password_hasher: PasswordHasher):
        self.uow = uow
        self.password_hasher = password_hasher

    def execute(self, name: str, email: str, password: str) -> User:
        email = User.normalize_email(email)
        with self.uow:
            if self.uow.users.get_by_email(email) is not None:
                raise EmailAlreadyExistsError(email)
            user = User(
                id=None,
                name=name,
                email=email,
                password_hash=self.password_hasher.hash(password),
                role=UserRole.CUSTOMER,
            )
            user = self.uow.users.add(user)
            self.uow.commit()
            return user


class ListUsersUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, limit: int = 50, offset: int = 0) -> list[User]:
        require_role(actor, UserRole.ADMIN)
        with self.uow:
            return self.uow.users.list(limit=limit, offset=offset)


class ChangeUserRoleUseCase:
    def __init__(self, uow: UnitOfWork):
        self.uow = uow

    def execute(self, actor: User, user_id: int, new_role: UserRole) -> User:
        require_role(actor, UserRole.ADMIN)
        if actor.id == user_id and new_role != UserRole.ADMIN:
            # Forhindrer at den sidste admin ved en fejl låser sig selv ude.
            raise AuthorizationError("Du kan ikke fjerne din egen admin-rolle")
        with self.uow:
            user = self.uow.users.get(user_id)
            user.change_role(new_role)
            self.uow.users.update(user)
            # Eksisterende sessioner indeholder den gamle rolle -> tilbagekald dem.
            self.uow.refresh_tokens.revoke_all_for_user(user_id)
            self.uow.commit()
            return user


class EnsureAdminUseCase:
    """Bootstrapper en admin-bruger ved opstart (fra miljøvariabler), hvis den mangler."""

    def __init__(self, uow: UnitOfWork, password_hasher: PasswordHasher):
        self.uow = uow
        self.password_hasher = password_hasher

    def execute(self, name: str, email: str, password: str) -> User:
        email = User.normalize_email(email)
        with self.uow:
            existing = self.uow.users.get_by_email(email)
            if existing is not None:
                if existing.role != UserRole.ADMIN:
                    existing.change_role(UserRole.ADMIN)
                    self.uow.users.update(existing)
                    self.uow.commit()
                return existing
            user = self.uow.users.add(
                User(None, name, email, self.password_hasher.hash(password), UserRole.ADMIN)
            )
            self.uow.commit()
            return user
