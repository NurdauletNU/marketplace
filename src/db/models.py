import uuid
from datetime import datetime, date
from typing import Optional, List
from sqlmodel import SQLModel, Field, Relationship, Column
from sqlalchemy.dialects import postgresql as pg

class User(SQLModel, table=True):
    __tablename__ = "users"
    uid: uuid.UUID = Field(sa_column = Column(pg.UUID, nullable = False, primary_key = True, default = uuid.uuid4))
    username: str =  Field(sa_column = Column(pg.VARCHAR(50), nullable = False, unique = True, index = True))
    email: str = Field(sa_column = Column(pg.VARCHAR(100), nullable = False, unique = True, index = True))
    phone_number: Optional[str] = Field(sa_column = Column(pg.VARCHAR(20), nullable = True, unique = True, index = True))
    first_name: str = Field(sa_column = Column(pg.VARCHAR(50), nullable = False, index = True))
    last_name: str = Field(sa_column = Column(pg.VARCHAR(50), nullable = False, index = True))
    is_active: bool = Field(default=True, nullable=False)
    role: str = Field(sa_column = Column(pg.VARCHAR(20), nullable = False, server_default = "user"))
    is_verified: bool = Field(default = False)
    password_hash: str = Field(sa_column = Column(pg.VARCHAR(255), nullable = False), exclude = True)
    created_at: datetime = Field(sa_column = Column(pg.TIMESTAMP, default = datetime.now))
    update_at: datetime = Field(sa_column = Column(pg.TIMESTAMP, default = datetime.now, onupdate = datetime.now))
    seller_profile: Optional["SellerProfile"] = Relationship(back_populates = "user", sa_relationship_kwargs = {"uselist": False})
    addresses: List["UserAddresses"] = Relationship(back_populates = "user")
    cart: Optional["Cart"] = Relationship(back_populates = "user", sa_relationship_kwargs = {"uselist": False})
    orders: List["Order"] = Relationship(back_populates = "user")

    def __repr__(self):
        return f"<User {self.username}>"

class UserAddresses(SQLModel, table=True):
    __tablename__ = "user_addresses"
    uid: uuid.UUID = Field(sa_column = Column(pg.UUID, nullable = False, primary_key = True, default = uuid.uuid4))
    user_uid: uuid.UUID = Field(foreign_key = "users.uid", sa_column = Column(pg.UUID, nullable = False))
    country: str = Field(max_length=100)
    city: str = Field(max_length=100)
    street: str = Field(max_length=255)
    building: str = Field(max_length=50)

    apartment: Optional[str] = Field(
        default=None,
        max_length=50
    )

    postal_code: Optional[str] = Field(
        default=None,
        max_length=20
    )

    is_default: bool = Field(default=False)

    user: "User" = Relationship(back_populates="addresses")

    def __repr__(self):
        return f"<UserAddresses {self.street}, {self.city}, {self.country}>"


class SellerProfile(SQLModel, table=True):
    __tablename__ = "seller_profiles"
    uid: uuid.UUID = Field(sa_column = Column(pg.UUID, nullable = False, primary_key = True, default = uuid.uuid4))
    user_uid: uuid.UUID = Field(foreign_key = "users.uid", unique = True, index = True, sa_column = Column(pg.UUID, nullable = False))
    company_name: str = Field(max_length=255)

    tax_number: str = Field(
        max_length=50,
        unique=True
    )

    description: Optional[str] = Field(default=None)

    is_approved: bool = Field(default=False)
    is_active: bool = Field(default=True)
    created_at: datetime = Field(sa_column = Column(pg.TIMESTAMP, default = datetime.now))
    user: "User" = Relationship(back_populates="seller_profile", sa_relationship_kwargs = {"uselist": False})
    stores: List["Store"] = Relationship(back_populates="seller_profile")


    def __repr__(self):
        return f"<SellerProfile {self.company_name}>"

    
