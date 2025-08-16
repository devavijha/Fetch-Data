"""
Test script to validate the Shopify scraping functionality
"""
import asyncio
import sys
import os
import json
from datetime import datetime

# Add the app directory to Python path
sys.path.append(os.path.join(os.path.dirname(__file__), '..'))

from app.services.scraping_service import ShopifyScrapingService
from app.utils.config import get_settings


async def test_scraping():
    """Test the scraping service with known Shopify stores"""
    
    # Test URLs - these are known Shopify stores
    test_urls = [
        "https://memy.co.in",
        "https://hairoriginals.com",
        # Add more test URLs as needed
    ]
    
    print("🚀 Starting Shopify Insights Scraping Test")
    print("=" * 50)
    
    async with ShopifyScrapingService() as scraping_service:
        for url in test_urls:
            print(f"\n📊 Testing: {url}")
            print("-" * 30)
            
            try:
                start_time = datetime.now()
                insights = await scraping_service.scrape_store(url)
                end_time = datetime.now()
                
                processing_time = (end_time - start_time).total_seconds()
                
                print(f"✅ Successfully scraped {url}")
                print(f"⏱️  Processing time: {processing_time:.2f} seconds")
                print(f"🏪 Store name: {insights.store_name}")
                print(f"📦 Total products: {insights.total_products}")
                print(f"🎯 Hero products: {len(insights.hero_products)}")
                print(f"❓ FAQs found: {len(insights.faqs)}")
                print(f"📱 Social handles: {len(insights.social_handles)}")
                print(f"📋 Policies found: {bool(insights.policies)}")
                print(f"🔗 Important links: {bool(insights.important_links)}")
                
                # Print some sample data
                if insights.product_catalog:
                    print(f"\n📦 Sample products:")
                    for i, product in enumerate(insights.product_catalog[:3]):
                        print(f"  {i+1}. {product.title} - ${product.price}")
                
                if insights.faqs:
                    print(f"\n❓ Sample FAQs:")
                    for i, faq in enumerate(insights.faqs[:2]):
                        print(f"  Q: {faq.question[:80]}...")
                        print(f"  A: {faq.answer[:80]}...")
                
                if insights.social_handles:
                    print(f"\n📱 Social handles:")
                    for handle in insights.social_handles:
                        print(f"  {handle.platform}: {handle.url}")
                
                # Save sample output to file for inspection
                output_file = f"test_output_{url.replace('https://', '').replace('/', '_')}.json"
                with open(output_file, 'w') as f:
                    json.dump(insights.dict(), f, indent=2, default=str)
                print(f"💾 Full data saved to: {output_file}")
                
            except Exception as e:
                print(f"❌ Error scraping {url}: {str(e)}")
                continue
    
    print("\n" + "=" * 50)
    print("🏁 Test completed!")


if __name__ == "__main__":
    # Check if required packages are available
    try:
        import httpx
        import beautifulsoup4
        print("✅ Required packages available")
    except ImportError as e:
        print(f"❌ Missing required package: {e}")
        print("Please install requirements: pip install -r requirements.txt")
        sys.exit(1)
    
    # Run the test
    asyncio.run(test_scraping())
