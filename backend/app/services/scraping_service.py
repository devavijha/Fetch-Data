import asyncio
import json
import re
import logging
from typing import List, Optional, Dict, Any
from urllib.parse import urljoin, urlparse
from datetime import datetime

import httpx
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.chrome import ChromeDriverManager
from tenacity import retry, stop_after_attempt, wait_exponential

from app.models.schemas import (
    StoreInsightsSchema, ProductSchema, FAQSchema, SocialHandleSchema,
    ContactInfoSchema, PolicySchema, ImportantLinksSchema, BrandContextSchema
)
from app.utils.config import get_settings
from app.services.llm_service import LLMService

logger = logging.getLogger(__name__)
settings = get_settings()


class ShopifyScrapingService:
    """Service for scraping Shopify stores without using official API"""
    
    def __init__(self):
        self.settings = get_settings()
        self.llm_service = LLMService()
        self.session = None
        self.driver = None
    
    async def __aenter__(self):
        # Initialize HTTP session
        self.session = httpx.AsyncClient(
            timeout=httpx.Timeout(self.settings.SCRAPING_TIMEOUT),
            headers={
                'User-Agent': self.settings.SCRAPING_USER_AGENT,
                'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                'Accept-Language': 'en-US,en;q=0.5',
                'Accept-Encoding': 'gzip, deflate',
                'DNT': '1',
                'Connection': 'keep-alive',
                'Upgrade-Insecure-Requests': '1',
            }
        )
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self.session:
            await self.session.aclose()
        if self.driver:
            self.driver.quit()
    
    def _init_selenium_driver(self):
        """Initialize Selenium WebDriver for dynamic content"""
        if self.driver is None:
            chrome_options = Options()
            chrome_options.add_argument("--headless")
            chrome_options.add_argument("--no-sandbox")
            chrome_options.add_argument("--disable-dev-shm-usage")
            chrome_options.add_argument(f"--user-agent={self.settings.SCRAPING_USER_AGENT}")
            
            self.driver = webdriver.Chrome(
                ChromeDriverManager().install(),
                options=chrome_options
            )
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=4, max=10))
    async def _fetch_url(self, url: str) -> str:
        """Fetch URL content with retry logic"""
        await asyncio.sleep(self.settings.SCRAPING_DELAY)
        
        try:
            response = await self.session.get(url)
            response.raise_for_status()
            return response.text
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
            raise
    
    def _validate_shopify_store(self, url: str, html_content: str) -> bool:
        """Validate if the URL is a Shopify store"""
        # Check for Shopify indicators in HTML
        shopify_indicators = [
            'Shopify.theme',
            'shopify-features',
            'cdn.shopify.com',
            'shopifycdn.com',
            'Shopify.shop',
            'shopify_pay'
        ]
        
        return any(indicator in html_content for indicator in shopify_indicators)
    
    async def extract_product_catalog(self, base_url: str) -> List[ProductSchema]:
        """Extract complete product catalog using /products.json"""
        products = []
        page = 1
        
        try:
            while True:
                products_url = f"{base_url.rstrip('/')}/products.json"
                if page > 1:
                    products_url += f"?page={page}"
                
                content = await self._fetch_url(products_url)
                data = json.loads(content)
                
                if not data.get('products'):
                    break
                
                for product_data in data['products']:
                    product = self._parse_product_json(product_data, base_url)
                    products.append(product)
                
                # Check if there are more pages
                if len(data['products']) < 50:  # Shopify default page size
                    break
                
                page += 1
                
        except Exception as e:
            logger.error(f"Error extracting product catalog: {e}")
        
        return products
    
    def _parse_product_json(self, product_data: Dict, base_url: str) -> ProductSchema:
        """Parse product data from Shopify JSON"""
        images = [img['src'] for img in product_data.get('images', [])]
        
        # Calculate price from variants
        variants = product_data.get('variants', [])
        price = None
        compare_at_price = None
        available = False
        
        if variants:
            prices = [float(v['price']) for v in variants if v.get('price')]
            compare_prices = [float(v['compare_at_price']) for v in variants 
                            if v.get('compare_at_price')]
            
            price = min(prices) if prices else None
            compare_at_price = min(compare_prices) if compare_prices else None
            available = any(v.get('available', False) for v in variants)
        
        return ProductSchema(
            id=product_data.get('id'),
            title=product_data.get('title', ''),
            handle=product_data.get('handle', ''),
            description=product_data.get('body_html', ''),
            vendor=product_data.get('vendor'),
            product_type=product_data.get('product_type'),
            tags=product_data.get('tags', '').split(', ') if product_data.get('tags') else [],
            price=price,
            compare_at_price=compare_at_price,
            available=available,
            images=images,
            url=f"{base_url.rstrip('/')}/products/{product_data.get('handle', '')}",
            variants_count=len(variants)
        )
    
    async def extract_hero_products(self, base_url: str) -> List[ProductSchema]:
        """Extract hero products from homepage"""
        try:
            content = await self._fetch_url(base_url)
            soup = BeautifulSoup(content, 'html.parser')
            
            hero_products = []
            
            # Look for product links on homepage
            product_links = soup.find_all('a', href=re.compile(r'/products/'))
            product_handles = set()
            
            for link in product_links:
                href = link.get('href')
                if href:
                    # Extract product handle from URL
                    match = re.search(r'/products/([^/?]+)', href)
                    if match:
                        product_handles.add(match.group(1))
            
            # Get product details for each handle found on homepage
            for handle in list(product_handles)[:10]:  # Limit to first 10
                try:
                    product_url = f"{base_url.rstrip('/')}/products/{handle}.json"
                    product_content = await self._fetch_url(product_url)
                    product_data = json.loads(product_content)
                    
                    if product_data.get('product'):
                        product = self._parse_product_json(product_data['product'], base_url)
                        product.is_hero_product = True
                        hero_products.append(product)
                        
                except Exception as e:
                    logger.warning(f"Could not fetch hero product {handle}: {e}")
                    continue
            
            return hero_products
            
        except Exception as e:
            logger.error(f"Error extracting hero products: {e}")
            return []
    
    async def extract_policies(self, base_url: str) -> Optional[PolicySchema]:
        """Extract privacy policy, return/refund policies"""
        policies = PolicySchema()
        
        policy_urls = {
            'privacy_policy': ['/pages/privacy-policy', '/policies/privacy-policy', '/privacy'],
            'return_policy': ['/pages/return-policy', '/policies/return-policy', '/returns'],
            'refund_policy': ['/pages/refund-policy', '/policies/refund-policy', '/refunds'],
            'shipping_policy': ['/pages/shipping-policy', '/policies/shipping-policy', '/shipping'],
            'terms_of_service': ['/pages/terms-of-service', '/policies/terms-of-service', '/terms']
        }
        
        for policy_type, possible_urls in policy_urls.items():
            content = await self._find_policy_content(base_url, possible_urls)
            if content:
                setattr(policies, policy_type, content)
        
        return policies if any(getattr(policies, field) for field in policies.__fields__) else None
    
    async def _find_policy_content(self, base_url: str, urls: List[str]) -> Optional[str]:
        """Find policy content from possible URLs"""
        for url_path in urls:
            try:
                full_url = f"{base_url.rstrip('/')}{url_path}"
                content = await self._fetch_url(full_url)
                soup = BeautifulSoup(content, 'html.parser')
                
                # Remove script and style elements
                for script in soup(["script", "style"]):
                    script.decompose()
                
                # Extract text content
                text = soup.get_text()
                
                # Clean up whitespace
                lines = (line.strip() for line in text.splitlines())
                chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                text = ' '.join(chunk for chunk in chunks if chunk)
                
                if len(text) > 100:  # Ensure it's substantial content
                    return text[:5000]  # Limit length
                    
            except Exception as e:
                logger.debug(f"Policy URL {url_path} not found: {e}")
                continue
        
        return None
    
    async def extract_faqs(self, base_url: str) -> List[FAQSchema]:
        """Extract FAQs from the store"""
        faqs = []
        
        # Common FAQ URLs
        faq_urls = [
            '/pages/faq', '/pages/faqs', '/faq', '/faqs',
            '/pages/frequently-asked-questions', '/help', '/support'
        ]
        
        for url_path in faq_urls:
            try:
                full_url = f"{base_url.rstrip('/')}{url_path}"
                content = await self._fetch_url(full_url)
                soup = BeautifulSoup(content, 'html.parser')
                
                # Extract FAQ content and use LLM to structure it
                text_content = self._extract_text_content(soup)
                if len(text_content) > 200:
                    structured_faqs = await self.llm_service.extract_faqs(text_content)
                    faqs.extend(structured_faqs)
                    break  # Found FAQs, no need to check other URLs
                    
            except Exception as e:
                logger.debug(f"FAQ URL {url_path} not accessible: {e}")
                continue
        
        return faqs
    
    async def extract_social_handles(self, base_url: str) -> List[SocialHandleSchema]:
        """Extract social media handles"""
        try:
            content = await self._fetch_url(base_url)
            soup = BeautifulSoup(content, 'html.parser')
            
            social_handles = []
            social_patterns = {
                'instagram': [
                    r'instagram\.com/([^/?]+)',
                    r'instagr\.am/([^/?]+)'
                ],
                'facebook': [
                    r'facebook\.com/([^/?]+)',
                    r'fb\.com/([^/?]+)'
                ],
                'twitter': [
                    r'twitter\.com/([^/?]+)',
                    r'x\.com/([^/?]+)'
                ],
                'tiktok': [
                    r'tiktok\.com/@([^/?]+)',
                    r'tiktok\.com/([^/?]+)'
                ],
                'youtube': [
                    r'youtube\.com/([^/?]+)',
                    r'youtu\.be/([^/?]+)'
                ],
                'linkedin': [
                    r'linkedin\.com/company/([^/?]+)',
                    r'linkedin\.com/in/([^/?]+)'
                ],
                'pinterest': [
                    r'pinterest\.com/([^/?]+)'
                ]
            }
            
            # Find all links
            links = soup.find_all('a', href=True)
            
            for link in links:
                href = link['href']
                for platform, patterns in social_patterns.items():
                    for pattern in patterns:
                        match = re.search(pattern, href, re.IGNORECASE)
                        if match:
                            handle = match.group(1)
                            social_handles.append(SocialHandleSchema(
                                platform=platform,
                                url=href,
                                handle=handle
                            ))
                            break
            
            # Remove duplicates
            unique_handles = []
            seen_urls = set()
            for handle in social_handles:
                if handle.url not in seen_urls:
                    unique_handles.append(handle)
                    seen_urls.add(handle.url)
            
            return unique_handles
            
        except Exception as e:
            logger.error(f"Error extracting social handles: {e}")
            return []
    
    async def extract_contact_info(self, base_url: str) -> Optional[ContactInfoSchema]:
        """Extract contact information"""
        try:
            # Check contact page
            contact_urls = ['/pages/contact', '/contact', '/contact-us', '/about']
            
            for url_path in contact_urls:
                try:
                    full_url = f"{base_url.rstrip('/')}{url_path}"
                    content = await self._fetch_url(full_url)
                    soup = BeautifulSoup(content, 'html.parser')
                    
                    text_content = self._extract_text_content(soup)
                    
                    # Extract emails
                    emails = re.findall(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', text_content)
                    
                    # Extract phone numbers
                    phone_patterns = [
                        r'\+?\d{1,3}[-.\s]?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}',
                        r'\+?\d{1,3}[-.\s]?\d{3}[-.\s]?\d{3}[-.\s]?\d{4}',
                        r'\(\d{3}\)\s?\d{3}-\d{4}'
                    ]
                    
                    phones = []
                    for pattern in phone_patterns:
                        phones.extend(re.findall(pattern, text_content))
                    
                    if emails or phones:
                        return ContactInfoSchema(
                            emails=list(set(emails)),
                            phone_numbers=list(set(phones))
                        )
                        
                except Exception as e:
                    logger.debug(f"Contact URL {url_path} not accessible: {e}")
                    continue
            
            return None
            
        except Exception as e:
            logger.error(f"Error extracting contact info: {e}")
            return None
    
    async def extract_brand_context(self, base_url: str) -> Optional[BrandContextSchema]:
        """Extract brand context and about information"""
        try:
            # Get homepage content
            content = await self._fetch_url(base_url)
            soup = BeautifulSoup(content, 'html.parser')
            
            # Extract store name
            store_name = ""
            title_tag = soup.find('title')
            if title_tag:
                store_name = title_tag.get_text().strip()
            
            # Look for about us content
            about_urls = ['/pages/about', '/pages/about-us', '/about', '/about-us', '/our-story']
            about_content = ""
            
            for url_path in about_urls:
                try:
                    full_url = f"{base_url.rstrip('/')}{url_path}"
                    about_html = await self._fetch_url(full_url)
                    about_soup = BeautifulSoup(about_html, 'html.parser')
                    about_content = self._extract_text_content(about_soup)
                    if len(about_content) > 200:
                        break
                except Exception:
                    continue
            
            # Use LLM to structure brand information
            brand_info = await self.llm_service.extract_brand_context(
                store_name, self._extract_text_content(soup), about_content
            )
            
            return brand_info
            
        except Exception as e:
            logger.error(f"Error extracting brand context: {e}")
            return None
    
    async def extract_important_links(self, base_url: str) -> Optional[ImportantLinksSchema]:
        """Extract important links"""
        try:
            content = await self._fetch_url(base_url)
            soup = BeautifulSoup(content, 'html.parser')
            
            links = ImportantLinksSchema()
            
            # Look for important links in navigation and footer
            all_links = soup.find_all('a', href=True)
            
            link_patterns = {
                'order_tracking': [r'track', r'order.*status', r'shipping'],
                'contact_us': [r'contact', r'support', r'help'],
                'blog': [r'blog', r'news', r'articles'],
                'about_us': [r'about', r'story', r'who.*are'],
                'careers': [r'career', r'job', r'work.*with'],
                'press': [r'press', r'media', r'news'],
                'help_center': [r'help', r'support', r'faq']
            }
            
            for link in all_links:
                href = link.get('href', '').lower()
                text = link.get_text().lower().strip()
                
                for link_type, patterns in link_patterns.items():
                    if any(re.search(pattern, href + ' ' + text, re.IGNORECASE) for pattern in patterns):
                        full_url = urljoin(base_url, link['href'])
                        setattr(links, link_type, full_url)
                        break
            
            return links if any(getattr(links, field) for field in links.__fields__) else None
            
        except Exception as e:
            logger.error(f"Error extracting important links: {e}")
            return None
    
    def _extract_text_content(self, soup: BeautifulSoup) -> str:
        """Extract clean text content from BeautifulSoup object"""
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "footer", "header"]):
            script.decompose()
        
        # Get text
        text = soup.get_text()
        
        # Break into lines and remove leading and trailing space on each
        lines = (line.strip() for line in text.splitlines())
        # Break multi-headlines into a line each
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        # Drop blank lines
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    async def scrape_store(self, website_url: str) -> StoreInsightsSchema:
        """Main method to scrape a Shopify store"""
        logger.info(f"Starting to scrape store: {website_url}")
        start_time = datetime.utcnow()
        
        try:
            # Validate it's a Shopify store
            homepage_content = await self._fetch_url(website_url)
            if not self._validate_shopify_store(website_url, homepage_content):
                raise ValueError("Not a valid Shopify store")
            
            # Extract all insights concurrently
            tasks = [
                self.extract_product_catalog(website_url),
                self.extract_hero_products(website_url),
                self.extract_policies(website_url),
                self.extract_faqs(website_url),
                self.extract_social_handles(website_url),
                self.extract_contact_info(website_url),
                self.extract_brand_context(website_url),
                self.extract_important_links(website_url)
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            (product_catalog, hero_products, policies, faqs, social_handles, 
             contact_info, brand_context, important_links) = results
            
            # Handle any exceptions in results
            if isinstance(product_catalog, Exception):
                logger.error(f"Error extracting product catalog: {product_catalog}")
                product_catalog = []
            
            if isinstance(hero_products, Exception):
                logger.error(f"Error extracting hero products: {hero_products}")
                hero_products = []
            
            # Get store name from brand context or URL
            store_name = brand_context.name if brand_context else urlparse(website_url).netloc
            
            # Create insights object
            insights = StoreInsightsSchema(
                website_url=website_url,
                store_name=store_name,
                scraped_at=start_time,
                product_catalog=product_catalog,
                hero_products=hero_products,
                brand_context=brand_context,
                policies=policies,
                faqs=faqs if not isinstance(faqs, Exception) else [],
                contact_info=contact_info,
                social_handles=social_handles if not isinstance(social_handles, Exception) else [],
                important_links=important_links,
                total_products=len(product_catalog)
            )
            
            logger.info(f"Successfully scraped store {website_url} with {len(product_catalog)} products")
            return insights
            
        except Exception as e:
            logger.error(f"Error scraping store {website_url}: {e}")
            raise
