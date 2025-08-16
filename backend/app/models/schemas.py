from pydantic import BaseModel, HttpUrl, Field
from typing import List, Optional, Dict, Any
from datetime import datetime
from enum import Enum


class SocialPlatform(str, Enum):
    INSTAGRAM = "instagram"
    FACEBOOK = "facebook"
    TWITTER = "twitter"
    TIKTOK = "tiktok"
    YOUTUBE = "youtube"
    LINKEDIN = "linkedin"
    PINTEREST = "pinterest"


class ProductSchema(BaseModel):
    id: Optional[int] = None
    title: str
    handle: str
    description: Optional[str] = None
    vendor: Optional[str] = None
    product_type: Optional[str] = None
    tags: List[str] = []
    price: Optional[float] = None
    compare_at_price: Optional[float] = None
    available: bool = True
    images: List[str] = []
    url: Optional[str] = None
    variants_count: int = 0
    is_hero_product: bool = False


class FAQSchema(BaseModel):
    question: str
    answer: str
    category: Optional[str] = None


class SocialHandleSchema(BaseModel):
    platform: SocialPlatform
    url: str
    handle: Optional[str] = None
    verified: bool = False


class ContactInfoSchema(BaseModel):
    emails: List[str] = []
    phone_numbers: List[str] = []
    address: Optional[str] = None
    business_hours: Optional[str] = None


class PolicySchema(BaseModel):
    privacy_policy: Optional[str] = None
    return_policy: Optional[str] = None
    refund_policy: Optional[str] = None
    shipping_policy: Optional[str] = None
    terms_of_service: Optional[str] = None


class ImportantLinksSchema(BaseModel):
    order_tracking: Optional[str] = None
    contact_us: Optional[str] = None
    blog: Optional[str] = None
    about_us: Optional[str] = None
    careers: Optional[str] = None
    press: Optional[str] = None
    help_center: Optional[str] = None


class BrandContextSchema(BaseModel):
    name: str
    description: Optional[str] = None
    about_us: Optional[str] = None
    mission: Optional[str] = None
    story: Optional[str] = None
    values: List[str] = []


class StoreInsightsSchema(BaseModel):
    """Main response schema for store insights"""
    website_url: str
    store_name: str
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Core insights
    product_catalog: List[ProductSchema] = []
    hero_products: List[ProductSchema] = []
    brand_context: Optional[BrandContextSchema] = None
    
    # Policies and FAQs
    policies: Optional[PolicySchema] = None
    faqs: List[FAQSchema] = []
    
    # Contact and social
    contact_info: Optional[ContactInfoSchema] = None
    social_handles: List[SocialHandleSchema] = []
    
    # Navigation and links
    important_links: Optional[ImportantLinksSchema] = None
    
    # Additional metadata
    total_products: int = 0
    store_platform: str = "shopify"
    currency: Optional[str] = None
    country: Optional[str] = None
    language: Optional[str] = None


class CompetitorAnalysisSchema(BaseModel):
    """Schema for competitor analysis"""
    original_store: str
    competitors: List[StoreInsightsSchema] = []
    analysis_summary: Optional[str] = None
    scraped_at: datetime = Field(default_factory=datetime.utcnow)


class ScrapingRequestSchema(BaseModel):
    """Request schema for scraping endpoint"""
    website_url: HttpUrl
    include_competitor_analysis: bool = False
    force_refresh: bool = False


class ScrapingResponseSchema(BaseModel):
    """Response schema for scraping endpoint"""
    success: bool
    data: Optional[StoreInsightsSchema] = None
    competitors: Optional[List[StoreInsightsSchema]] = None
    error: Optional[str] = None
    processing_time: Optional[float] = None
