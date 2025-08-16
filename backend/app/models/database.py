from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, Float, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime

from app.utils.database import Base


class Store(Base):
    __tablename__ = "stores"
    
    id = Column(Integer, primary_key=True, index=True)
    website_url = Column(String(500), unique=True, index=True)
    store_name = Column(String(200), nullable=False)
    platform = Column(String(50), default="shopify")
    currency = Column(String(10))
    country = Column(String(100))
    language = Column(String(20))
    
    # Brand context
    brand_name = Column(String(200))
    brand_description = Column(Text)
    about_us = Column(Text)
    mission = Column(Text)
    story = Column(Text)
    values = Column(JSON)  # List of brand values
    
    # Metadata
    total_products = Column(Integer, default=0)
    scraped_at = Column(DateTime, default=datetime.utcnow)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    products = relationship("Product", back_populates="store", cascade="all, delete-orphan")
    faqs = relationship("FAQ", back_populates="store", cascade="all, delete-orphan")
    social_handles = relationship("SocialHandle", back_populates="store", cascade="all, delete-orphan")
    contacts = relationship("Contact", back_populates="store", cascade="all, delete-orphan")
    policies = relationship("Policy", back_populates="store", cascade="all, delete-orphan")
    links = relationship("ImportantLink", back_populates="store", cascade="all, delete-orphan")


class Product(Base):
    __tablename__ = "products"
    
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    
    # Product details
    shopify_id = Column(String(50))  # Original Shopify product ID
    title = Column(String(500), nullable=False)
    handle = Column(String(200))
    description = Column(Text)
    vendor = Column(String(200))
    product_type = Column(String(100))
    tags = Column(JSON)  # List of tags
    
    # Pricing
    price = Column(Float)
    compare_at_price = Column(Float)
    
    # Availability
    available = Column(Boolean, default=True)
    variants_count = Column(Integer, default=0)
    
    # Images and URL
    images = Column(JSON)  # List of image URLs
    product_url = Column(String(500))
    
    # Special flags
    is_hero_product = Column(Boolean, default=False)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    store = relationship("Store", back_populates="products")


class FAQ(Base):
    __tablename__ = "faqs"
    
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    
    question = Column(Text, nullable=False)
    answer = Column(Text, nullable=False)
    category = Column(String(100))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    store = relationship("Store", back_populates="faqs")


class SocialHandle(Base):
    __tablename__ = "social_handles"
    
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    
    platform = Column(String(50), nullable=False)  # instagram, facebook, etc.
    url = Column(String(500), nullable=False)
    handle = Column(String(100))
    verified = Column(Boolean, default=False)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    store = relationship("Store", back_populates="social_handles")


class Contact(Base):
    __tablename__ = "contacts"
    
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    
    emails = Column(JSON)  # List of email addresses
    phone_numbers = Column(JSON)  # List of phone numbers
    address = Column(Text)
    business_hours = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    store = relationship("Store", back_populates="contacts")


class Policy(Base):
    __tablename__ = "policies"
    
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    
    privacy_policy = Column(Text)
    return_policy = Column(Text)
    refund_policy = Column(Text)
    shipping_policy = Column(Text)
    terms_of_service = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    store = relationship("Store", back_populates="policies")


class ImportantLink(Base):
    __tablename__ = "important_links"
    
    id = Column(Integer, primary_key=True, index=True)
    store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    
    order_tracking = Column(String(500))
    contact_us = Column(String(500))
    blog = Column(String(500))
    about_us = Column(String(500))
    careers = Column(String(500))
    press = Column(String(500))
    help_center = Column(String(500))
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    store = relationship("Store", back_populates="links")


class CompetitorAnalysis(Base):
    __tablename__ = "competitor_analyses"
    
    id = Column(Integer, primary_key=True, index=True)
    original_store_id = Column(Integer, ForeignKey("stores.id"), nullable=False)
    competitor_store_ids = Column(JSON)  # List of competitor store IDs
    analysis_summary = Column(Text)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    original_store = relationship("Store", foreign_keys=[original_store_id])
