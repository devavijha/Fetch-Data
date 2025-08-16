from fastapi import APIRouter, HTTPException, BackgroundTasks
from typing import Optional
import logging
import time
import json

from app.models.schemas import (
    ScrapingRequestSchema, ScrapingResponseSchema, 
    StoreInsightsSchema
)
from app.services.scraping_service import ShopifyScrapingService

logger = logging.getLogger(__name__)
router = APIRouter()

# In-memory storage for demo purposes (replace with database in production)
insights_store = {}


@router.post("/scrape", response_model=ScrapingResponseSchema)
async def scrape_shopify_store(request: ScrapingRequestSchema):
    """
    Main endpoint to scrape a Shopify store and extract insights.
    
    This endpoint expects a website_url and returns structured brand data.
    Returns appropriate error codes:
    - 400: Invalid URL or not a Shopify store
    - 404: Website not found
    - 500: Internal server error
    """
    start_time = time.time()
    
    try:
        website_url = str(request.website_url)
        logger.info(f"Received scraping request for: {website_url}")
        
        # Check if we already have recent data (unless force_refresh is True)
        if not request.force_refresh and website_url in insights_store:
            logger.info(f"Returning cached data for {website_url}")
            cached_data = insights_store[website_url]
            return ScrapingResponseSchema(
                success=True,
                data=cached_data,
                processing_time=time.time() - start_time
            )
        
        # Scrape the store
        async with ShopifyScrapingService() as scraping_service:
            try:
                insights = await scraping_service.scrape_store(website_url)
                
                # Store in memory (in production, save to database)
                insights_store[website_url] = insights
                
                response_data = {
                    "success": True,
                    "data": insights,
                    "processing_time": time.time() - start_time
                }
                
                return ScrapingResponseSchema(**response_data)
                
            except ValueError as e:
                # Not a valid Shopify store
                raise HTTPException(status_code=400, detail=str(e))
            
            except Exception as e:
                logger.error(f"Error scraping {website_url}: {e}")
                if "not found" in str(e).lower() or "404" in str(e):
                    raise HTTPException(status_code=404, detail="Website not found")
                else:
                    raise HTTPException(status_code=500, detail="Internal server error occurred")
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in scrape endpoint: {e}")
        raise HTTPException(status_code=500, detail="Internal server error occurred")


@router.get("/stores", response_model=list[StoreInsightsSchema])
async def list_stores(skip: int = 0, limit: int = 10):
    """List all stored Shopify stores"""
    try:
        stores = list(insights_store.values())[skip:skip+limit]
        return stores
    except Exception as e:
        logger.error(f"Error listing stores: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve stores")


@router.get("/store/{website_url:path}", response_model=StoreInsightsSchema)
async def get_store_by_url(website_url: str):
    """Get stored insights for a specific store by URL"""
    try:
        if website_url in insights_store:
            return insights_store[website_url]
        else:
            raise HTTPException(status_code=404, detail="Store not found")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving store by URL {website_url}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")
