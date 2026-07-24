from sqlalchemy import Column, Integer, String, ForeignKey, Table, Numeric, DateTime, func
from sqlalchemy.orm import relationship
from app.database.session import Base

# Bảng trung gian
role_permissions = Table(
    "role_permissions",
    Base.metadata,
    Column("role_id", Integer, ForeignKey("roles.id"), primary_key=True),
    Column("permission_id", Integer, ForeignKey("permissions.id"), primary_key=True)
)

class Permission(Base):
    __tablename__ = "permissions"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)

class Role(Base):
    __tablename__ = "roles"
    id = Column(Integer, primary_key=True)
    name = Column(String(50), unique=True)
    permissions = relationship("Permission", secondary=role_permissions, lazy="joined")

class User(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True)
    username = Column(String(50), unique=True)
    password = Column(String(50))
    status = Column(String(20))
    role_id = Column(Integer, ForeignKey("roles.id"))
    role = relationship("Role", lazy="joined")

class Book(Base):
    __tablename__ = "books"
    id = Column(Integer, primary_key=True)
    title = Column(String(100))
    author = Column(String(100))
    price = Column(Integer)


class Order(Base):
    __tablename__ = "orders"

    id = Column(String(50), primary_key=True)
    user_id = Column(Integer, nullable=False, index=True)
    book_id = Column(Integer, nullable=False, index=True)
    quantity = Column(Integer, nullable=False, default=1)
    total_price = Column(Numeric(10, 2), nullable=False)
    status = Column(String(20), default="PAID")
    created_at = Column(DateTime(timezone=True), server_default=func.now())