#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
API Usage Statistics Endpoint

Provides endpoints to view OpenAI API usage and costs.
"""

from fastapi import APIRouter, Query, HTTPException
from datetime import datetime, timedelta
from typing import Optional
from database.mongodb import get_database
from modules.llm.token_tracker import TokenTracker
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/api/usage", tags=["Usage Statistics"])


@router.get("/stats")
async def get_usage_statistics(
    character_id: Optional[str] = Query(None, description="Filter by character ID"),
    days: int = Query(7, description="Number of days to look back")
):
    """
    Get API usage statistics and costs.
    
    Args:
        character_id: Optional character ID to filter
        days: Number of days to look back (default 7)
    
    Returns:
        Usage statistics including costs
    """
    try:
        db = await get_database()
        tracker = TokenTracker(db)
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Get statistics
        stats = await tracker.get_usage_stats(
            character_id=character_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Add daily average
        if days > 0:
            daily_avg = stats["summary"]["total_cost_usd"] / days
            stats["summary"]["daily_average_cost_usd"] = daily_avg
            stats["summary"]["monthly_projection_usd"] = daily_avg * 30
        
        return {
            "success": True,
            "data": stats
        }
        
    except Exception as e:
        logger.error(f"Error getting usage statistics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cost/today")
async def get_today_cost(
    character_id: Optional[str] = Query(None, description="Filter by character ID")
):
    """
    Get today's API costs.
    
    Args:
        character_id: Optional character ID to filter
    
    Returns:
        Today's cost in USD
    """
    try:
        db = await get_database()
        tracker = TokenTracker(db)
        
        cost = await tracker.get_daily_cost(character_id)
        
        return {
            "success": True,
            "data": {
                "date": datetime.now().date().isoformat(),
                "cost_usd": cost,
                "character_id": character_id
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting today's cost: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cost/breakdown")
async def get_cost_breakdown(
    character_id: str = Query(..., description="Character ID"),
    days: int = Query(30, description="Number of days to analyze")
):
    """
    Get detailed cost breakdown by model and usage type.
    
    Args:
        character_id: Character ID
        days: Number of days to analyze
    
    Returns:
        Detailed breakdown of costs
    """
    try:
        db = await get_database()
        tracker = TokenTracker(db)
        
        # Calculate date range
        end_date = datetime.now()
        start_date = end_date - timedelta(days=days)
        
        # Get statistics
        stats = await tracker.get_usage_stats(
            character_id=character_id,
            start_date=start_date,
            end_date=end_date
        )
        
        # Find character data
        character_data = None
        for char in stats.get("by_character", []):
            if char["_id"] == character_id:
                character_data = char
                break
        
        if not character_data:
            return {
                "success": True,
                "data": {
                    "character_id": character_id,
                    "period_days": days,
                    "total_cost_usd": 0,
                    "breakdown": []
                }
            }
        
        # Create breakdown
        breakdown = {}
        for model_usage in character_data.get("models", []):
            model = model_usage["model"]
            usage_type = model_usage["usage_type"]
            
            if model not in breakdown:
                breakdown[model] = {
                    "total_cost": 0,
                    "total_tokens": 0,
                    "total_requests": 0,
                    "by_type": {}
                }
            
            breakdown[model]["total_cost"] += model_usage["cost"]
            breakdown[model]["total_tokens"] += model_usage["tokens"]
            breakdown[model]["total_requests"] += model_usage["count"]
            breakdown[model]["by_type"][usage_type] = {
                "cost": model_usage["cost"],
                "tokens": model_usage["tokens"],
                "requests": model_usage["count"]
            }
        
        return {
            "success": True,
            "data": {
                "character_id": character_id,
                "period_days": days,
                "total_cost_usd": character_data.get("total_cost_usd", 0),
                "total_tokens": character_data.get("total_tokens", 0),
                "total_requests": character_data.get("total_requests", 0),
                "breakdown": breakdown
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting cost breakdown: {e}")
        raise HTTPException(status_code=500, detail=str(e))