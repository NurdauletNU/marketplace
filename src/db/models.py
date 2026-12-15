import uuid
from datetime import datetime, timezone
from decimal import Decimal
from enum import Enum
from typing import List, Optional

from sqlalchemy import CheckConstraint, DateTime, Index, UniqueConstraint, text
from sqlalchemy.dialects import postgresql as pg
from sqlalchemy.ext.mutable import MutableDict
from sqlmodel import Field, Relationship, SQLModel


# --------------------------------------------------------------------------
# Хелперы
# --------------------------------------------------------------------------
def utcnow() -> datetime:
    return datetime.now(timezone.utc)


# Все даты храним с часовым поясом (timestamptz)
TZ = DateTime(timezone=True)

# Деньги: NUMERIC(14, 2)
MONEY = pg.NUMERIC(14, 2)


class UserRole(str, Enum):
    USER = "user"
    SELLER = "seller"
    ADMIN = "admin"


class OrderStatus(str, Enum):
    PENDING = "pending"
    PAID = "paid"
    PROCESSING = "processing"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class SellerOrderStatus(str, Enum):
    PENDING = "pending"
    CONFIRMED = "confirmed"
    SHIPPED = "shipped"
    DELIVERED = "delivered"
    CANCELLED = "cancelled"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    AUTHORIZED = "authorized"
    PAID = "paid"
    FAILED = "failed"
    REFUNDED = "refunded"


class ShipmentStatus(str, Enum):
    PENDING = "pending"
    IN_TRANSIT = "in_transit"
    DELIVERED = "delivered"
    RETURNED = "returned"
    FAILED = "failed"


def in_check(column: str, enum_cls: type[Enum]) -> str:
    """Строит SQL-выражение: column IN ('a', 'b', ...)."""
    values = ", ".join(f"'{e.value}'" for e in enum_cls)
    return f"{column} IN ({values})"


