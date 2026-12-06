from application.authorization import require_can_change_role, require_role
from application.ports import PasswordHasher
from application.unit_of_work import UnitOfWork
from domain.entities.user import User
from domain.enums import UserRole
from domain.exceptions import EmailAlreadyExistsError
from domain.value_objects import Email, Name, Password


class RegisterUserUseCase:
    """Offentlig brugeroprettelse. Rollen er ALTID customer (forhindrer at en angriber
    opretter sig selv som admin - "mass assignment", OWASP A01/API6)."""

    def __init__(self, uow: UnitOfWork, password_hasher: PasswordHasher):
        self.uow = uow
        self.password_hasher = password_hasher

    def execute(self, name: str, email: str, password: str) -> User:
        user_name = Name(name)
        user_email = Email(email)
        user_password = Password(password)
        with self.uow:
            if self.uow.users.get_by_email(user_email.value) is not None:
                raise EmailAlreadyExistsError(user_email.value)
            user = User(
                id=None,
                name=user_name,
                email=user_email,
                password_hash=self.password_hasher.hash(user_password),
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
        require_can_change_role(actor, user_id, new_role)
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
        user_email = Email(email)
        with self.uow:
            existing = self.uow.users.get_by_email(user_email.value)
            if existing is not None:
                if existing.role != UserRole.ADMIN:
                    existing.change_role(UserRole.ADMIN)
                    self.uow.users.update(existing)
                    self.uow.commit()
                return existing
            user = self.uow.users.add(
                User(
                    None,
                    Name(name),
                    user_email,
                    self.password_hasher.hash(Password(password)),
                    UserRole.ADMIN,
                )
            )
            self.uow.commit()
            return user
