#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Goals API endpoints for dynamic goal management.
Allows setting and changing character goals independently from behavior configuration.
"""

from fastapi import APIRouter, HTTPException, Depends, Request
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
from datetime import datetime
from bson import ObjectId

from middleware.auth_middleware import get_current_user
from modules.user.user import User
from modules.goals import GoalManager
from utils.logger import get_logger

logger = get_logger(__name__)

router = APIRouter(prefix="/goals", tags=["goals"])


def clean_goal_for_json(goal: Dict[str, Any]) -> Dict[str, Any]:
    """Clean goal object for JSON serialization by converting ObjectIds and dates."""
    if not goal:
        return None
    
    cleaned_goal = {}
    for key, value in goal.items():
        if key == "_id":
            cleaned_goal["goal_id"] = str(value)
        elif isinstance(value, ObjectId):
            cleaned_goal[key] = str(value)
        elif isinstance(value, datetime):
            cleaned_goal[key] = value.isoformat()
        elif isinstance(value, dict):
            # Recursively clean nested dictionaries
            cleaned_goal[key] = {k: str(v) if isinstance(v, ObjectId) else v.isoformat() if isinstance(v, datetime) else v for k, v in value.items()}
        elif isinstance(value, list):
            # Clean lists that might contain ObjectIds or dates
            cleaned_goal[key] = [str(item) if isinstance(item, ObjectId) else item.isoformat() if isinstance(item, datetime) else item for item in value]
        else:
            cleaned_goal[key] = value
    
    return cleaned_goal


class SetGoalRequest(BaseModel):
    character_id: str = Field(..., description="Character ID")
    platform: str = Field(..., description="Target platform (twitter, instagram, etc.)")
    goal_prompt: str = Field(..., description="Natural language description of what the character should achieve")
    priority: str = Field(default="medium", description="Goal priority (low, medium, high, urgent)")
    # Optional fields for users who want to provide specific details
    goal_type: Optional[str] = Field(default=None, description="Specific goal type if known (convert_to_bitfoot, damage_control, etc.)")
    target_metrics: Optional[Dict[str, Any]] = Field(default=None, description="Target metrics to achieve")
    duration_days: Optional[int] = Field(default=None, description="Duration in days")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context and instructions")
    allow_multiple: bool = Field(default=True, description="Allow multiple goals of the same type to be active simultaneously")


class ChangeGoalRequest(BaseModel):
    character_id: str = Field(..., description="Character ID")
    platform: str = Field(..., description="Target platform (twitter, instagram, etc.)")
    new_goal_prompt: str = Field(..., description="Natural language description of the new goal")
    priority: str = Field(default="high", description="Goal priority")
    # Optional fields for specific overrides
    new_goal_type: Optional[str] = Field(default=None, description="Specific new goal type if known")
    target_metrics: Optional[Dict[str, Any]] = Field(default=None, description="Target metrics")
    context: Optional[Dict[str, Any]] = Field(default=None, description="Additional context")


class QuickConversionGoalRequest(BaseModel):
    character_id: str = Field(..., description="Character ID")
    product_name: str = Field(default="Bitfoot", description="Product name")
    target_conversions: int = Field(default=50, description="Target number of conversions")
    duration_days: int = Field(default=7, description="Duration in days")


class QuickDamageControlRequest(BaseModel):
    character_id: str = Field(..., description="Character ID")
    negative_keywords: List[str] = Field(..., description="Keywords to monitor")
    duration_days: int = Field(default=3, description="Duration in days")


class GoalControlRequest(BaseModel):
    character_id: str = Field(..., description="Character ID")
    goal_id: Optional[str] = Field(default=None, description="Specific goal ID (optional, if not provided affects all goals)")
    reason: Optional[str] = Field(default=None, description="Reason for the action")


@router.post("/set")
async def set_goal(
    request: SetGoalRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Set a new goal for a character using LLM-based planning.
    Accepts natural language goal descriptions and creates comprehensive goal plans.
    """
    try:
        goal_manager = req.app.goal_manager
        
        logger.info(f"Creating LLM-generated goal for character {request.character_id}")
        
        # If user provided specific goal details, merge them with LLM plan
        if request.goal_type or request.target_metrics or request.duration_days:
            # First generate the plan with LLM
            goal_plan = await goal_manager.create_goal_plan_with_llm(
                character_id=request.character_id,
                platform=request.platform,
                goal_prompt=request.goal_prompt,
                priority=request.priority
            )
            
            # Override with user-provided specifics
            if request.goal_type:
                goal_plan["goal_type"] = request.goal_type
            if request.target_metrics:
                goal_plan["target_metrics"].update(request.target_metrics)
            if request.duration_days:
                goal_plan["duration_days"] = request.duration_days
            if request.context:
                goal_plan["context"].update(request.context)
                
            # Create goal with merged plan
            goal_id = await goal_manager.create_goal_from_plan(goal_plan)
        else:
            # Use pure LLM-based goal creation
            goal_id = await goal_manager.create_goal_from_llm_plan(
                character_id=request.character_id,
                platform=request.platform,
                goal_prompt=request.goal_prompt,
                priority=request.priority
            )
        
        if not goal_id:
            raise HTTPException(status_code=500, detail="Failed to create goal with LLM")
        
        # Get the created goal to return detailed information
        goals = await goal_manager.get_active_goals(request.character_id)
        created_goal = next((g for g in goals if str(g.get('_id')) == goal_id), None)
        
        return {
            "success": True,
            "goal_id": goal_id,
            "message": "Goal created successfully with LLM planning",
            "goal_details": clean_goal_for_json(created_goal),
            "llm_generated": True
        }
        
    except Exception as e:
        logger.error(f"Error setting goal with LLM: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/change")