# --------------------------------------------------------------------------
# Пользователи
# --------------------------------------------------------------------------
class User(SQLModel, table=True):
    __tablename__ = "users"

    __table_args__ = (
        CheckConstraint(in_check("role", UserRole), name="ck_user_role"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    username: str = Field(max_length=50, unique=True, index=True)
    email: str = Field(max_length=100, unique=True, index=True)
    phone_number: Optional[str] = Field(
        default=None, max_length=20, unique=True, index=True
    )
    first_name: str = Field(max_length=50, index=True)
    last_name: str = Field(max_length=50, index=True)

    role: str = Field(
        default=UserRole.USER.value,
        max_length=20,
        sa_column_kwargs={"server_default": UserRole.USER.value},
    )
    is_active: bool = Field(default=True)
    is_verified: bool = Field(default=False)

    password_hash: str = Field(max_length=255, exclude=True)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    seller_profile: Optional["SellerProfile"] = Relationship(
        back_populates="user",
        sa_relationship_kwargs={"uselist": False},
    )
    addresses: List["UserAddress"] = Relationship(
        back_populates="user", cascade_delete=True
    )
    cart: Optional["Cart"] = Relationship(
        back_populates="user",
        sa_relationship_kwargs={"uselist": False},
        cascade_delete=True,
    )
    orders: List["Order"] = Relationship(back_populates="user")

    def __repr__(self):
        return f"<User {self.username}>"


class UserAddress(SQLModel, table=True):
    __tablename__ = "user_addresses"

    __table_args__ = (
        # у одного пользователя только один адрес по умолчанию
        Index(
            "uq_user_default_address",
            "user_uid",
            unique=True,
            postgresql_where=text("is_default"),
        ),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    user_uid: uuid.UUID = Field(
        foreign_key="users.uid", ondelete="CASCADE", index=True
    )

    recipient_name: str = Field(max_length=150)
    recipient_phone: str = Field(max_length=20)

    country: str = Field(max_length=100)
    city: str = Field(max_length=100)
    street: str = Field(max_length=255)
    building: str = Field(max_length=50)
    apartment: Optional[str] = Field(default=None, max_length=50)
    postal_code: Optional[str] = Field(default=None, max_length=20)

    is_default: bool = Field(default=False)

    user: "User" = Relationship(back_populates="addresses")

    def __repr__(self):
        return f"<UserAddress {self.street}, {self.city}, {self.country}>"


# --------------------------------------------------------------------------
# Продавцы и магазины
# --------------------------------------------------------------------------
class SellerProfile(SQLModel, table=True):
    __tablename__ = "seller_profiles"

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    user_uid: uuid.UUID = Field(
        foreign_key="users.uid", ondelete="CASCADE", unique=True, index=True
    )

    company_name: str = Field(max_length=255)
    tax_number: str = Field(max_length=50, unique=True)
    description: Optional[str] = Field(default=None)

    is_approved: bool = Field(default=False)
    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    user: "User" = Relationship(
        back_populates="seller_profile",
        sa_relationship_kwargs={"uselist": False},
    )
    stores: List["Store"] = Relationship(back_populates="seller_profile")

    def __repr__(self):
        return f"<SellerProfile {self.company_name}>"


class Store(SQLModel, table=True):
    __tablename__ = "stores"

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    seller_profile_uid: uuid.UUID = Field(
        foreign_key="seller_profiles.uid", ondelete="RESTRICT", index=True
    )

    name: str = Field(max_length=255)
    description: Optional[str] = Field(default=None)
    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    seller_profile: "SellerProfile" = Relationship(back_populates="stores")
    products: List["Product"] = Relationship(back_populates="store")
    seller_orders: List["SellerOrder"] = Relationship(back_populates="store")

    def __repr__(self):
        return f"<Store {self.name}>"


# --------------------------------------------------------------------------
# Каталог
# --------------------------------------------------------------------------
class Category(SQLModel, table=True):
    __tablename__ = "categories"

    __table_args__ = (
        # защита от самой простой петли; глубокие циклы проверяйте в коде
        CheckConstraint(
            "parent_uid IS NULL OR parent_uid <> uid",
            name="ck_category_not_own_parent",
        ),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    name: str = Field(max_length=150, index=True)
    slug: str = Field(max_length=180, unique=True, index=True)
    description: Optional[str] = Field(default=None)

    parent_uid: Optional[uuid.UUID] = Field(
        default=None,
        foreign_key="categories.uid",
        ondelete="RESTRICT",
        index=True,
    )

    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)

    parent: Optional["Category"] = Relationship(
        back_populates="children",
        sa_relationship_kwargs={"remote_side": "Category.uid"},
    )
    children: List["Category"] = Relationship(back_populates="parent")
    products: List["Product"] = Relationship(back_populates="category")


class Brand(SQLModel, table=True):
    __tablename__ = "brands"

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    name: str = Field(max_length=150, unique=True, index=True)
    slug: str = Field(max_length=180, unique=True, index=True)
    description: Optional[str] = Field(default=None)
    logo_url: Optional[str] = Field(default=None, max_length=500)

    is_active: bool = Field(default=True)
    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)

    products: List["Product"] = Relationship(back_populates="brand")


class Product(SQLModel, table=True):
    __tablename__ = "products"

    __table_args__ = (
        UniqueConstraint("store_uid", "slug", name="uq_product_store_slug"),
        CheckConstraint("price >= 0", name="ck_product_price_positive"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    store_uid: uuid.UUID = Field(
        foreign_key="stores.uid", ondelete="RESTRICT", index=True
    )
    category_uid: uuid.UUID = Field(
        foreign_key="categories.uid", ondelete="RESTRICT", index=True
    )
    brand_uid: Optional[uuid.UUID] = Field(
        default=None,
        foreign_key="brands.uid",
        ondelete="SET NULL",
        index=True,
    )

    name: str = Field(max_length=255, index=True)
    slug: str = Field(max_length=255)
    description: Optional[str] = Field(default=None)

    price: Decimal = Field(sa_type=MONEY)
    currency: str = Field(default="KZT", max_length=3)

    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    store: "Store" = Relationship(back_populates="products")
    category: "Category" = Relationship(back_populates="products")
    brand: Optional["Brand"] = Relationship(back_populates="products")
    variants: List["ProductVariant"] = Relationship(
        back_populates="product", cascade_delete=True
    )
    images: List["ProductImage"] = Relationship(
        back_populates="product", cascade_delete=True
    )


class ProductVariant(SQLModel, table=True):
    __tablename__ = "product_variants"

    __table_args__ = (
        CheckConstraint("stock >= 0", name="ck_variant_stock_positive"),
        CheckConstraint(
            "price IS NULL OR price >= 0", name="ck_variant_price_positive"
        ),
        UniqueConstraint("product_uid", "sku", name="uq_variant_product_sku"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    product_uid: uuid.UUID = Field(
        foreign_key="products.uid", ondelete="CASCADE", index=True
    )

    sku: str = Field(max_length=100, index=True)

    # MutableDict отслеживает изменения внутри словаря (attributes["color"] = ...)
    attributes: dict = Field(
        default_factory=dict,
        sa_type=MutableDict.as_mutable(pg.JSONB()),
    )

    # если None, используется цена товара
    price: Optional[Decimal] = Field(default=None, sa_type=MONEY)
    stock: int = Field(default=0)

    is_active: bool = Field(default=True)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    product: "Product" = Relationship(back_populates="variants")


class ProductImage(SQLModel, table=True):
    __tablename__ = "product_images"

    __table_args__ = (
        UniqueConstraint("product_uid", "position", name="uq_image_product_position"),
        # только одно главное изображение на товар
        Index(
            "uq_product_primary_image",
            "product_uid",
            unique=True,
            postgresql_where=text("is_primary"),
        ),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    product_uid: uuid.UUID = Field(
        foreign_key="products.uid", ondelete="CASCADE", index=True
    )

    image_url: str = Field(max_length=500)
    position: int = Field(default=0)
    is_primary: bool = Field(default=False)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)

    product: "Product" = Relationship(back_populates="images")


# --------------------------------------------------------------------------
# Корзина
# --------------------------------------------------------------------------
class Cart(SQLModel, table=True):
    __tablename__ = "carts"

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    user_uid: uuid.UUID = Field(
        foreign_key="users.uid", ondelete="CASCADE", unique=True, index=True
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    user: "User" = Relationship(
        back_populates="cart",
        sa_relationship_kwargs={"uselist": False},
    )
    items: List["CartItem"] = Relationship(
        back_populates="cart", cascade_delete=True
    )


class CartItem(SQLModel, table=True):
    __tablename__ = "cart_items"

    __table_args__ = (
        UniqueConstraint("cart_uid", "variant_uid", name="uq_cart_variant"),
        CheckConstraint("quantity > 0", name="ck_cart_item_quantity"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    cart_uid: uuid.UUID = Field(
        foreign_key="carts.uid", ondelete="CASCADE", index=True
    )
    variant_uid: uuid.UUID = Field(
        foreign_key="product_variants.uid", ondelete="CASCADE", index=True
    )

    quantity: int = Field(default=1)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)

    cart: "Cart" = Relationship(back_populates="items")
    variant: "ProductVariant" = Relationship()


# --------------------------------------------------------------------------
# Заказы
# --------------------------------------------------------------------------
class Order(SQLModel, table=True):
    __tablename__ = "orders"

    __table_args__ = (
        CheckConstraint(in_check("status", OrderStatus), name="ck_order_status"),
        CheckConstraint("total_amount >= 0", name="ck_order_total_positive"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    # история заказов не должна исчезать при удалении пользователя
    user_uid: uuid.UUID = Field(
        foreign_key="users.uid", ondelete="RESTRICT", index=True
    )

    status: str = Field(default=OrderStatus.PENDING.value, max_length=30, index=True)

    total_amount: Decimal = Field(sa_type=MONEY)
    currency: str = Field(default="KZT", max_length=3)

    # снимок адреса на момент заказа (имя, телефон, страна, город, улица ...)
    shipping_address_snapshot: dict = Field(sa_type=pg.JSONB())

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    user: "User" = Relationship(back_populates="orders")
    seller_orders: List["SellerOrder"] = Relationship(back_populates="order")
    payments: List["Payment"] = Relationship(back_populates="order")


class SellerOrder(SQLModel, table=True):
    __tablename__ = "seller_orders"

    __table_args__ = (
        UniqueConstraint("order_uid", "store_uid", name="uq_order_store"),
        CheckConstraint(
            in_check("status", SellerOrderStatus), name="ck_seller_order_status"
        ),
        CheckConstraint("subtotal >= 0", name="ck_seller_order_subtotal"),
        CheckConstraint("delivery_fee >= 0", name="ck_seller_order_delivery_fee"),
        CheckConstraint("commission >= 0", name="ck_seller_order_commission"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    order_uid: uuid.UUID = Field(
        foreign_key="orders.uid", ondelete="RESTRICT", index=True
    )
    store_uid: uuid.UUID = Field(
        foreign_key="stores.uid", ondelete="RESTRICT", index=True
    )

    status: str = Field(
        default=SellerOrderStatus.PENDING.value, max_length=30, index=True
    )

    subtotal: Decimal = Field(sa_type=MONEY)
    delivery_fee: Decimal = Field(default=Decimal("0.00"), sa_type=MONEY)
    # комиссия маркетплейса с этого подзаказа
    commission: Decimal = Field(default=Decimal("0.00"), sa_type=MONEY)
    currency: str = Field(default="KZT", max_length=3)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    order: "Order" = Relationship(back_populates="seller_orders")
    store: "Store" = Relationship(back_populates="seller_orders")
    items: List["OrderItem"] = Relationship(back_populates="seller_order")
    shipments: List["Shipment"] = Relationship(back_populates="seller_order")


class OrderItem(SQLModel, table=True):
    __tablename__ = "order_items"

    __table_args__ = (
        CheckConstraint("quantity > 0", name="ck_order_item_quantity"),
        CheckConstraint("unit_price >= 0", name="ck_order_item_price"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    seller_order_uid: uuid.UUID = Field(
        foreign_key="seller_orders.uid", ondelete="RESTRICT", index=True
    )
    # вариант нельзя удалить физически, если он есть в заказах:
    # скрывайте через is_active
    variant_uid: uuid.UUID = Field(
        foreign_key="product_variants.uid", ondelete="RESTRICT", index=True
    )

    product_name_snapshot: str = Field(max_length=255)
    sku_snapshot: str = Field(max_length=100)
    unit_price: Decimal = Field(sa_type=MONEY)
    quantity: int = Field(default=1)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)

    seller_order: "SellerOrder" = Relationship(back_populates="items")
    variant: "ProductVariant" = Relationship()


class Payment(SQLModel, table=True):
    __tablename__ = "payments"

    __table_args__ = (
        CheckConstraint(in_check("status", PaymentStatus), name="ck_payment_status"),
        CheckConstraint("amount >= 0", name="ck_payment_amount_positive"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    order_uid: uuid.UUID = Field(
        foreign_key="orders.uid", ondelete="RESTRICT", index=True
    )

    amount: Decimal = Field(sa_type=MONEY)
    currency: str = Field(default="KZT", max_length=3)

    status: str = Field(default=PaymentStatus.PENDING.value, max_length=30, index=True)
    payment_method: str = Field(max_length=50)

    provider_transaction_id: Optional[str] = Field(
        default=None, max_length=255, unique=True
    )

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    order: "Order" = Relationship(back_populates="payments")


class Shipment(SQLModel, table=True):
    __tablename__ = "shipments"

    __table_args__ = (
        CheckConstraint(in_check("status", ShipmentStatus), name="ck_shipment_status"),
    )

    uid: uuid.UUID = Field(default_factory=uuid.uuid4, primary_key=True)

    seller_order_uid: uuid.UUID = Field(
        foreign_key="seller_orders.uid", ondelete="RESTRICT", index=True
    )

    tracking_number: Optional[str] = Field(default=None, max_length=255, unique=True)
    carrier: Optional[str] = Field(default=None, max_length=100)

    status: str = Field(default=ShipmentStatus.PENDING.value, max_length=30, index=True)

    shipped_at: Optional[datetime] = Field(default=None, sa_type=TZ)
    delivered_at: Optional[datetime] = Field(default=None, sa_type=TZ)

    created_at: datetime = Field(default_factory=utcnow, sa_type=TZ)
    updated_at: datetime = Field(
        default_factory=utcnow,
        sa_type=TZ,
        sa_column_kwargs={"onupdate": utcnow},
    )

    seller_order: "SellerOrder" = Relationship(back_populates="shipments")