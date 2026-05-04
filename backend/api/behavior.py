#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Behavior Management API

This module provides REST API endpoints for managing character behaviors.
It handles creation, execution, monitoring, and modification of autonomous
character behaviors across different social media platforms.
"""

from typing import Dict, List, Any, Optional
from fastapi import APIRouter, HTTPException, Depends, Request, Path, Body, status
from pydantic import BaseModel, Field

from middleware.auth_middleware import get_current_user
from modules.user.user import User
from utils.logger import get_logger

logger = get_logger(__name__)
router = APIRouter(prefix="/behavior", tags=["behavior"])


class BehaviorPromptRequest(BaseModel):
    """Request model for creating behavior plans from natural language prompts."""
    behavior_prompt: str = Field(..., description="Natural language behavior description")
    platform: str = Field(..., description="Target platform (e.g., 'twitter', 'instagram')")
    name: Optional[str] = Field(None, description="Optional custom name for the behavior")


class BehaviorUpdateRequest(BaseModel):
    """Request model for updating existing behavior plans."""
    name: Optional[str] = Field(None, description="Updated behavior name")
    plan: Optional[Dict[str, Any]] = Field(None, description="Complete behavior plan override")
    status: Optional[str] = Field(None, description="Behavior status (active, inactive, paused)")
    behavior_prompt: Optional[str] = Field(None, description="New prompt to regenerate behavior")


class BehaviorResponse(BaseModel):
    """Standard response model for individual behavior operations."""
    success: bool
    behavior_id: Optional[str] = None
    plan: Optional[Dict[str, Any]] = None
    status: Optional[str] = None
    error: Optional[str] = None
    message: Optional[str] = None


class BehaviorListResponse(BaseModel):
    """Response model for behavior listing operations."""
    success: bool
    behaviors: Optional[List[Dict[str, Any]]] = None
    total: Optional[int] = None
    error: Optional[str] = None


async def verify_character_ownership(
    character_id: str, 
    user_id: str, 
    character_manager
) -> None:
    """
    Verify that the user owns the specified character.
    
    Args:
        character_id: Character ID to verify
        user_id: User ID attempting access
        character_manager: Character manager instance
        
    Raises:
        HTTPException: If character not found or access denied
    """
    character = await character_manager.get_character(character_id)
    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Character not found"
        )
    
    if character.owner_id != user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access denied: You don't own this character"
        )


async def verify_character_access(
    character_id: str, 
    user_id: str, 
    character_manager,
    allow_public: bool = True
) -> Any:
    """
    Verify character access (ownership or public visibility).
    
    Args:
        character_id: Character ID to verify
        user_id: User ID attempting access
        character_manager: Character manager instance
        allow_public: Whether to allow access to public characters
        
    Returns:
        Character object if access is granted
        
    Raises:
        HTTPException: If character not found or access denied
    """
    character = await character_manager.get_character(character_id)
    if not character:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Character not found"
        )
    
    has_access = (
        character.owner_id == user_id or 
        (allow_public and getattr(character, 'is_public', False))
    )
    
    if not has_access:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, 
            detail="Access denied: Insufficient permissions"
        )
    
    return character


@router.post("/characters/{character_id}/create", response_model=BehaviorResponse)
async def create_character_behavior(
    character_id: str = Path(..., description="Target character ID"),
    request: BehaviorPromptRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Create a new autonomous behavior plan for a character.
    
    This endpoint accepts a natural language prompt describing the desired
    behavior and generates a structured behavior plan using AI.
    
    Args:
        character_id: Target character ID for behavior creation
        request: Behavior creation request containing prompt and platform
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorResponse: Created behavior information and plan
        
    Raises:
        HTTPException: When character not owned, creation fails, or server error
    """
    try:
        logger.info(
            f"Creating behavior for character {character_id}",
            extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': request.platform
            }
        )
        
        await verify_character_ownership(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        result = await req.app.behavior_manager.create_behavior_plan(
            character_id=character_id,
            platform=request.platform,
            behavior_prompt=request.behavior_prompt
        )
    
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=result.get("error", "Failed to create behavior plan")
            )
        
        logger.info(
            f"Behavior created successfully: {result.get('behavior_id')}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error creating behavior: {str(e)}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create behavior: {str(e)}"
        )


