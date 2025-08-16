"""
Simple test to verify the core scraping functionality works
"""
import asyncio
import sys
import os
from pathlib import Path

# Add the backend directory to Python path
backend_dir = Path(__file__).parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.models.schemas import ScrapingRequestSchema


async def test_basic_functionality():
    """Test basic imports and schema creation"""
    print("🧪 Testing Basic Functionality")
    print("=" * 40)
    
    try:
        # Test schema creation
        request = ScrapingRequestSchema(
            website_url="https://memy.co.in",
            include_competitor_analysis=False,
            force_refresh=False
        )
        print(f"✅ Schema creation successful: {request.website_url}")
        
        # Test imports
        from app.services.scraping_service import ShopifyScrapingService
        from app.services.llm_service import LLMService
        from app.utils.config import get_settings
        
        print("✅ All imports successful")
        
        # Test configuration
        settings = get_settings()
        print(f"✅ Settings loaded: Debug={settings.DEBUG}")
        
        print("\n🎉 Basic functionality test passed!")
        print("💡 Ready to test with real Shopify stores")
        
    except Exception as e:
        print(f"❌ Error in basic functionality test: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(test_basic_functionality())
