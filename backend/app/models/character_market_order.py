from datetime import datetime
from decimal import Decimal

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CharacterMarketOrder(Base):
    __tablename__ = "character_market_orders"

    id: Mapped[int] = mapped_column(primary_key=True)
    linked_character_id: Mapped[int] = mapped_column(
        ForeignKey("linked_eve_characters.id", ondelete="CASCADE"), index=True
    )
    eve_order_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    item_type_id: Mapped[int | None] = mapped_column(ForeignKey("item_types.id", ondelete="SET NULL"), nullable=True)
    location_name: Mapped[str] = mapped_column(String(255))
    order_type: Mapped[str] = mapped_column(String(20))
    price: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    volume_total: Mapped[int] = mapped_column(BigInteger)
    volume_remain: Mapped[int] = mapped_column(BigInteger)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    issued_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    linked_character = relationship("LinkedEveCharacter", back_populates="market_orders")
    item_type = relationship("ItemType")