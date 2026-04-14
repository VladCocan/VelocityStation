from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class CharacterWalletSnapshot(Base):
    __tablename__ = "character_wallet_snapshots"

    id: Mapped[int] = mapped_column(primary_key=True)
    linked_character_id: Mapped[int] = mapped_column(
        ForeignKey("linked_eve_characters.id", ondelete="CASCADE"), index=True
    )
    wallet_balance: Mapped[Decimal] = mapped_column(Numeric(20, 2))
    captured_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    linked_character = relationship("LinkedEveCharacter", back_populates="wallet_snapshots")