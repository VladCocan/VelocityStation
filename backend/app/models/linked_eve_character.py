from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, BigInteger, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class LinkedEveCharacter(Base):
    __tablename__ = "linked_eve_characters"

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"), index=True)
    character_id: Mapped[int] = mapped_column(BigInteger, unique=True, index=True)
    character_name: Mapped[str] = mapped_column(String(255), index=True)
    corporation_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    scopes: Mapped[str] = mapped_column(Text)
    access_token_encrypted: Mapped[str] = mapped_column(Text)
    refresh_token_encrypted: Mapped[str | None] = mapped_column(Text, nullable=True)
    access_token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, server_default="true")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    user = relationship("User", back_populates="linked_eve_characters")
    wallet_snapshots = relationship(
        "CharacterWalletSnapshot", back_populates="linked_character", cascade="all, delete-orphan"
    )
    market_orders = relationship(
        "CharacterMarketOrder", back_populates="linked_character", cascade="all, delete-orphan"
    )
    assets = relationship(
        "CharacterAsset", back_populates="linked_character", cascade="all, delete-orphan"
    )