async def change_goal(
    request: ChangeGoalRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Change character's current goal to a new one using LLM-based planning.
    Accepts natural language goal descriptions for seamless goal transitions.
    """
    try:
        goal_manager = req.app.goal_manager
        
        logger.info(f"Changing goal for character {request.character_id} using LLM")
        
        # Use LLM to generate the new goal plan
        goal_plan = await goal_manager.create_goal_plan_with_llm(
            character_id=request.character_id,
            platform=request.platform,
            goal_prompt=request.new_goal_prompt,
            priority=request.priority
        )
        
        # Override with any user-provided specifics
        if request.new_goal_type:
            goal_plan["goal_type"] = request.new_goal_type
        if request.target_metrics:
            goal_plan["target_metrics"].update(request.target_metrics)
        if request.context:
            goal_plan["context"].update(request.context)
        
        # Change to the new goal
        goal_id = await goal_manager.change_character_goal_with_plan(
            character_id=request.character_id,
            goal_plan=goal_plan
        )
        
        if not goal_id:
            raise HTTPException(status_code=500, detail="Failed to change goal")
        
        # Get the created goal to return detailed information
        goals = await goal_manager.get_active_goals(request.character_id)
        new_goal = next((g for g in goals if str(g.get('_id')) == goal_id), None)
        
        return {
            "success": True,
            "new_goal_id": goal_id,
            "message": f"Goal changed successfully for character {request.character_id}",
            "new_goal_details": clean_goal_for_json(new_goal),
            "llm_generated": True
        }
        
    except Exception as e:
        logger.error(f"Error changing goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/active/{character_id}")
async def get_active_goals(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get all active goals for a character."""
    try:
        goal_manager = req.app.character_manager.goal_manager
        goals = await goal_manager.get_active_goals(character_id)
        
        # Clean up MongoDB ObjectIds and datetimes for JSON serialization
        cleaned_goals = [clean_goal_for_json(goal) for goal in goals]
        
        return {
            "success": True,
            "character_id": character_id,
            "active_goals": cleaned_goals,
            "total_goals": len(cleaned_goals)
        }
        
    except Exception as e:
        logger.error(f"Error getting active goals: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/current/{character_id}")
async def get_current_goal(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get the current primary goal for a character."""
    try:
        goal_manager = req.app.character_manager.goal_manager
        goal = await goal_manager.get_current_primary_goal(character_id)
        
        return {
            "success": True,
            "character_id": character_id,
            "current_goal": clean_goal_for_json(goal)
        }
        
    except Exception as e:
        logger.error(f"Error getting current goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/quick/conversion")
async def set_conversion_goal(
    request: QuickConversionGoalRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Quick setup for conversion goals."""
    try:
        goal_manager = req.app.character_manager.goal_manager
        goal_id = await goal_manager.set_conversion_goal(
            character_id=request.character_id,
            product_name=request.product_name,
            target_conversions=request.target_conversions,
            duration_days=request.duration_days
        )
        
        if not goal_id:
            raise HTTPException(status_code=500, detail="Failed to set conversion goal")
        
        return {
            "success": True,
            "goal_id": goal_id,
            "message": f"Conversion goal set for {request.product_name} with target of {request.target_conversions} conversions over {request.duration_days} days"
        }
        
    except Exception as e:
        logger.error(f"Error setting conversion goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/quick/damage-control")
async def set_damage_control_goal(
    request: QuickDamageControlRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Quick setup for damage control goals."""
    try:
        goal_manager = req.app.character_manager.goal_manager
        goal_id = await goal_manager.set_damage_control_goal(
            character_id=request.character_id,
            negative_keywords=request.negative_keywords,
            duration_days=request.duration_days
        )
        
        if not goal_id:
            raise HTTPException(status_code=500, detail="Failed to set damage control goal")
        
        return {
            "success": True,
            "goal_id": goal_id,
            "message": f"Damage control goal set to monitor {len(request.negative_keywords)} keywords for {request.duration_days} days"
        }
        
    except Exception as e:
        logger.error(f"Error setting damage control goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/context/{character_id}")
async def get_goal_context(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get goal context for character interactions."""
    try:
        goal_manager = req.app.character_manager.goal_manager
        context = await goal_manager.get_goal_context_for_interaction(character_id)
        instructions = await goal_manager.get_goal_specific_instructions(character_id)
        
        return {
            "success": True,
            "character_id": character_id,
            "goal_context": context,
            "instructions": instructions
        }
        
    except Exception as e:
        logger.error(f"Error getting goal context: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# Example usage documentation
@router.get("/examples")
async def get_examples():
    """Get example API calls for different scenarios."""
    return {
        "conversion_example": {
            "description": "Set up character to convert users to Bitfoot for one week",
            "endpoint": "POST /goals/quick/conversion",
            "body": {
                "character_id": "char_123",
                "product_name": "Bitfoot",
                "target_conversions": 50,
                "duration_days": 7
            }
        },
        "damage_control_example": {
            "description": "Switch to damage control mode when negative mentions detected",
            "endpoint": "POST /goals/quick/damage-control", 
            "body": {
                "character_id": "char_123",
                "negative_keywords": ["bitfoot sucks", "bitfoot problems", "bitfoot broken"],
                "duration_days": 3
            }
        },
        "goal_change_example": {
            "description": "Change from conversion to damage control",
            "steps": [
                "1. Character starts with conversion goal",
                "2. Negative sentiment detected",
                "3. Switch to damage control goal",
                "4. After issue resolved, switch back to conversion"
            ]
        },
        "workflow_example": {
            "monday": "Set conversion goal for Bitfoot",
            "wednesday": "Negative mentions detected → Switch to damage control",
            "friday": "Issue resolved → Switch back to conversion",
            "next_monday": "Switch to brand awareness goal"
        }
    }


@router.post("/preview")
async def preview_goal_plan(
    request: SetGoalRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Preview the LLM-generated goal plan without creating it.
    Useful for seeing what will be created before committing.
    """
    try:
        goal_manager = req.app.goal_manager
        
        logger.info(f"Generating goal plan preview for character {request.character_id}")
        
        # Generate goal plan (without saving)
        goal_plan = await goal_manager.create_goal_plan_with_llm(
            character_id=request.character_id,
            platform=request.platform,
            goal_prompt=request.goal_prompt,
            priority=request.priority
        )
        
        # Override with any user-provided specifics
        if request.goal_type:
            goal_plan["goal_type"] = request.goal_type
        if request.target_metrics:
            goal_plan["target_metrics"].update(request.target_metrics)
        if request.duration_days:
            goal_plan["duration_days"] = request.duration_days
        if request.context:
            goal_plan["context"].update(request.context)
        
        return {
            "success": True,
            "preview": goal_plan,
            "message": "Goal plan generated successfully"
        }
        
    except Exception as e:
        logger.error(f"Error generating goal plan preview: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/pause")
async def pause_goal(
    request: GoalControlRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Pause a specific goal or all active goals for a character.
    """
    try:
        goal_manager = req.app.goal_manager
        
        success = await goal_manager.pause_goal(
            character_id=request.character_id,
            goal_id=request.goal_id
        )
        
        if success:
            message = f"Goal {'(ID: ' + request.goal_id + ')' if request.goal_id else 'goals'} paused successfully for character {request.character_id}"
            return {
                "success": True,
                "message": message,
                "action": "paused",
                "character_id": request.character_id,
                "goal_id": request.goal_id
            }
        else:
            raise HTTPException(status_code=404, detail="Goal not found or already paused")
        
    except Exception as e:
        logger.error(f"Error pausing goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/resume")
async def resume_goal(
    request: GoalControlRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Resume a specific paused goal or all paused goals for a character.
    """
    try:
        goal_manager = req.app.goal_manager
        
        success = await goal_manager.resume_goal(
            character_id=request.character_id,
            goal_id=request.goal_id
        )
        
        if success:
            message = f"Goal {'(ID: ' + request.goal_id + ')' if request.goal_id else 'goals'} resumed successfully for character {request.character_id}"
            return {
                "success": True,
                "message": message,
                "action": "resumed",
                "character_id": request.character_id,
                "goal_id": request.goal_id
            }
        else:
            raise HTTPException(status_code=404, detail="Goal not found or not paused")
        
    except Exception as e:
        logger.error(f"Error resuming goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/stop")
async def stop_goal(
    request: GoalControlRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Stop a specific goal or all active/paused goals for a character permanently.
    """
    try:
        goal_manager = req.app.goal_manager
        
        success = await goal_manager.stop_goal(
            character_id=request.character_id,
            goal_id=request.goal_id,
            reason=request.reason or "manually_stopped"
        )
        
        if success:
            message = f"Goal {'(ID: ' + request.goal_id + ')' if request.goal_id else 'goals'} stopped successfully for character {request.character_id}"
            return {
                "success": True,
                "message": message,
                "action": "stopped",
                "character_id": request.character_id,
                "goal_id": request.goal_id,
                "reason": request.reason or "manually_stopped"
            }
        else:
            raise HTTPException(status_code=404, detail="Goal not found or already stopped")
        
    except Exception as e:
        logger.error(f"Error stopping goal: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/get/{character_id}/{goal_id}")
async def get_goal_by_id(
    character_id: str,
    goal_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """Get a specific goal by ID."""
    try:
        goal_manager = req.app.goal_manager
        goal = await goal_manager.get_goal_by_id(character_id, goal_id)
        
        if not goal:
            raise HTTPException(status_code=404, detail="Goal not found")
        
        return {
            "success": True,
            "character_id": character_id,
            "goal": clean_goal_for_json(goal)
        }
        
    except Exception as e:
        logger.error(f"Error getting goal by ID: {e}")
        raise HTTPException(status_code=500, detail=str(e))