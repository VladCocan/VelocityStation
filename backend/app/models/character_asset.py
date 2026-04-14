from datetime import datetime

from sqlalchemy import BigInteger, Boolean, DateTime, ForeignKey, Numeric, String, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CharacterAsset(Base):
    __tablename__ = "character_assets"

    id: Mapped[int] = mapped_column(primary_key=True)
    linked_character_id: Mapped[int] = mapped_column(
        ForeignKey("linked_eve_characters.id", ondelete="CASCADE"), index=True
    )
    eve_item_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    item_type_id: Mapped[int | None] = mapped_column(ForeignKey("item_types.id", ondelete="SET NULL"), nullable=True)
    item_name: Mapped[str] = mapped_column(String(255))
    location_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    quantity: Mapped[int] = mapped_column(BigInteger)
    estimated_unit_price: Mapped[float | None] = mapped_column(Numeric(20, 2), nullable=True)
    is_trade_relevant: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    synced_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    linked_character = relationship("LinkedEveCharacter", back_populates="assets")
    item_type = relationship("ItemType")