@router.post("/characters/{character_id}/behaviors/{behavior_id}/start", response_model=BehaviorResponse)
async def start_behavior(
    character_id: str = Path(..., description="Character ID"),
    behavior_id: str = Path(..., description="Behavior ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Start executing a behavior plan autonomously.
    
    Args:
        character_id: Character ID that owns the behavior
        behavior_id: Behavior ID to start executing
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorResponse: Start operation result and status
        
    Raises:
        HTTPException: When character not owned, start fails, or server error
    """
    try:
        logger.info(
            f"Starting behavior {behavior_id}",
            extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'behavior_id': behavior_id
            }
        )
        
        await verify_character_ownership(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        result = await req.app.behavior_manager.start_behavior(behavior_id)
    
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=result.get("error", "Failed to start behavior")
            )
        
        logger.info(
            f"Behavior started successfully",
            extra={
                'user_id': current_user['user_id'],
                'behavior_id': behavior_id
            }
        )
    
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error starting behavior: {str(e)}",
            extra={
                'user_id': current_user['user_id'],
                'behavior_id': behavior_id
            }
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to start behavior: {str(e)}"
        )


@router.post("/characters/{character_id}/behaviors/{behavior_id}/stop", response_model=BehaviorResponse)
async def stop_behavior(
    character_id: str = Path(..., description="Character ID"),
    behavior_id: str = Path(..., description="Behavior ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Stop executing a behavior plan.
    
    Args:
        character_id: Character ID that owns the behavior
        behavior_id: Behavior ID to stop executing
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorResponse: Stop operation result and status
        
    Raises:
        HTTPException: When character not owned, stop fails, or server error
    """
    try:
        logger.info(
            f"Stopping behavior {behavior_id}",
            extra={
                'user_id': current_user['user_id'],
                'behavior_id': behavior_id
            }
        )
        
        await verify_character_ownership(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        result = await req.app.behavior_manager.stop_behavior(behavior_id)
    
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail=result.get("error", "Failed to stop behavior")
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error stopping behavior: {str(e)}",
            extra={'behavior_id': behavior_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to stop behavior: {str(e)}"
        )


@router.delete("/characters/{character_id}/behaviors/{behavior_id}", response_model=BehaviorResponse)
async def delete_behavior(
    character_id: str = Path(..., description="Character ID"),
    behavior_id: str = Path(..., description="Behavior ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Permanently delete a behavior plan.
    
    Args:
        character_id: Character ID that owns the behavior
        behavior_id: Behavior ID to delete
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorResponse: Delete operation result
        
    Raises:
        HTTPException: When character not owned, behavior not found, or server error
    """
    try:
        logger.info(
            f"Deleting behavior {behavior_id}",
            extra={'user_id': current_user['user_id'], 'behavior_id': behavior_id}
        )
        
        await verify_character_ownership(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        result = await req.app.behavior_manager.delete_behavior(behavior_id)
    
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=result.get("error", "Behavior not found")
            )
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error deleting behavior: {str(e)}",
            extra={'behavior_id': behavior_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete behavior: {str(e)}"
        )


@router.put("/characters/{character_id}/behaviors/{behavior_id}", response_model=BehaviorResponse)
async def update_behavior(
    character_id: str = Path(..., description="Character ID"),
    behavior_id: str = Path(..., description="Behavior ID"),
    update_request: BehaviorUpdateRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Update an existing behavior plan.
    
    Args:
        character_id: Character ID that owns the behavior
        behavior_id: Behavior ID to update
        update_request: Update data containing fields to modify
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorResponse: Update operation result and updated behavior data
        
    Raises:
        HTTPException: When character not owned, no updates provided, behavior not found, or server error
    """
    try:
        logger.info(
            f"Updating behavior {behavior_id}",
            extra={'user_id': current_user['user_id'], 'behavior_id': behavior_id}
        )
        
        await verify_character_ownership(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        updates = update_request.model_dump(exclude_unset=True)
        
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, 
                detail="No updates provided"
            )
        
        result = await req.app.behavior_manager.update_behavior(behavior_id, updates)
        
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=result.get("error", "Behavior not found")
            )
        
        logger.info(
            f"Behavior updated successfully",
            extra={
                'user_id': current_user['user_id'],
                'behavior_id': behavior_id,
                'updates': list(updates.keys())
            }
        )
        
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error updating behavior: {str(e)}",
            extra={'behavior_id': behavior_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update behavior: {str(e)}"
        )


@router.get("/characters/{character_id}/behaviors/{behavior_id}", response_model=BehaviorResponse)
async def get_behavior(
    character_id: str = Path(..., description="Character ID"),
    behavior_id: str = Path(..., description="Behavior ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Retrieve a specific behavior plan with its current status.
    
    Args:
        character_id: Character ID that owns the behavior
        behavior_id: Behavior ID to retrieve
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorResponse: Behavior data, plan, and current status
        
    Raises:
        HTTPException: When character access denied, behavior not found, or server error
    """
    try:
        await verify_character_access(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        result = await req.app.behavior_manager.get_behavior(behavior_id)
        
        if not result.get("success"):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, 
                detail=result.get("error", "Behavior not found")
            )
        
        behavior_data = result.get("behavior", {})
        
        return {
            "success": True,
            "behavior_id": behavior_data.get("_id"),
            "plan": behavior_data.get("plan"),
            "status": behavior_data.get("status"),
            "message": "Behavior retrieved successfully"
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting behavior: {str(e)}",
            extra={'behavior_id': behavior_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get behavior: {str(e)}"
        )


@router.get("/characters/{character_id}/behaviors", response_model=BehaviorListResponse)
async def list_behaviors(
    character_id: str = Path(..., description="Character ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    List all behaviors for a specific character.
    
    Args:
        character_id: Character ID to list behaviors for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorListResponse: List of behaviors and total count
        
    Raises:
        HTTPException: When character access denied or server error
    """
    try:
        await verify_character_access(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        result = await req.app.behavior_manager.list_behaviors(character_id)
        
        return {
            "success": True,
            "behaviors": result.get("behaviors", []) if result else [],
            "total": len(result.get("behaviors", [])) if result else 0
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error listing behaviors: {str(e)}",
            extra={'character_id': character_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list behaviors: {str(e)}"
        )


@router.get("/characters/{character_id}/behaviors/{behavior_id}/status")
async def get_behavior_status(
    character_id: str = Path(..., description="Character ID"),
    behavior_id: str = Path(..., description="Behavior ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get detailed execution status and metrics for a behavior.
    
    Args:
        character_id: Character ID that owns the behavior
        behavior_id: Behavior ID to get status for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        Dict containing behavior status, execution metrics, and timestamps
        
    Raises:
        HTTPException: When character access denied, behavior not found, or server error
    """
    try:
        await verify_character_access(
            character_id, 
            current_user['user_id'], 
            req.app.character_manager
        )
        
        behavior_manager = req.app.behavior_manager
        
        if not hasattr(behavior_manager, 'get_behavior_status'):
            result = await behavior_manager.get_behavior(behavior_id)
            if result.get("success"):
                behavior_data = result.get("behavior", {})
                return {
                    "success": True,
                    "status": behavior_data.get("status", "unknown"),
                    "last_run": behavior_data.get("last_run", {}),
                    "created_at": behavior_data.get("created_at"),
                    "updated_at": behavior_data.get("updated_at")
                }
            else:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Behavior not found"
                )
        else:
            result = await behavior_manager.get_behavior_status(behavior_id)
            
            if not result.get("success"):
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, 
                    detail="Behavior status not found"
                )
            
            return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error getting behavior status: {str(e)}",
            extra={'behavior_id': behavior_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get behavior status: {str(e)}"
        )


@router.get("/characters/with-behaviors", response_model=BehaviorListResponse)
async def list_characters_with_behaviors(
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get all characters owned by the user that have behavior plans configured.
    
    Returns a summary of characters with their associated behaviors,
    useful for dashboard and overview displays.
    
    Args:
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        BehaviorListResponse: List of characters with their behaviors and counts
        
    Raises:
        HTTPException: When database access fails or server error
    """
    try:
        db = req.app.mongodb
        user_id = current_user['user_id']
        
        user_characters = await db.characters.find({
            "owner_id": user_id
        }).to_list(length=None)
        
        if not user_characters:
            return {
                "success": True,
                "behaviors": [],
                "total": 0
            }
        
        character_ids = []
        character_map = {}
        
        for character in user_characters:
            character_id = (
                str(character.get("character_id")) or 
                str(character.get("_id")) or 
                str(character.get("id"))
            )
            
            if character_id:
                character_ids.append(character_id)
                character_map[character_id] = {
                    "name": character.get("name") or character.get("character_name", ""),
                    "description": character.get("description") or character.get("bio", ""),
                    "avatar": character.get("avatar_url") or character.get("avatar", "")
                }
        
        behaviors = await db.behaviors.find({
            "character_id": {"$in": character_ids}
        }).to_list(length=None)
        
        characters_with_behaviors = {}
        
        for behavior in behaviors:
            character_id = behavior.get("character_id")
            behavior_id = behavior.get("behavior_id") or str(behavior.get("_id"))
            
            if character_id and behavior_id:
                if character_id not in characters_with_behaviors:
                    char_info = character_map.get(character_id, {})
                    characters_with_behaviors[character_id] = {
                        "character_id": character_id,
                        "character_name": char_info.get("name", ""),
                        "character_description": char_info.get("description", ""),
                        "character_avatar": char_info.get("avatar", ""),
                        "behavior_count": 0,
                        "behaviors": []
                    }
                
                behavior_info = {
                    "behavior_id": behavior_id,
                    "name": behavior.get("name", ""),
                    "platform": behavior.get("platform", ""),
                    "status": behavior.get("status", ""),
                    "created_at": behavior.get("created_at"),
                    "last_executed": behavior.get("last_executed"),
                    "execution_count": behavior.get("execution_count", 0)
                }
                
                characters_with_behaviors[character_id]["behaviors"].append(behavior_info)
                characters_with_behaviors[character_id]["behavior_count"] += 1
        
        result_list = list(characters_with_behaviors.values())
        
        logger.info(
            f"Listed {len(result_list)} characters with behaviors",
            extra={
                'user_id': user_id,
                'character_count': len(result_list),
                'total_behaviors': sum(char.get("behavior_count", 0) for char in result_list)
            }
        )
        
        return {
            "success": True,
            "behaviors": result_list,
            "total": len(result_list)
        }
        
    except Exception as e:
        logger.error(
            f"Error listing characters with behaviors: {str(e)}",
            extra={'user_id': current_user['user_id']}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to list characters with behaviors: {str(e)}"
        )