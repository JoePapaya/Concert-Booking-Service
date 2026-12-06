from sqlalchemy import select, update
from sqlalchemy.orm import Session

from application.ports import RefreshTokenRecord, RefreshTokenRepository
from domain.entities.user import User
from domain.exceptions import UserNotFoundError
from domain.repositories.user_repository import UserRepository
from domain.value_objects import Email, Name, PasswordHash
from infrastructure.orm_models.refresh_token_orm import RefreshTokenModel
from infrastructure.orm_models.user_orm import UserModel


def to_domain(model: UserModel) -> User:
    return User(
        id=model.id,
        name=Name(model.name),
        email=Email(model.email),
        password_hash=PasswordHash(model.password_hash),
        role=model.role,
    )


class PostgresUserRepository(UserRepository):
    def __init__(self, session: Session):
        self.session = session

    def _get_model(self, user_id: int) -> UserModel:
        model = self.session.get(UserModel, user_id)
        if model is None:
            raise UserNotFoundError(user_id)
        return model

    def get(self, user_id: int) -> User:
        return to_domain(self._get_model(user_id))

    def get_by_email(self, email: str) -> User | None:
        stmt = select(UserModel).where(UserModel.email == Email.normalize(email))
        model = self.session.scalars(stmt).first()
        return to_domain(model) if model else None

    def list(self, limit: int = 50, offset: int = 0) -> list[User]:
        stmt = select(UserModel).order_by(UserModel.id).limit(limit).offset(offset)
        return [to_domain(m) for m in self.session.scalars(stmt)]

    def add(self, user: User) -> User:
        model = UserModel(
            name=user.name.value,
            email=user.email.value,
            password_hash=user.password_hash.value,
            role=user.role,
        )
        self.session.add(model)
        self.session.flush()
        return to_domain(model)

    def update(self, user: User) -> User:
        model = self._get_model(user.id)
        model.name = user.name.value
        model.email = user.email.value
        model.password_hash = user.password_hash.value
        model.role = user.role
        self.session.flush()
        return user


class PostgresRefreshTokenRepository(RefreshTokenRepository):
    def __init__(self, session: Session):
        self.session = session

    def add(self, record: RefreshTokenRecord) -> None:
        self.session.add(
            RefreshTokenModel(
                jti=record.jti,
                user_id=record.user_id,
                expires_at=record.expires_at,
                revoked=record.revoked,
            )
        )
        self.session.flush()

    def get(self, jti: str) -> RefreshTokenRecord | None:
        model = self.session.scalars(
            select(RefreshTokenModel).where(RefreshTokenModel.jti == jti)
        ).first()
        if model is None:
            return None
        return RefreshTokenRecord(model.jti, model.user_id, model.expires_at, model.revoked)

    def revoke(self, jti: str) -> None:
        self.session.execute(
            update(RefreshTokenModel).where(RefreshTokenModel.jti == jti).values(revoked=True)
        )

    def revoke_all_for_user(self, user_id: int) -> None:
        self.session.execute(
            update(RefreshTokenModel)
            .where(RefreshTokenModel.user_id == user_id)
            .values(revoked=True)
        )
