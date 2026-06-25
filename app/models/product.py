from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, Numeric
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from app.database import Base

class Product(Base):
    __tablename__ = "products"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    sku = Column(String(50), unique=True, nullable=False, index=True)
    description = Column(Text, nullable=True)
    weight = Column(Float, nullable=False)
    price = Column(Numeric(10, 2), nullable=False)
    reorder_point = Column(Integer, nullable=False, default=10)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    inventories = relationship("Inventory", back_populates="product")
    orders = relationship("Order", back_populates="product")