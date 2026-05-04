#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Growth API endpoints for viewing character growth and development.
Allows users to track character evolution, learning, and adaptation.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from middleware.auth_middleware import get_current_user
from modules.user.user import User
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/growth", tags=["growth"])


class GrowthPeriodRequest(BaseModel):
    """Request model for growth data with time period."""
    character_id: str = Field(..., description="Character ID")
    days: int = Field(default=7, description="Number of days to look back")


class RelationshipStatusRequest(BaseModel):
    """Request model for relationship status."""
    character_id: str = Field(..., description="Character ID")
    other_party_id: Optional[str] = Field(None, description="Specific user/character ID")


@router.get("/overview/{character_id}")
async def get_growth_overview(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get comprehensive growth overview for a character."""
    try:
        growth_module = req.app.growth_module
        character_manager = req.app.character_manager
        
        # Get character to ensure it exists
        character = await character_manager.get_character(character_id)
        if not character:
            raise HTTPException(status_code=404, detail="Character not found")
        
        # Get current state
        current_state = character.current_state or {}
        
        # Get growth metrics
        overview = {
            "character_id": character_id,
            "current_state": {
                "mood": current_state.get("mood", "neutral"),
                "energy_level": current_state.get("energy_level", "medium"),
                "curiosity_level": current_state.get("curiosity_level", 0.5),
                "life_phase": current_state.get("life_phase", "exploration"),
                "last_interaction": current_state.get("last_interaction_time").isoformat() if current_state.get("last_interaction_time") else None
            },
            "personality_traits": character.personality,
            "growth_metrics": {
                "total_interactions": character.metrics.get("total_messages", 0),
                "platform_actions": {
                    "twitter": character.metrics.get("total_twitter_actions", 0),
                    "posts": character.metrics.get("total_post_actions", 0),
                    "replies": character.metrics.get("total_reply_actions", 0)
                }
            }
        }
        
        return {
            "success": True,
            "overview": overview
        }
        
    except Exception as e:
        logger.error(f"Error getting growth overview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/strategic-insights")
async def get_strategic_insights(
    request: GrowthPeriodRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get strategic learning insights for a character."""
    try:
        growth_module = req.app.growth_module
        
        # Get strategic insights from database
        cutoff_date = datetime.now() - timedelta(days=request.days)
        
        insights = await req.app.mongodb.strategic_insights.find({
            "character_id": request.character_id,
            "created_at": {"$gte": cutoff_date}
        }).sort("confidence", -1).to_list(length=50)
        
        # Format insights for display
        formatted_insights = []
        for insight in insights:
            formatted_insights.append({
                "pattern": insight["pattern"],
                "recommendation": insight["recommendation"],
                "effectiveness_boost": insight.get("effectiveness_boost", 0),
                "confidence": insight.get("confidence", 0),
                "goal_type": insight.get("goal_type", "general"),
                "times_applied": insight.get("applied_count", 0),
                "created_at": insight.get("created_at").isoformat() if insight.get("created_at") else None
            })
        
        # Get related memories
        strategic_memories = await req.app.mongodb.memories.find({
            "character_id": request.character_id,
            "memory_type": "strategic_insight",
            "timestamp": {"$gte": cutoff_date}
        }).sort("importance", -1).limit(10).to_list(length=10)
        
        return {
            "success": True,
            "character_id": request.character_id,
            "period_days": request.days,
            "insights": formatted_insights,
            "strategic_memories": [
                {
                    "text": m.get("text", ""),
                    "importance": m.get("importance", 0),
                    "timestamp": m.get("timestamp").isoformat() if m.get("timestamp") else None
                } for m in strategic_memories
            ],
            "total_insights": len(formatted_insights)
        }
        
    except Exception as e:
        logger.error(f"Error getting strategic insights: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/emotional-patterns")
async def get_emotional_patterns(
    request: GrowthPeriodRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get emotional growth patterns for a character."""
    try:
        growth_module = req.app.growth_module
        
        # Get emotional triggers
        emotional_triggers = await growth_module.emotional_memory_system.get_emotional_triggers(
            request.character_id
        )
        
        # Get recent emotional memories
        cutoff_date = datetime.now() - timedelta(days=request.days)
        emotional_memories = await req.app.mongodb.emotional_memories.find({
            "character_id": request.character_id,
            "timestamp": {"$gte": cutoff_date}
        }).sort("timestamp", -1).limit(50).to_list(length=50)
        
        # Analyze emotional patterns
        emotion_counts = {}
        for memory in emotional_memories:
            emotion = memory.get("emotion_felt", "neutral")
            emotion_counts[emotion] = emotion_counts.get(emotion, 0) + 1
        
        return {
            "success": True,
            "character_id": request.character_id,
            "emotional_triggers": emotional_triggers,
            "emotion_distribution": emotion_counts,
            "recent_emotional_events": [
                {
                    "event_type": m.get("event_type"),
                    "emotion": m.get("emotion_felt"),
                    "intensity": m.get("intensity", 0.5),
                    "timestamp": m.get("timestamp").isoformat() if m.get("timestamp") else None
                } for m in emotional_memories[:10]
            ],
            "total_emotional_memories": len(emotional_memories)
        }
        
    except Exception as e:
        logger.error(f"Error getting emotional patterns: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/relationships")
async def get_relationships(
    request: RelationshipStatusRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get relationship status and dynamics for a character."""
    try:
        growth_module = req.app.growth_module
        
        if request.other_party_id:
            # Get specific relationship
            relationship = await growth_module.relationship_tracker.get_or_create_relationship(
                request.character_id,
                request.other_party_id
            )
            
            # Get relationship context
            context = await growth_module.relationship_tracker.get_relationship_context(
                request.character_id,
                request.other_party_id
            )
            
            return {
                "success": True,
                "character_id": request.character_id,
                "relationships": [context] if context else []
            }
        else:
            # Get all relationships
            relationships = await req.app.mongodb.character_relationships.find({
                "character_id": request.character_id
            }).sort("last_interaction", -1).to_list(length=50)
            
            # Format relationships
            formatted_relationships = []
            for rel in relationships:
                formatted_relationships.append({
                    "other_party_id": rel.get("other_id"),
                    "relationship_phase": rel.get("relationship_phase", "acquaintance"),
                    "trust_level": rel.get("trust_level", 0.5),
                    "familiarity": rel.get("familiarity", 0.0),
                    "interaction_count": rel.get("interaction_count", 0),
                    "last_interaction": rel.get("last_interaction").isoformat() if rel.get("last_interaction") else None,
                    "communication_style": rel.get("communication_style", "formal")
                })
            
            return {
                "success": True,
                "character_id": request.character_id,
                "relationships": formatted_relationships,
                "total_relationships": len(formatted_relationships)
            }
        
    except Exception as e:
        logger.error(f"Error getting relationships: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/habits")
async def get_habits(
    request: GrowthPeriodRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get habit formation data for a character."""
    try:
        growth_module = req.app.growth_module
        
        # Get active habits
        active_habits = await growth_module.habit_system.get_active_habits(
            request.character_id
        )
        
        # Get habit summary
        habit_summary = await growth_module.habit_system.get_habit_summary(
            request.character_id
        )
        
        # Format habits for display
        formatted_habits = []
        for habit in active_habits:
            formatted_habits.append({
                "behavior_type": habit.get("behavior_type"),
                "strength": habit.get("strength"),
                "days_practicing": habit.get("days_practicing", 0),
                "execution_count": habit.get("execution_count", 0),
                "success_rate": habit.get("success_rate", 0),
                "last_executed": habit.get("last_executed").isoformat() if habit.get("last_executed") else None,
                "time_pattern": habit.get("time_pattern", {}),
                "trigger_pattern": habit.get("trigger_pattern", {})
            })
        
        return {
            "success": True,
            "character_id": request.character_id,
            "active_habits": formatted_habits,
            "habit_summary": habit_summary,
            "total_habits": len(formatted_habits)
        }
        
    except Exception as e:
        logger.error(f"Error getting habits: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/beliefs")
async def get_beliefs(
    request: GrowthPeriodRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get belief evolution data for a character."""
    try:
        growth_module = req.app.growth_module
        
        # Get current beliefs
        beliefs = await growth_module.belief_evolution.get_character_beliefs(
            request.character_id
        )
        
        # Get belief changes
        cutoff_date = datetime.now() - timedelta(days=request.days)
        belief_changes = await req.app.mongodb.belief_evolution_log.find({
            "character_id": request.character_id,
            "timestamp": {"$gte": cutoff_date}
        }).sort("timestamp", -1).to_list(length=50)
        
        # Format belief changes
        formatted_changes = []
        for change in belief_changes:
            formatted_changes.append({
                "topic": change.get("topic"),
                "old_stance": change.get("old_stance"),
                "new_stance": change.get("new_stance"),
                "timestamp": change.get("timestamp").isoformat() if change.get("timestamp") else None,
                "trigger": change.get("trigger", "unknown")
            })
        
        return {
            "success": True,
            "character_id": request.character_id,
            "current_beliefs": beliefs,
            "recent_changes": formatted_changes,
            "total_beliefs": len(beliefs),
            "total_changes": len(formatted_changes)
        }
        
    except Exception as e:
        logger.error(f"Error getting beliefs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/growth-timeline/{character_id}")
async def get_growth_timeline(
    character_id: str,
    req: Request,
    days: int = 7,
    current_user: User = Depends(get_current_user)
):
    """Get a timeline of significant growth events."""
    try:
        cutoff_date = datetime.now() - timedelta(days=days)
        
        # Collect various growth events
        events = []
        
        # Strategic insights
        insights = await req.app.mongodb.strategic_insights.find({
            "character_id": character_id,
            "created_at": {"$gte": cutoff_date}
        }).to_list(length=20)
        
        for insight in insights:
            events.append({
                "type": "strategic_insight",
                "description": f"Learned: {insight['pattern']} → {insight['recommendation']}",
                "timestamp": insight.get("created_at").isoformat() if insight.get("created_at") else None,
                "importance": 8
            })
        
        # Relationship phase changes
        relationships = await req.app.mongodb.character_relationships.find({
            "character_id": character_id,
            "last_interaction": {"$gte": cutoff_date}
        }).to_list(length=20)
        
        # Habit formations
        habits = await req.app.mongodb.character_habits.find({
            "character_id": character_id,
            "created_at": {"$gte": cutoff_date}
        }).to_list(length=20)
        
        for habit in habits:
            events.append({
                "type": "habit_formed",
                "description": f"New habit formed: {habit['behavior_type']}",
                "timestamp": habit.get("created_at").isoformat() if habit.get("created_at") else None,
                "importance": 7
            })
        
        # Sort events by timestamp
        events.sort(key=lambda x: x.get("timestamp", datetime.min), reverse=True)
        
        return {
            "success": True,
            "character_id": character_id,
            "timeline_days": days,
            "events": events[:50],  # Limit to 50 most recent
            "total_events": len(events)
        }
        
    except Exception as e:
        logger.error(f"Error getting growth timeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/simulate-daily-growth")
async def simulate_daily_growth(
    request: BaseModel,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Manually trigger daily growth simulation for a character."""
    character_id = request.dict().get("character_id")
    
    try:
        growth_module = req.app.growth_module
        
        # Run daily growth simulation
        daily_changes = await growth_module.simulate_daily_growth(character_id)
        
        return {
            "success": True,
            "character_id": character_id,
            "daily_changes": daily_changes,
            "message": "Daily growth simulation completed"
        }
        
    except Exception as e:
        logger.error(f"Error simulating daily growth: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/metrics/{character_id}")
async def get_growth_metrics(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get quantitative growth metrics for a character."""
    try:
        # Calculate various growth metrics
        db = req.app.mongodb
        
        # Learning velocity (insights per day)
        week_ago = datetime.now() - timedelta(days=7)
        recent_insights = await db.strategic_insights.count_documents({
            "character_id": character_id,
            "created_at": {"$gte": week_ago}
        })
        learning_velocity = recent_insights / 7
        
        # Relationship diversity
        total_relationships = await db.character_relationships.count_documents({
            "character_id": character_id
        })
        
        # Habit consistency
        active_habits = await db.character_habits.count_documents({
            "character_id": character_id,
            "is_active": True
        })
        
        # Emotional range
        emotional_memories = await db.emotional_memories.find({
            "character_id": character_id
        }).to_list(length=100)
        
        unique_emotions = set(m.get("emotion_felt", "neutral") for m in emotional_memories)
        emotional_range = len(unique_emotions)
        
        # Belief flexibility
        belief_changes = await db.belief_evolution_log.count_documents({
            "character_id": character_id
        })
        
        return {
            "success": True,
            "character_id": character_id,
            "metrics": {
                "learning_velocity": round(learning_velocity, 2),
                "relationship_count": total_relationships,
                "active_habits": active_habits,
                "emotional_range": emotional_range,
                "belief_changes": belief_changes,
                "growth_score": round(
                    (learning_velocity * 2 + 
                     total_relationships * 0.5 + 
                     active_habits * 1.5 + 
                     emotional_range * 0.8 + 
                     belief_changes * 0.7), 2
                )
            }
        }
        
    except Exception as e:
        logger.error(f"Error getting growth metrics: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Example response structure documentation
@router.get("/example-response")
async def get_example_response():
    """Get example response structures for growth API endpoints."""
    return {
        "overview_example": {
            "current_state": {
                "mood": "happy",
                "energy_level": "high",
                "curiosity_level": 0.8
            },
            "personality_traits": {
                "curiosity": 7.5,
                "empathy": 6.8,
                "humor": 8.2
            }
        },
        "strategic_insights_example": {
            "insights": [
                {
                    "pattern": "all_caps_ratio",
                    "recommendation": "increase",
                    "effectiveness_boost": 0.34,
                    "confidence": 0.85,
                    "goal_type": "convert_to_bitfoot"
                }
            ]
        },
        "relationships_example": {
            "relationships": [
                {
                    "other_party_id": "user_456",
                    "relationship_phase": "friend",
                    "trust_level": 0.75,
                    "interaction_count": 45
                }
            ]
        },
        "habits_example": {
            "active_habits": [
                {
                    "behavior_type": "morning_tweet",
                    "strength": "established",
                    "days_practicing": 28,
                    "success_rate": 0.92
                }
            ]
        }
    }