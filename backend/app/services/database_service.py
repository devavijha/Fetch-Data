import logging
from typing import List, Optional
from sqlalchemy.orm import Session
from datetime import datetime, timedelta

from app.models.database import (
    Store, Product, FAQ, SocialHandle, Contact, 
    Policy, ImportantLink, CompetitorAnalysis
)
from app.models.schemas import (
    StoreInsightsSchema, CompetitorAnalysisSchema,
    ProductSchema, FAQSchema, SocialHandleSchema,
    ContactInfoSchema, PolicySchema, ImportantLinksSchema,
    BrandContextSchema
)

logger = logging.getLogger(__name__)


class DatabaseService:
    """Service for database operations"""
    
    def __init__(self, db: Session):
        self.db = db
    
    async def save_store_insights(self, insights: StoreInsightsSchema) -> int:
        """Save store insights to database"""
        try:
            # Check if store already exists
            existing_store = self.db.query(Store).filter(
                Store.website_url == insights.website_url
            ).first()
            
            if existing_store:
                # Update existing store
                store = existing_store
                store.last_updated = datetime.utcnow()
            else:
                # Create new store
                store = Store(
                    website_url=insights.website_url,
                    store_name=insights.store_name,
                    scraped_at=insights.scraped_at
                )
                self.db.add(store)
            
            # Update store details
            if insights.brand_context:
                store.brand_name = insights.brand_context.name
                store.brand_description = insights.brand_context.description
                store.about_us = insights.brand_context.about_us
                store.mission = insights.brand_context.mission
                store.story = insights.brand_context.story
                store.values = insights.brand_context.values
            
            store.total_products = insights.total_products
            store.currency = insights.currency
            store.country = insights.country
            store.language = insights.language
            
            # Commit to get store ID
            self.db.commit()
            self.db.refresh(store)
            
            # Save related data
            await self._save_products(store.id, insights.product_catalog, insights.hero_products)
            await self._save_faqs(store.id, insights.faqs)
            await self._save_social_handles(store.id, insights.social_handles)
            await self._save_contact_info(store.id, insights.contact_info)
            await self._save_policies(store.id, insights.policies)
            await self._save_important_links(store.id, insights.important_links)
            
            self.db.commit()
            logger.info(f"Successfully saved insights for store {store.id}")
            return store.id
            
        except Exception as e:
            logger.error(f"Error saving store insights: {e}")
            self.db.rollback()
            raise
    
    async def _save_products(self, store_id: int, products: List[ProductSchema], hero_products: List[ProductSchema]):
        """Save products to database"""
        try:
            # Delete existing products
            self.db.query(Product).filter(Product.store_id == store_id).delete()
            
            hero_product_ids = {p.id for p in hero_products if p.id}
            
            for product_data in products:
                product = Product(
                    store_id=store_id,
                    shopify_id=str(product_data.id) if product_data.id else None,
                    title=product_data.title,
                    handle=product_data.handle,
                    description=product_data.description,
                    vendor=product_data.vendor,
                    product_type=product_data.product_type,
                    tags=product_data.tags,
                    price=product_data.price,
                    compare_at_price=product_data.compare_at_price,
                    available=product_data.available,
                    variants_count=product_data.variants_count,
                    images=product_data.images,
                    product_url=product_data.url,
                    is_hero_product=product_data.id in hero_product_ids or product_data.is_hero_product
                )
                self.db.add(product)
                
        except Exception as e:
            logger.error(f"Error saving products: {e}")
            raise
    
    async def _save_faqs(self, store_id: int, faqs: List[FAQSchema]):
        """Save FAQs to database"""
        try:
            # Delete existing FAQs
            self.db.query(FAQ).filter(FAQ.store_id == store_id).delete()
            
            for faq_data in faqs:
                faq = FAQ(
                    store_id=store_id,
                    question=faq_data.question,
                    answer=faq_data.answer,
                    category=faq_data.category
                )
                self.db.add(faq)
                
        except Exception as e:
            logger.error(f"Error saving FAQs: {e}")
            raise
    
    async def _save_social_handles(self, store_id: int, social_handles: List[SocialHandleSchema]):
        """Save social handles to database"""
        try:
            # Delete existing social handles
            self.db.query(SocialHandle).filter(SocialHandle.store_id == store_id).delete()
            
            for handle_data in social_handles:
                handle = SocialHandle(
                    store_id=store_id,
                    platform=handle_data.platform.value,
                    url=handle_data.url,
                    handle=handle_data.handle,
                    verified=handle_data.verified
                )
                self.db.add(handle)
                
        except Exception as e:
            logger.error(f"Error saving social handles: {e}")
            raise
    
    async def _save_contact_info(self, store_id: int, contact_info: Optional[ContactInfoSchema]):
        """Save contact information to database"""
        try:
            # Delete existing contact info
            self.db.query(Contact).filter(Contact.store_id == store_id).delete()
            
            if contact_info:
                contact = Contact(
                    store_id=store_id,
                    emails=contact_info.emails,
                    phone_numbers=contact_info.phone_numbers,
                    address=contact_info.address,
                    business_hours=contact_info.business_hours
                )
                self.db.add(contact)
                
        except Exception as e:
            logger.error(f"Error saving contact info: {e}")
            raise
    
    async def _save_policies(self, store_id: int, policies: Optional[PolicySchema]):
        """Save policies to database"""
        try:
            # Delete existing policies
            self.db.query(Policy).filter(Policy.store_id == store_id).delete()
            
            if policies:
                policy = Policy(
                    store_id=store_id,
                    privacy_policy=policies.privacy_policy,
                    return_policy=policies.return_policy,
                    refund_policy=policies.refund_policy,
                    shipping_policy=policies.shipping_policy,
                    terms_of_service=policies.terms_of_service
                )
                self.db.add(policy)
                
        except Exception as e:
            logger.error(f"Error saving policies: {e}")
            raise
    
    async def _save_important_links(self, store_id: int, links: Optional[ImportantLinksSchema]):
        """Save important links to database"""
        try:
            # Delete existing links
            self.db.query(ImportantLink).filter(ImportantLink.store_id == store_id).delete()
            
            if links:
                link = ImportantLink(
                    store_id=store_id,
                    order_tracking=links.order_tracking,
                    contact_us=links.contact_us,
                    blog=links.blog,
                    about_us=links.about_us,
                    careers=links.careers,
                    press=links.press,
                    help_center=links.help_center
                )
                self.db.add(link)
                
        except Exception as e:
            logger.error(f"Error saving important links: {e}")
            raise
    
    async def get_store_insights(self, website_url: str, max_age_hours: int = 24) -> Optional[StoreInsightsSchema]:
        """Get store insights from database if recent enough"""
        try:
            cutoff_time = datetime.utcnow() - timedelta(hours=max_age_hours)
            
            store = self.db.query(Store).filter(
                Store.website_url == website_url,
                Store.last_updated >= cutoff_time
            ).first()
            
            if not store:
                return None
            
            return await self._build_store_insights(store)
            
        except Exception as e:
            logger.error(f"Error retrieving store insights: {e}")
            return None
    
    async def get_store_insights_by_id(self, store_id: int) -> Optional[StoreInsightsSchema]:
        """Get store insights by store ID"""
        try:
            store = self.db.query(Store).filter(Store.id == store_id).first()
            if not store:
                return None
            
            return await self._build_store_insights(store)
            
        except Exception as e:
            logger.error(f"Error retrieving store insights by ID: {e}")
            return None
    
    async def list_stores(self, skip: int = 0, limit: int = 10) -> List[StoreInsightsSchema]:
        """List all stores with pagination"""
        try:
            stores = self.db.query(Store).offset(skip).limit(limit).all()
            
            results = []
            for store in stores:
                insights = await self._build_store_insights(store)
                results.append(insights)
            
            return results
            
        except Exception as e:
            logger.error(f"Error listing stores: {e}")
            return []
    
    async def _build_store_insights(self, store: Store) -> StoreInsightsSchema:
        """Build StoreInsightsSchema from database entities"""
        # Get related data
        products = self.db.query(Product).filter(Product.store_id == store.id).all()
        faqs = self.db.query(FAQ).filter(FAQ.store_id == store.id).all()
        social_handles = self.db.query(SocialHandle).filter(SocialHandle.store_id == store.id).all()
        contact = self.db.query(Contact).filter(Contact.store_id == store.id).first()
        policy = self.db.query(Policy).filter(Policy.store_id == store.id).first()
        links = self.db.query(ImportantLink).filter(ImportantLink.store_id == store.id).first()
        
        # Build product schemas
        product_schemas = []
        hero_products = []
        
        for product in products:
            product_schema = ProductSchema(
                id=int(product.shopify_id) if product.shopify_id else None,
                title=product.title,
                handle=product.handle,
                description=product.description,
                vendor=product.vendor,
                product_type=product.product_type,
                tags=product.tags or [],
                price=product.price,
                compare_at_price=product.compare_at_price,
                available=product.available,
                images=product.images or [],
                url=product.product_url,
                variants_count=product.variants_count,
                is_hero_product=product.is_hero_product
            )
            
            product_schemas.append(product_schema)
            if product.is_hero_product:
                hero_products.append(product_schema)
        
        # Build other schemas
        faq_schemas = [
            FAQSchema(
                question=faq.question,
                answer=faq.answer,
                category=faq.category
            ) for faq in faqs
        ]
        
        social_schemas = [
            SocialHandleSchema(
                platform=handle.platform,
                url=handle.url,
                handle=handle.handle,
                verified=handle.verified
            ) for handle in social_handles
        ]
        
        contact_schema = None
        if contact:
            contact_schema = ContactInfoSchema(
                emails=contact.emails or [],
                phone_numbers=contact.phone_numbers or [],
                address=contact.address,
                business_hours=contact.business_hours
            )
        
        policy_schema = None
        if policy:
            policy_schema = PolicySchema(
                privacy_policy=policy.privacy_policy,
                return_policy=policy.return_policy,
                refund_policy=policy.refund_policy,
                shipping_policy=policy.shipping_policy,
                terms_of_service=policy.terms_of_service
            )
        
        links_schema = None
        if links:
            links_schema = ImportantLinksSchema(
                order_tracking=links.order_tracking,
                contact_us=links.contact_us,
                blog=links.blog,
                about_us=links.about_us,
                careers=links.careers,
                press=links.press,
                help_center=links.help_center
            )
        
        brand_context = None
        if store.brand_name or store.brand_description:
            brand_context = BrandContextSchema(
                name=store.brand_name or store.store_name,
                description=store.brand_description,
                about_us=store.about_us,
                mission=store.mission,
                story=store.story,
                values=store.values or []
            )
        
        return StoreInsightsSchema(
            website_url=store.website_url,
            store_name=store.store_name,
            scraped_at=store.scraped_at,
            product_catalog=product_schemas,
            hero_products=hero_products,
            brand_context=brand_context,
            policies=policy_schema,
            faqs=faq_schemas,
            contact_info=contact_schema,
            social_handles=social_schemas,
            important_links=links_schema,
            total_products=store.total_products,
            currency=store.currency,
            country=store.country,
            language=store.language
        )
    
    async def save_competitor_analysis(self, analysis: CompetitorAnalysisSchema):
        """Save competitor analysis to database"""
        try:
            # Get original store
            original_store = self.db.query(Store).filter(
                Store.website_url == analysis.original_store
            ).first()
            
            if not original_store:
                logger.warning(f"Original store {analysis.original_store} not found in database")
                return
            
            # Save competitor stores first
            competitor_store_ids = []
            for competitor in analysis.competitors:
                store_id = await self.save_store_insights(competitor)
                competitor_store_ids.append(store_id)
            
            # Save competitor analysis
            comp_analysis = CompetitorAnalysis(
                original_store_id=original_store.id,
                competitor_store_ids=competitor_store_ids,
                analysis_summary=analysis.analysis_summary
            )
            
            self.db.add(comp_analysis)
            self.db.commit()
            
            logger.info(f"Saved competitor analysis for store {original_store.id}")
            
        except Exception as e:
            logger.error(f"Error saving competitor analysis: {e}")
            self.db.rollback()
            raise
