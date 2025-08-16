import asyncio
import logging
from typing import List, Optional
import httpx
import re
from urllib.parse import urlparse

from app.models.schemas import StoreInsightsSchema, CompetitorAnalysisSchema
from app.services.scraping_service import ShopifyScrapingService
from app.utils.config import get_settings

logger = logging.getLogger(__name__)


class CompetitorAnalysisService:
    """Service for discovering and analyzing competitor stores"""
    
    def __init__(self):
        self.settings = get_settings()
    
    async def find_competitors(self, brand_name: str, original_url: str) -> List[str]:
        """Find competitor URLs using various methods"""
        competitors = []
        
        try:
            # Method 1: Search using SerpAPI if available
            if self.settings.SERP_API_KEY:
                competitors.extend(await self._search_competitors_serp(brand_name))
            
            # Method 2: Use a predefined list of known Shopify stores
            known_competitors = await self._get_known_shopify_competitors(brand_name)
            competitors.extend(known_competitors)
            
            # Method 3: Industry-specific competitor discovery
            industry_competitors = await self._find_industry_competitors(original_url)
            competitors.extend(industry_competitors)
            
            # Remove duplicates and the original URL
            unique_competitors = []
            seen_urls = {original_url.lower()}
            
            for comp_url in competitors:
                clean_url = self._normalize_url(comp_url)
                if clean_url and clean_url.lower() not in seen_urls:
                    unique_competitors.append(clean_url)
                    seen_urls.add(clean_url.lower())
            
            return unique_competitors[:self.settings.MAX_COMPETITORS]
            
        except Exception as e:
            logger.error(f"Error finding competitors: {e}")
            return []
    
    async def _search_competitors_serp(self, brand_name: str) -> List[str]:
        """Search for competitors using SerpAPI"""
        try:
            from serpapi import GoogleSearch
            
            # Search for similar brands
            search_queries = [
                f"{brand_name} competitors",
                f"alternatives to {brand_name}",
                f"{brand_name} similar brands"
            ]
            
            competitors = []
            
            for query in search_queries:
                params = {
                    "q": query,
                    "api_key": self.settings.SERP_API_KEY,
                    "num": 10
                }
                
                search = GoogleSearch(params)
                results = search.get_dict()
                
                if "organic_results" in results:
                    for result in results["organic_results"]:
                        link = result.get("link", "")
                        if self._is_potential_shopify_store(link):
                            competitors.append(link)
            
            return competitors
            
        except Exception as e:
            logger.error(f"Error with SerpAPI search: {e}")
            return []
    
    async def _get_known_shopify_competitors(self, brand_name: str) -> List[str]:
        """Get competitors from a curated list of known Shopify stores"""
        # This would be a database or API call in a real implementation
        # For now, using a sample list
        known_stores = [
            "https://memy.co.in",
            "https://hairoriginals.com",
            "https://colourpop.com",
            "https://glossier.com",
            "https://allbirds.com",
            "https://warbyparker.com",
            "https://kotn.com",
            "https://everlane.com",
            "https://tentree.com",
            "https://patagonia.com",
            "https://bombas.com",
            "https://away.com",
            "https://casper.com",
            "https://theragun.com"
        ]
        
        # Simple keyword matching based on brand name
        brand_keywords = brand_name.lower().split()
        potential_competitors = []
        
        # Add some randomization and filtering logic here
        # For demo purposes, return a few stores
        return known_stores[:3]
    
    async def _find_industry_competitors(self, original_url: str) -> List[str]:
        """Find competitors based on industry/category analysis"""
        try:
            # This could analyze the original store's products to determine industry
            # and then suggest competitors from the same industry
            
            # For now, return empty list - this would be enhanced in production
            return []
            
        except Exception as e:
            logger.error(f"Error finding industry competitors: {e}")
            return []
    
    def _is_potential_shopify_store(self, url: str) -> bool:
        """Check if URL might be a Shopify store"""
        # Basic checks for common Shopify indicators
        shopify_indicators = [
            'myshopify.com',
            '.com',
            '.co',
            '.net',
            '.org'
        ]
        
        # Exclude non-ecommerce sites
        exclude_domains = [
            'google.com',
            'facebook.com',
            'instagram.com',
            'twitter.com',
            'youtube.com',
            'amazon.com',
            'ebay.com',
            'wikipedia.org',
            'linkedin.com'
        ]
        
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        
        # Exclude unwanted domains
        if any(exclude in domain for exclude in exclude_domains):
            return False
        
        # Check for e-commerce indicators
        return any(indicator in domain for indicator in shopify_indicators)
    
    def _normalize_url(self, url: str) -> Optional[str]:
        """Normalize URL format"""
        if not url:
            return None
        
        # Add https if no protocol
        if not url.startswith(('http://', 'https://')):
            url = 'https://' + url
        
        try:
            parsed = urlparse(url)
            # Return clean URL with just scheme and netloc
            return f"{parsed.scheme}://{parsed.netloc}"
        except Exception:
            return None
    
    async def analyze_competitors(self, brand_name: str, original_url: str, original_insights: StoreInsightsSchema) -> CompetitorAnalysisSchema:
        """Complete competitor analysis workflow"""
        logger.info(f"Starting competitor analysis for {brand_name}")
        
        try:
            # Find competitor URLs
            competitor_urls = await self.find_competitors(brand_name, original_url)
            logger.info(f"Found {len(competitor_urls)} potential competitors")
            
            competitor_insights = []
            
            # Scrape each competitor
            async with ShopifyScrapingService() as scraping_service:
                for comp_url in competitor_urls:
                    try:
                        logger.info(f"Scraping competitor: {comp_url}")
                        insights = await scraping_service.scrape_store(comp_url)
                        competitor_insights.append(insights)
                        
                        # Add delay between competitors
                        await asyncio.sleep(2)
                        
                    except Exception as e:
                        logger.warning(f"Failed to scrape competitor {comp_url}: {e}")
                        continue
            
            # Generate analysis summary using LLM
            from app.services.llm_service import LLMService
            llm_service = LLMService()
            
            analysis_summary = await llm_service.analyze_competitors(
                brand_name,
                [insight.dict() for insight in competitor_insights]
            )
            
            return CompetitorAnalysisSchema(
                original_store=original_url,
                competitors=competitor_insights,
                analysis_summary=analysis_summary
            )
            
        except Exception as e:
            logger.error(f"Error in competitor analysis: {e}")
            return CompetitorAnalysisSchema(
                original_store=original_url,
                competitors=[],
                analysis_summary=f"Failed to complete competitor analysis: {str(e)}"
            )
