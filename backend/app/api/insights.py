from fastapi import APIRouter, HTTPException, Depends, BackgroundTasks
from sqlalchemy.orm import Session
from typing import Optional
import logging
import time

from app.models.schemas import (
    ScrapingRequestSchema, ScrapingResponseSchema, 
    StoreInsightsSchema, CompetitorAnalysisSchema
)
from app.services.scraping_service import ShopifyScrapingService
from app.services.competitor_service import CompetitorAnalysisService
from app.services.database_service import DatabaseService
from app.utils.database import get_db

logger = logging.getLogger(__name__)
router = APIRouter()


@router.post("/scrape", response_model=ScrapingResponseSchema)
async def scrape_shopify_store(
    request: ScrapingRequestSchema,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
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
        if not request.force_refresh:
            db_service = DatabaseService(db)
            cached_insights = await db_service.get_store_insights(website_url)
            
            if cached_insights:
                logger.info(f"Returning cached data for {website_url}")
                return ScrapingResponseSchema(
                    success=True,
                    data=cached_insights,
                    processing_time=time.time() - start_time
                )
        
        # Scrape the store
        async with ShopifyScrapingService() as scraping_service:
            try:
                insights = await scraping_service.scrape_store(website_url)
                
                # Save to database in background
                background_tasks.add_task(
                    save_insights_to_db, 
                    insights, 
                    db
                )
                
                response_data = {
                    "success": True,
                    "data": insights,
                    "processing_time": time.time() - start_time
                }
                
                # Handle competitor analysis if requested
                if request.include_competitor_analysis:
                    background_tasks.add_task(
                        analyze_competitors_background,
                        insights.store_name,
                        website_url,
                        insights,
                        db
                    )
                    response_data["message"] = "Competitor analysis started in background"
                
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


@router.get("/store/{store_id}", response_model=StoreInsightsSchema)
async def get_store_insights(
    store_id: int,
    db: Session = Depends(get_db)
):
    """Get stored insights for a specific store by ID"""
    try:
        db_service = DatabaseService(db)
        insights = await db_service.get_store_insights_by_id(store_id)
        
        if not insights:
            raise HTTPException(status_code=404, detail="Store not found")
        
        return insights
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving store {store_id}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.get("/store/url/{website_url:path}", response_model=StoreInsightsSchema)
async def get_store_by_url(
    website_url: str,
    db: Session = Depends(get_db)
):
    """Get stored insights for a specific store by URL"""
    try:
        db_service = DatabaseService(db)
        insights = await db_service.get_store_insights(website_url)
        
        if not insights:
            raise HTTPException(status_code=404, detail="Store not found")
        
        return insights
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving store by URL {website_url}: {e}")
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/competitor-analysis", response_model=CompetitorAnalysisSchema)
async def analyze_competitors(
    website_url: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db)
):
    """
    Analyze competitors for a given store.
    This can be a long-running operation.
    """
    try:
        # Get the original store insights first
        db_service = DatabaseService(db)
        original_insights = await db_service.get_store_insights(website_url)
        
        if not original_insights:
            # Scrape the original store first
            async with ShopifyScrapingService() as scraping_service:
                original_insights = await scraping_service.scrape_store(website_url)
                background_tasks.add_task(save_insights_to_db, original_insights, db)
        
        # Start competitor analysis
        competitor_service = CompetitorAnalysisService()
        analysis = await competitor_service.analyze_competitors(
            original_insights.store_name,
            website_url,
            original_insights
        )
        
        # Save competitor analysis to database
        background_tasks.add_task(save_competitor_analysis_to_db, analysis, db)
        
        return analysis
    
    except Exception as e:
        logger.error(f"Error in competitor analysis: {e}")
        raise HTTPException(status_code=500, detail="Failed to analyze competitors")


@router.get("/stores", response_model=list[StoreInsightsSchema])
async def list_stores(
    skip: int = 0,
    limit: int = 10,
    db: Session = Depends(get_db)
):
    """List all stored Shopify stores with pagination"""
    try:
        db_service = DatabaseService(db)
        stores = await db_service.list_stores(skip=skip, limit=limit)
        return stores
    
    except Exception as e:
        logger.error(f"Error listing stores: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve stores")


# Background task functions
async def save_insights_to_db(insights: StoreInsightsSchema, db: Session):
    """Background task to save insights to database"""
    try:
        db_service = DatabaseService(db)
        await db_service.save_store_insights(insights)
        logger.info(f"Saved insights for {insights.website_url} to database")
    except Exception as e:
        logger.error(f"Error saving insights to database: {e}")


async def save_competitor_analysis_to_db(analysis: CompetitorAnalysisSchema, db: Session):
    """Background task to save competitor analysis to database"""
    try:
        db_service = DatabaseService(db)
        await db_service.save_competitor_analysis(analysis)
        logger.info(f"Saved competitor analysis for {analysis.original_store} to database")
    except Exception as e:
        logger.error(f"Error saving competitor analysis to database: {e}")


async def analyze_competitors_background(
    brand_name: str, 
    website_url: str, 
    insights: StoreInsightsSchema, 
    db: Session
):
    """Background task for competitor analysis"""
    try:
        competitor_service = CompetitorAnalysisService()
        analysis = await competitor_service.analyze_competitors(
            brand_name, website_url, insights
        )
        await save_competitor_analysis_to_db(analysis, db)
    except Exception as e:
        logger.error(f"Error in background competitor analysis: {e}")
