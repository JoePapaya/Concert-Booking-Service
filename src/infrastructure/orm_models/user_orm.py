from sqlalchemy import Enum as SQLEnum
from sqlalchemy import Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from domain.enums import UserRole
from infrastructure.database import Base


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(200), nullable=False)
    email: Mapped[str] = mapped_column(String(320), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[UserRole] = mapped_column(
        # native_enum=False -> VARCHAR + CHECK constraint. Gør det let at tilføje roller
        # senere uden at skulle ALTER'e en PostgreSQL ENUM-type.
        SQLEnum(
            UserRole,
            native_enum=False,
            length=20,
            values_callable=lambda e: [m.value for m in e],
            name="user_role",
            create_constraint=True,
        ),
        nullable=False,
        default=UserRole.CUSTOMER,
    )
