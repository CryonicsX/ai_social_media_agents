#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Social Media API endpoints for the AI Character Agent System.
Provides platform-agnostic routes for social media integration and management.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta
from fastapi import APIRouter, HTTPException, Body, Query, Path, Request, status as http_status, Depends
from pydantic import BaseModel, Field

from middleware.auth_middleware import get_current_user
from modules.user.user import User
from utils.logger import get_logger
from utils.character_lookup import find_character_flexible

logger = get_logger(__name__)

class SocialConnectRequest(BaseModel):
    """Request model for connecting to a social platform."""
    platform: str = Field(..., description="Social platform to connect to (twitter, instagram, etc.)")
    credentials: Dict[str, Any] = Field(..., description="Platform-specific credentials")

class ContentCreateRequest(BaseModel):
    """Request model for creating content on any platform."""
    content: Optional[str] = Field(None, description="Content text")
    media_paths: Optional[List[str]] = Field(None, description="Media file paths")
    scheduled_time: Optional[datetime] = Field(None, description="Scheduled publish time")
    platform_options: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific options")

class ContentSearchRequest(BaseModel):
    """Request model for searching content on any platform."""
    query: str = Field(..., description="Search query")
    count: int = Field(20, description="Number of results", ge=1, le=100)
    cursor: Optional[str] = Field(None, description="Pagination cursor")
    analyze: bool = Field(True, description="Whatever to analyze search results with AI")
    platform_options: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific options")

class FeedRequest(BaseModel):
    """Request model for getting feed from any platform."""
    count: int = Field(20, description="Number of items to retrieve", ge=1, le=100)
    cursor: Optional[str] = Field(None, description="Pagination cursor")
    analyze: bool = Field(True, description="Whatever to analyze feed results with AI")
    platform_options: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific options")

class ConnectionResponse(BaseModel):
    """Response model for platform connection operations."""
    success: bool
    platform: Optional[str] = None
    username: Optional[str] = None
    display_name: Optional[str] = None
    error: Optional[str] = None

class ContentResponse(BaseModel):
    """Response model for content-related operations."""
    success: bool
    post_id: Optional[str] = None
    platform_post_id: Optional[str] = None
    url: Optional[str] = None
    scheduled: Optional[bool] = None
    scheduled_time: Optional[str] = None
    platform: Optional[str] = None
    error: Optional[str] = None

class SearchResponse(BaseModel):
    """Response model for search operations."""
    success: bool
    items: Optional[List[Dict[str, Any]]] = None
    next_cursor: Optional[str] = None
    platform: Optional[str] = None
    actionable_tweets: Optional[List[Dict[str, Any]]] = None
    research_info: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class FeedResponse(BaseModel):
    """Response model for feed operations."""
    success: bool
    items: Optional[List[Dict[str, Any]]] = None
    next_cursor: Optional[str] = None
    platform: Optional[str] = None
    actionable_tweets: Optional[List[Dict[str, Any]]] = None
    research_info: Optional[Dict[str, Any]] = None
    error: Optional[str] = None

class InteractionResponse(BaseModel):
    """Response model for interactions."""
    success: bool
    content_id: Optional[str] = None
    action: Optional[str] = None
    platform: Optional[str] = None
    error: Optional[str] = None

class ResearchRequest(BaseModel):
    """Request model for researching a topic on a platform."""
    topic: str = Field(..., description="Topic to research")
    starting_query: Optional[str] = Field(None, description="Starting search query (optional)")
    platform_options: Dict[str, Any] = Field(default_factory=dict, description="Platform-specific options")

class ResearchResponse(BaseModel):
    """Response model for research operations."""
    success: bool
    topic: Optional[str] = None
    findings: Optional[List[str]] = None
    summary: Optional[str] = None
    sources: Optional[List[Dict[str, Any]]] = None
    error: Optional[str] = None

class SocialStatsResponse(BaseModel):
    """Response model for social media statistics."""
    total_followers: int
    followers_growth: int
    engagement_rate: float
    total_engagements: int
    total_posts: int
    posts_this_month: int
    platforms_count: int
    connected_platforms: List[str]
    follower_growth_data: List[Dict[str, Any]]
    engagement_by_type: Dict[str, Any]
    top_performing_posts: List[Dict[str, Any]]

router = APIRouter(prefix="/social", tags=["social"])

async def check_platform_supported(platform: str, integrations_manager) -> bool:
    """
    Check if the requested platform is supported by the system.
    
    Args:
        platform: Platform name to check
        integrations_manager: Integration manager instance
        
    Returns:
        True if platform is supported, False otherwise
    """
    return platform in integrations_manager.platform_adapters

async def verify_character_ownership(character_id: str, user_id: str, character_manager) -> None:
    """
    Verify that the user owns the specified character.
    
    Args:
        character_id: Character ID to check
        user_id: User ID to verify ownership
        character_manager: Character manager instance
        
    Raises:
        HTTPException: If character not found or user doesn't own it
    """
    character = await character_manager.get_character(character_id)
    if not character:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Character not found"
        )
    
    if character.owner_id != user_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN, 
            detail="You don't have permission to access this character"
        )

def check_user_limits(current_user: dict, limit_type: str, increment: int = 1) -> bool:
    """
    Simple user limit checking - can be enhanced later with database tracking.
    
    Args:
        current_user: Current authenticated user
        limit_type: Type of limit to check
        increment: Amount to increment by
        
    Returns:
        True if within limits, False otherwise
    """
    return True

@router.post("/characters/{character_id}/connect", response_model=ConnectionResponse)
async def connect_platform(
    character_id: str = Path(..., description="Character ID"),
    request: SocialConnectRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Connect a character to a social platform.
    
    Args:
        character_id: Character ID to connect to social platform
        request: Connection request containing platform and credentials
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        ConnectionResponse: Connection result with platform details
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), limits exceeded (403), or connection fails (400/500)
    """
    try:
        logger.debug(f"Connecting character {character_id} to {request.platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': request.platform
        })
        
        if not await check_platform_supported(request.platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform access attempt", extra={
                'user_id': current_user['user_id'],
                'platform': request.platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {request.platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        if not check_user_limits(current_user, "max_social_connections", 1):
            logger.warning(f"User exceeded social connection limits", extra={
                'user_id': current_user['user_id'],
                'platform': request.platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Social connection limit exceeded"
            )
        
        result = await req.app.character_manager.connect_social_platform(
            character_id,
            request.platform,
            request.credentials
        )
        print(result)
        if not result["success"]:
            logger.error(f"Failed to connect to platform", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': request.platform,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Platform connected successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': request.platform
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error connecting platform: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': request.platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to connect platform: {str(e)}"
        )

@router.delete("/characters/{character_id}/platforms/{platform}", status_code=http_status.HTTP_200_OK)
async def disconnect_platform(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform to disconnect from"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Disconnect a character from a social platform.
    
    Args:
        character_id: Character ID to disconnect from platform
        platform: Platform name to disconnect from
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        Dict containing disconnection result
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or disconnection fails (400/500)
    """
    try:
        logger.debug(f"Disconnecting character {character_id} from {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform disconnect attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        result = await req.app.character_manager.disconnect_social_platform(
            character_id,
            platform
        )
        
        if not result["success"]:
            logger.error(f"Failed to disconnect from platform", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Platform disconnected successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error disconnecting platform: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to disconnect platform: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/post", response_model=ContentResponse)
async def create_post(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    request: ContentCreateRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Create a post on a social platform.
    
    Args:
        character_id: Character ID to create post for
        platform: Platform name (twitter, instagram, etc.)
        request: Post creation request with content and options
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        ContentResponse: Post creation result with post details
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or post creation fails (400/500)
    """
    try:
        logger.debug(f"Creating post on {platform} for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_length': len(request.content) if request.content else 0
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform post attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        context = {}
        platform_options = request.platform_options or {}
        
        if "topic" in platform_options:
            context["topic"] = platform_options["topic"]
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "post",
            content=request.content,
            media_paths=request.media_paths,
            scheduled_time=request.scheduled_time,
            context=context,
            **platform_options
        )
        
        if not result["success"]:
            logger.error(f"Failed to create post", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Post created successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'post_id': result.get("post_id")
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating post: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create post: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/search", response_model=SearchResponse)
async def search_content(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    request: ContentSearchRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Search for content on a social platform.
    
    Args:
        character_id: Character ID to perform search for
        platform: Platform name (twitter, instagram, etc.)
        request: Search request with query and options
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        SearchResponse: Search results with optional analysis
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or search fails (400/500)
    """
    try:
        logger.debug(f"Searching content on {platform} for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'query': request.query
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform search attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        kwargs = {
            "query": request.query,
            "count": request.count,
            "cursor": request.cursor,
            "analyze": request.analyze
        }
        
        kwargs.update(request.platform_options)
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "search",
            kwargs=kwargs
        )
        
        if not result["success"]:
            logger.error(f"Failed to search content", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Content search completed successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'results_count': len(result.get("items", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching content: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search content: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/feed", response_model=FeedResponse)
async def get_feed(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    request: FeedRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get the feed from a social platform.
    
    Args:
        character_id: Character ID to get feed for
        platform: Platform name (twitter, instagram, etc.)
        request: Feed request with count and options
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        FeedResponse: Feed results with optional analysis
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or feed retrieval fails (400/500)
    """
    try:
        logger.debug(f"Getting feed from {platform} for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'count': request.count
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform feed attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        kwargs = {
            "count": request.count,
            "cursor": request.cursor,
            "analyze": request.analyze
        }
        
        kwargs.update(request.platform_options)
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "get_feed",
            kwargs=kwargs
        )
        
        if not result["success"]:
            logger.error(f"Failed to get feed", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Feed retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'items_count': len(result.get("items", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting feed: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get feed: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/content/{content_id}/like", response_model=InteractionResponse)
async def like_content(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    content_id: str = Path(..., description="Content ID to like"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Like content on a social platform.
    
    Args:
        character_id: Character ID to perform like action for
        platform: Platform name (twitter, instagram, etc.)
        content_id: Content ID to like
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        InteractionResponse: Like operation result
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or like fails (400/500)
    """
    try:
        logger.debug(f"Liking content on {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform like attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "like",
            kwargs={"content_id": content_id}
        )
        
        if not result["success"]:
            logger.error(f"Failed to like content", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'content_id': content_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Content liked successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error liking content: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to like content: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/content/{content_id}/share", response_model=ContentResponse)
async def share_content(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    content_id: str = Path(..., description="Content ID to share"),
    platform_options: Dict[str, Any] = Body({}, embed=True),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Share/repost content on a social platform.
    
    Args:
        character_id: Character ID to perform share action for
        platform: Platform name (twitter, instagram, etc.)
        content_id: Content ID to share/repost
        platform_options: Optional platform-specific sharing options
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        ContentResponse: Share operation result with new post details
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or share fails (400/500)
    """
    try:
        logger.debug(f"Sharing content on {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform share attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        kwargs = {"content_id": content_id}
        
        kwargs.update(platform_options)
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "share",
            kwargs=kwargs
        )
        
        if not result["success"]:
            logger.error(f"Failed to share content", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'content_id': content_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Content shared successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'post_id': result.get("post_id")
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error sharing content: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to share content: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/content/{content_id}/reply", response_model=ContentResponse)
async def reply_to_content(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    content_id: str = Path(..., description="Content ID to reply to"),
    request: ContentCreateRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Reply to content on a platform.
    
    Args:
        character_id: Character ID
        platform: Platform name (twitter, instagram, etc.)
        content_id: Content ID to reply to
        request: Reply content request
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Reply result
    """
    try:
        logger.debug(f"Replying to content on {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'reply_length': len(request.content) if request.content else 0
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform reply attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        

        context = {}
        platform_options = request.platform_options or {}
        
        if "topic" in platform_options:
            context["topic"] = platform_options["topic"]
        
        platform_options["content_id"] = content_id
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "reply",
            content=request.content,
            media_paths=request.media_paths,
            scheduled_time=request.scheduled_time,
            context=context,
            **platform_options
        )
        
        if not result["success"]:
            logger.error(f"Failed to reply to content", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'content_id': content_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Reply posted successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'reply_id': result.get("post_id")
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error replying to content: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to reply to content: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/research", response_model=ResearchResponse)
async def research_topic(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    request: ResearchRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Research a topic on a platform.
    
    Args:
        character_id: Character ID
        platform: Platform name (twitter, instagram, etc.)
        request: Research request
        req: Request object
        current_user: Authenticated user
        
    Returns:
        ResearchResponse: Research result
        
    Raises:
        HTTPException: When platform unsupported (400), character not owned (403), or research fails (400/500)
    """
    try:
        logger.debug(f"Researching topic on {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'topic': request.topic
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform research attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        
        result = await req.app.character_manager.research_platform_topic(
            character_id,
            platform,
            request.topic,
            request.starting_query
        )
        
        if not result["success"]:
            logger.error(f"Failed to research topic", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'topic': request.topic,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Topic research completed successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'topic': request.topic,
            'findings_count': len(result.get("findings", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error researching topic: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'topic': request.topic,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to research topic: {str(e)}"
        )

@router.delete("/characters/{character_id}/{platform}/content/{content_id}", response_model=InteractionResponse)
async def delete_content(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    content_id: str = Path(..., description="Content ID to delete"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Delete content on a platform.
    
    Args:
        character_id: Character ID
        platform: Platform name (twitter, instagram, etc.)
        content_id: Content ID to delete
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Deletion result
    """
    try:
        logger.debug(f"Deleting content on {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform delete attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "delete",
            kwargs={"content_id": content_id}
        )
        
        if not result["success"]:
            logger.error(f"Failed to delete content", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'content_id': content_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Content deleted successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting content: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'content_id': content_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete content: {str(e)}"
        )

@router.get("/posts")
async def get_all_posts(
    character_id: Optional[str] = Query(None, description="Optional character ID filter"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, description="Maximum number of posts to retrieve"),
    offset: int = Query(0, description="Offset for pagination"),
    sort_by: Optional[str] = Query("created_at", description="Sort field"),
    sort_order: Optional[str] = Query("desc", description="Sort order (asc/desc)"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get social posts for all characters owned by the user.
    
    Args:
        platform: Optional platform filter
        status: Optional status filter
        limit: Maximum number of posts to retrieve
        offset: Offset for pagination
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of posts from all user's characters
    """
    try:
        logger.debug(f"Getting posts for all characters", extra={
            'user_id': current_user['user_id'],
            'platform': platform,
            'limit': limit,
            'offset': offset
        })
        
        if platform and not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform posts request", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        result = await req.app.character_manager.get_social_posts(
            character_id,  # character_id can be None for all characters or specified for filtering
            platform,
            status,
            limit,
            offset,
            user_id=current_user['user_id'],
            sort_by=sort_by,
            sort_order=sort_order
        )
        
        if not result["success"]:
            logger.error(f"Failed to get all posts", extra={
                'user_id': current_user['user_id'],
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"All posts retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'posts_count': len(result.get("posts", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting all posts: {str(e)}", extra={
            'user_id': current_user['user_id']
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Internal server error: {str(e)}"
        )

@router.get("/characters/{character_id}/posts")
async def get_character_posts(
    character_id: str = Path(..., description="Character ID"),
    platform: Optional[str] = Query(None, description="Filter by platform"),
    status: Optional[str] = Query(None, description="Filter by status"),
    limit: int = Query(20, description="Maximum number of posts to retrieve"),
    offset: int = Query(0, description="Offset for pagination"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get social posts for a character across all platforms.
    
    Args:
        character_id: Character ID
        platform: Optional platform filter
        status: Optional status filter
        limit: Maximum number of posts to retrieve
        offset: Offset for pagination
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of posts
    """
    try:
        logger.debug(f"Getting posts for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'limit': limit,
            'offset': offset
        })
        
        if platform and not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform posts request", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id'] and not character.is_public:
            logger.warning(f"Unauthorized access to character posts", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'character_owner': character.owner_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN, 
                detail="You don't have permission to access this character's posts"
            )
        
        result = await req.app.character_manager.get_social_posts(
            character_id,
            platform,
            status,
            limit,
            offset
        )
        
        if not result["success"]:
            logger.error(f"Failed to get character posts", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Character posts retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'posts_count': len(result.get("posts", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting character posts: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get character posts: {str(e)}"
        )

@router.get("/characters/{character_id}/posts/{post_id}/metrics")
async def get_post_metrics(
    character_id: str = Path(..., description="Character ID"),
    post_id: str = Path(..., description="Post ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get metrics for a specific social post from a character.
    
    Args:
        character_id: Character ID
        post_id: Post ID
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Post metrics
    """
    try:
        logger.debug(f"Getting metrics for post {post_id} from character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'post_id': post_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        logger.debug(f"Character object type: {type(character)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id
        })
        
        if hasattr(character, '__dict__'):
            logger.debug(f"Character attributes: {list(character.__dict__.keys())}", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id
            })
        
        character_name = "Unknown"
        try:
            if isinstance(character, dict):
                character_name = character.get('name', character.get('character_name', 'Unknown'))
            else:
                for attr in ['name', 'character_name', 'display_name']:
                    if hasattr(character, attr):
                        value = getattr(character, attr)
                        if value:
                            character_name = value
                            break
            
            if character_name == "Unknown":
                db_character = await find_character_flexible(req.app.mongodb, character_id)
                if db_character:
                    character_name = db_character.get('name', db_character.get('character_name', 'Unknown'))
                    
        except Exception as name_error:
            logger.warning(f"Error getting character name: {name_error}", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id
            })
            character_name = "Unknown"
        
        logger.debug(f"Character name resolved: '{character_name}'", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'character_name': character_name
        })
        
        db = req.app.mongodb
        social_posts_collection = db.social_posts
        
        post_data = await social_posts_collection.find_one({
            "platform_post_id": post_id,
            "character_id": character_id
        })
        
        logger.debug(f"Database query result for post {post_id} from character {character_id}: {post_data is not None}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'post_id': post_id,
            'found': post_data is not None
        })
        
        if not post_data:
            logger.warning(f"Post not found for character {character_id}: {post_id}", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'post_id': post_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND, 
                detail="Post not found for this character"
            )
        
        platform = post_data.get("platform")
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform metrics request", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        cached_metrics = post_data.get("platform_metrics", {
            "likes": 0,
            "shares": 0,
            "comments": 0,
            "views": 0
        })
        
        live_metrics = cached_metrics.copy()
        metrics_updated = False
        
        try:
            character_name = getattr(character, 'name', getattr(character, 'character_name', 'Unknown'))
            
            logger.debug(f"Fetching live metrics for post {post_id} from character '{character_name}'", extra={
                'user_id': current_user['user_id'],
                'post_id': post_id,
                'platform': platform,
                'character_id': character_id,
                'character_name': character_name
            })
            
            social_accounts = getattr(character, 'social_accounts', {}) or {}
            platform_account = social_accounts.get(platform)
            
            if not platform_account or not platform_account.get('is_active', False):
                logger.warning(f"Character '{character_name}' (ID: {character_id}) has no active {platform} account", extra={
                    'user_id': current_user['user_id'],
                    'post_id': post_id,
                    'platform': platform,
                    'character_id': character_id,
                    'character_name': character_name
                })
                raise Exception(f"Character '{character_name}' has no active {platform} account")
            
            if platform == "twitter":
                cookies = platform_account.get('cookies', [])
                if not cookies:
                    logger.warning(f"Character '{character_name}' (ID: {character_id}) has no {platform} credentials (cookies)", extra={
                        'user_id': current_user['user_id'],
                        'post_id': post_id,
                        'platform': platform,
                        'character_id': character_id,
                        'character_name': character_name,
                        'cookies_count': len(cookies)
                    })
                    raise Exception(f"Character '{character_name}' has no {platform} credentials")
                
                logger.debug(f"Character '{character_name}' (ID: {character_id}) has {len(cookies)} cookies for {platform}", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'platform': platform,
                    'cookies_count': len(cookies)
                })
            
            metrics_result = await req.app.integrations_manager.get_platform_metrics(
                character_id,
                platform,
                post_id
            )
            print(f"metrics_result: {metrics_result}")
            if metrics_result["success"]:
                raw_metrics = metrics_result.get("metrics", {})
                
                if platform == "twitter":
                    live_metrics = {
                        "likes": raw_metrics.get("like_count", 0),
                        "shares": raw_metrics.get("retweet_count", 0) + raw_metrics.get("quote_count", 0),
                        "comments": raw_metrics.get("reply_count", 0),
                        "views": int(raw_metrics.get("view_count", 0)) if raw_metrics.get("view_count") else 0
                    }
                elif platform == "instagram":
                    live_metrics = {
                        "likes": raw_metrics.get("like_count", 0),
                        "shares": raw_metrics.get("share_count", 0),
                        "comments": raw_metrics.get("comment_count", 0),
                        "views": raw_metrics.get("view_count", 0)
                    }
                else:
                    live_metrics = {
                        "likes": raw_metrics.get("likes", raw_metrics.get("like_count", 0)),
                        "shares": raw_metrics.get("shares", raw_metrics.get("share_count", raw_metrics.get("retweet_count", 0))),
                        "comments": raw_metrics.get("comments", raw_metrics.get("comment_count", raw_metrics.get("reply_count", 0))),
                        "views": raw_metrics.get("views", raw_metrics.get("view_count", 0))
                    }
                
                for key, value in live_metrics.items():
                    if isinstance(value, str):
                        try:
                            live_metrics[key] = int(value)
                        except (ValueError, TypeError):
                            live_metrics[key] = 0
                    elif value is None:
                        live_metrics[key] = 0
                
                metrics_updated = True
                
                logger.debug(f"Live metrics retrieved and mapped successfully for character '{character_name}' (ID: {character_id})", extra={
                    'user_id': current_user['user_id'],
                    'post_id': post_id,
                    'platform': platform,
                    'character_id': character_id,
                    'character_name': character_name,
                    'raw_metrics': raw_metrics,
                    'mapped_metrics': live_metrics,
                    'live_likes': live_metrics.get('likes', 0),
                    'cached_likes': cached_metrics.get('likes', 0)
                })
                
                cached_likes = cached_metrics.get('likes', 0)
                live_likes = live_metrics.get('likes', 0)
                
                if abs(live_likes - cached_likes) >= max(1, cached_likes * 0.05):
                    try:
                        await social_posts_collection.update_one(
                            {
                                "platform_post_id": post_id,
                                "character_id": character_id
                            },
                            {
                                "$set": {
                                    "platform_metrics": live_metrics,
                                    "last_metrics_update": datetime.utcnow()
                                }
                            }
                        )
                        logger.debug(f"Updated cached metrics in database", extra={
                            'user_id': current_user['user_id'],
                            'post_id': post_id,
                            'platform': platform,
                            'character_id': character_id
                        })
                    except Exception as update_error:
                        logger.warning(f"Failed to update cached metrics: {update_error}", extra={
                            'user_id': current_user['user_id'],
                            'post_id': post_id,
                            'platform': platform,
                            'character_id': character_id
                        })
            else:
                logger.warning(f"Failed to get live metrics from {platform} for character '{character_name}' (ID: {character_id}): {metrics_result.get('error')}", extra={
                    'user_id': current_user['user_id'],
                    'post_id': post_id,
                    'platform': platform,
                    'character_id': character_id,
                    'character_name': character_name,
                    'error': metrics_result.get("error")
                })
                
        except Exception as metrics_error:
            character_name = getattr(character, 'name', getattr(character, 'character_name', 'Unknown'))
            logger.warning(f"Error fetching live metrics from {platform} for character '{character_name}' (ID: {character_id}), using cached: {metrics_error}", extra={
                'user_id': current_user['user_id'],
                'post_id': post_id,
                'platform': platform,
                'character_id': character_id,
                'character_name': character_name,
                'error': str(metrics_error)
            })
        
        total_engagement = (
            live_metrics.get('likes', 0) + 
            live_metrics.get('shares', 0) + 
            live_metrics.get('comments', 0)
        )
        
        engagement_rate = 0.0
        views = live_metrics.get('views', 0)
        if views > 0:
            engagement_rate = (total_engagement / views) * 100
        
        character_name = "Unknown"
        if hasattr(character, 'name') and character.name:
            character_name = character.name
        elif hasattr(character, 'character_name') and character.character_name:
            character_name = character.character_name
        elif isinstance(character, dict):
            character_name = character.get('name', character.get('character_name', 'Unknown'))
        
        result = {
            "success": True,
            "post": {
                "id": str(post_data.get("_id")),
                "platform_post_id": post_data.get("platform_post_id"),
                "platform": post_data.get("platform"),
                "content": post_data.get("content", ""),
                "status": post_data.get("status"),
                "created_at": post_data.get("created_at"),
                "published_at": post_data.get("published_at"),
                "url": post_data.get("url", ""),
                "character_id": character_id,
                "character_name": character_name
            },
            "metrics": {
                "likes": live_metrics.get('likes', 0),
                "shares": live_metrics.get('shares', 0),
                "comments": live_metrics.get('comments', 0),
                "views": live_metrics.get('views', 0),
                "total_engagement": total_engagement,
                "engagement_rate": round(engagement_rate, 2)
            },
            "metrics_source": "live" if metrics_updated else "cached",
            "metrics_comparison": {
                "likes_change": live_metrics.get('likes', 0) - cached_metrics.get('likes', 0),
                "shares_change": live_metrics.get('shares', 0) - cached_metrics.get('shares', 0),
                "comments_change": live_metrics.get('comments', 0) - cached_metrics.get('comments', 0),
                "views_change": live_metrics.get('views', 0) - cached_metrics.get('views', 0)
            }
        }
        
        logger.debug(f"Post metrics retrieved successfully for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'post_id': post_id,
            'metrics_source': result["metrics_source"],
            'total_engagement': total_engagement
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting post metrics for character {character_id}: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'post_id': post_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get post metrics: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/mentions", response_model=FeedResponse)
async def get_mentions(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    count: int = Query(20, description="Number of mentions to retrieve"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get mentions from a platform.
    
    Args:
        character_id: Character ID
        platform: Platform name (twitter, instagram, etc.)
        count: Number of mentions to retrieve
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of mentions with interaction data
    """
    try:
        logger.debug(f"Getting mentions from {platform} for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'count': count
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform mentions request", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        
        result = await req.app.character_manager.process_social_action(
            character_id,
            platform,
            "get_mentions",
            kwargs={"count": count}
        )
        
        if not result["success"]:
            logger.error(f"Failed to get mentions", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.debug(f"Mentions retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'mentions_count': len(result.get("items", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting mentions: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get mentions: {str(e)}"
        )

@router.get("/platforms", response_model=List[Dict[str, Any]])
async def get_available_platforms(
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get list of available social media platforms in the system.
    
    Args:
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of available platforms with their details
    """
    try:
        logger.debug(f"Getting available platforms for user {current_user['user_id']}", extra={
            'user_id': current_user['user_id']
        })
        
        if not hasattr(req.app, 'integrations_manager') or not req.app.integrations_manager:
            logger.warning(f"Integrations manager not available", extra={
                'user_id': current_user['user_id']
            })
            return []
        
        platform_adapters = req.app.integrations_manager.platform_adapters
        
        available_platforms = []
        for platform_name, adapter in platform_adapters.items():
            try:
                platform_info = {
                    "name": platform_name,
                    "display_name": platform_name.title(),
                    "status": "active",
                    "supported_actions": [],
                    "required_credentials": [],
                    "description": f"{platform_name.title()} social media platform"
                }
                
                if hasattr(adapter, 'get_supported_actions'):
                    platform_info["supported_actions"] = adapter.get_supported_actions()
                else:
                    platform_info["supported_actions"] = [
                        "post", "search", "get_feed", "like", "share", "reply", "delete"
                    ]
                
                if hasattr(adapter, 'get_required_credentials'):
                    platform_info["required_credentials"] = adapter.get_required_credentials()
                else:
                    if platform_name == "twitter":
                        platform_info["required_credentials"] = [
                            {
                                "name": "cookies",
                                "type": "array",
                                "description": "Authentication cookies from browser",
                                "required": True
                            },
                            {
                                "name": "language",
                                "type": "string",
                                "description": "Account language (e.g., 'en')",
                                "required": False,
                                "default": "en"
                            },
                            {
                                "name": "proxy",
                                "type": "string",
                                "description": "Proxy server URL (optional)",
                                "required": False
                            },
                            {
                                "name": "captcha_solver",
                                "type": "string",
                                "description": "Captcha solver service (optional)",
                                "required": False
                            }
                        ]
                    elif platform_name == "instagram":
                        platform_info["required_credentials"] = [
                            {
                                "name": "username",
                                "type": "string",
                                "description": "Instagram username",
                                "required": True
                            },
                            {
                                "name": "password",
                                "type": "string",
                                "description": "Instagram password",
                                "required": True
                            },
                            {
                                "name": "proxy",
                                "type": "string",
                                "description": "Proxy server URL (optional)",
                                "required": False
                            }
                        ]
                    else:
                        platform_info["required_credentials"] = [
                            {
                                "name": "credentials",
                                "type": "object",
                                "description": "Platform-specific credentials",
                                "required": True
                            }
                        ]
                
                try:
                    if hasattr(adapter, 'health_check'):
                        health_result = await adapter.health_check()
                        platform_info["status"] = "active" if health_result else "degraded"
                    else:
                        platform_info["status"] = "active"
                except Exception:
                    platform_info["status"] = "degraded"
                
                if platform_name == "twitter":
                    platform_info["description"] = "Twitter/X social media platform for microblogging and real-time updates"
                elif platform_name == "instagram":
                    platform_info["description"] = "Instagram visual social media platform for photos and stories"
                elif platform_name == "linkedin":
                    platform_info["description"] = "LinkedIn professional networking platform"
                elif platform_name == "facebook":
                    platform_info["description"] = "Facebook social networking platform"
                elif platform_name == "tiktok":
                    platform_info["description"] = "TikTok short-form video platform"
                elif platform_name == "youtube":
                    platform_info["description"] = "YouTube video sharing and streaming platform"
                
                available_platforms.append(platform_info)
                
            except Exception as e:
                logger.warning(f"Error getting info for platform {platform_name}: {e}", extra={
                    'user_id': current_user['user_id'],
                    'platform': platform_name
                })
                available_platforms.append({
                    "name": platform_name,
                    "display_name": platform_name.title(),
                    "status": "unknown",
                    "supported_actions": ["post", "search"],
                    "required_credentials": [],
                    "description": f"{platform_name.title()} social media platform"
                })
        
        available_platforms.sort(key=lambda x: x["name"])
        
        logger.debug(f"Retrieved {len(available_platforms)} available platforms", extra={
            'user_id': current_user['user_id'],
            'platforms_count': len(available_platforms),
            'platforms': [p["name"] for p in available_platforms]
        })
        
        return available_platforms
        
    except Exception as e:
        logger.error(f"Error getting available platforms: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'error': str(e)
        })
        return []

@router.get("/characters/{character_id}/platforms", response_model=List[Dict[str, Any]])
async def get_character_connected_platforms(
    character_id: str = Path(..., description="Character ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get list of platforms connected to a specific character.
    
    Args:
        character_id: Character ID
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of connected platforms with connection details
    """
    try:
        logger.debug(f"Getting connected platforms for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        connected_platforms = []
        social_accounts = character.social_accounts or {}
        
        for platform_name, account_data in social_accounts.items():
            if account_data and account_data.get('is_active', False):
                platform_info = {
                    "name": platform_name,
                    "display_name": platform_name.title(),
                    "status": "connected",
                    "username": account_data.get('username', ''),
                    "display_name_account": account_data.get('display_name', ''),
                    "connected_at": account_data.get('connected_at', ''),
                    "last_activity": account_data.get('last_activity', ''),
                    "profile_url": account_data.get('url', ''),
                    "follower_count": account_data.get('followers_count', 0),
                    "following_count": account_data.get('following_count', 0),
                    "verified": account_data.get('verified', False)
                }
                
                if platform_name == "twitter":
                    platform_info.update({
                        "tweet_count": account_data.get('tweet_count', 0),
                        "bio": account_data.get('bio', ''),
                        "location": account_data.get('location', ''),
                        "profile_image_url": account_data.get('profile_image_url', '')
                    })
                elif platform_name == "instagram":
                    platform_info.update({
                        "post_count": account_data.get('post_count', 0),
                        "bio": account_data.get('bio', ''),
                        "profile_image_url": account_data.get('profile_image_url', '')
                    })
                
                connected_platforms.append(platform_info)
        
        logger.debug(f"Retrieved {len(connected_platforms)} connected platforms for character", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'connected_count': len(connected_platforms)
        })
        
        return connected_platforms
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting character connected platforms: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get connected platforms: {str(e)}"
        )

@router.get("/platforms/{platform}/characters", response_model=List[Dict[str, Any]])
async def get_platform_connected_characters(
    platform: str = Path(..., description="Platform name (twitter, instagram, etc.)"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get list of characters connected to a specific platform.
    
    Args:
        platform: Platform name to filter by
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of characters connected to the platform with their account details
    """
    try:
        logger.debug(f"Getting characters connected to {platform}", extra={
            'user_id': current_user['user_id'],
            'platform': platform
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform characters request", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        characters_cursor = req.app.character_manager.db.characters.find({
            "owner_id": current_user['user_id']
        })
        user_characters = await characters_cursor.to_list(length=None)
        
        connected_characters = []
        
        for character in user_characters:
            social_accounts = character.get('social_accounts', {})
            platform_account = social_accounts.get(platform)
            
            if platform_account and platform_account.get('is_active', False):
                account_info = {
                    "character_id": str(character['_id']),
                    "character_name": character.get('name', character.get('character_name', '')),
                    "character_description": character.get('description', character.get('bio', '')),
                    "character_avatar": character.get('avatar_url', character.get('profile_image', '')),
                    "platform": platform,
                    "platform_account": {
                        "username": platform_account.get('username', ''),
                        "user_id": platform_account.get('user_id', ''),
                        "display_name": platform_account.get('display_name', ''),
                        "profile_image_url": platform_account.get('profile_image_url', ''),
                        "bio": platform_account.get('bio', ''),
                        "location": platform_account.get('location', ''),
                        "url": platform_account.get('url'),
                        "verified": platform_account.get('verified', False),
                        "followers_count": platform_account.get('followers_count', 0),
                        "following_count": platform_account.get('following_count', 0),
                        "connected_at": platform_account.get('connected_at'),
                        "last_activity": platform_account.get('last_activity'),
                        "auth_error": platform_account.get('auth_error', False),
                        "last_error": platform_account.get('last_error'),
                        "cookies": platform_account.get('cookies', []),
                        "has_cookies": bool(platform_account.get('cookies', [])),
                        "cookies_count": len(platform_account.get('cookies', []))
                    }
                }
                
                if platform == "twitter":
                    account_info["platform_account"].update({
                        "tweet_count": platform_account.get('tweet_count', 0),
                        "created_at": platform_account.get('created_at', ''),
                        "profile_banner_url": platform_account.get('profile_banner_url', ''),
                        "language": platform_account.get('language', 'en'),
                        "proxy": platform_account.get('proxy'),
                        "captcha_solver": platform_account.get('captcha_solver')
                    })
                elif platform == "instagram":
                    account_info["platform_account"].update({
                        "post_count": platform_account.get('post_count', 0),
                        "is_private": platform_account.get('is_private', False),
                        "is_business": platform_account.get('is_business', False),
                        "proxy": platform_account.get('proxy')
                    })
                elif platform == "linkedin":
                    account_info["platform_account"].update({
                        "headline": platform_account.get('headline', ''),
                        "industry": platform_account.get('industry', ''),
                        "connections_count": platform_account.get('connections_count', 0)
                    })
                elif platform == "facebook":
                    account_info["platform_account"].update({
                        "page_id": platform_account.get('page_id', ''),
                        "page_name": platform_account.get('page_name', ''),
                        "likes_count": platform_account.get('likes_count', 0)
                    })
                elif platform == "tiktok":
                    account_info["platform_account"].update({
                        "video_count": platform_account.get('video_count', 0),
                        "likes_count": platform_account.get('likes_count', 0)
                    })
                elif platform == "youtube":
                    account_info["platform_account"].update({
                        "channel_id": platform_account.get('channel_id', ''),
                        "subscriber_count": platform_account.get('subscriber_count', 0),
                        "video_count": platform_account.get('video_count', 0),
                        "view_count": platform_account.get('view_count', 0)
                    })
                
                account_info["connection_status"] = "active" if not platform_account.get('auth_error', False) else "error"
                account_info["connection_health"] = {
                    "is_active": platform_account.get('is_active', False),
                    "has_auth_error": platform_account.get('auth_error', False),
                    "last_error": platform_account.get('last_error'),
                    "last_successful_action": platform_account.get('last_successful_action'),
                    "credentials_valid": not platform_account.get('auth_error', False),
                    "has_valid_cookies": bool(platform_account.get('cookies', []))
                }
                
                connected_characters.append(account_info)
        
        connected_characters.sort(key=lambda x: x["character_name"])
        
        logger.debug(f"Retrieved {len(connected_characters)} characters connected to {platform}", extra={
            'user_id': current_user['user_id'],
            'platform': platform,
            'connected_count': len(connected_characters)
        })
        
        return connected_characters
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting platform connected characters: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get platform connected characters: {str(e)}"
        )

@router.get("/characters/connected", response_model=List[Dict[str, Any]])
async def get_all_connected_characters(
    platform: Optional[str] = Query(None, description="Filter by specific platform"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get all characters with their connected social platforms.
    
    Args:
        platform: Optional platform filter
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of characters with their connected platforms
    """
    try:
        logger.debug(f"Getting all connected characters", extra={
            'user_id': current_user['user_id'],
            'platform_filter': platform
        })
        
        if platform and not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform filter", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        characters_cursor = req.app.character_manager.db.characters.find({
            "owner_id": current_user['user_id']
        })
        user_characters = await characters_cursor.to_list(length=None)
        
        characters_with_connections = []
        
        for character in user_characters:
            social_accounts = character.get('social_accounts', {})
            
            if platform:
                platform_account = social_accounts.get(platform)
                if not platform_account or not platform_account.get('is_active', False):
                    continue
            
            connected_platforms = []
            for platform_name, account_data in social_accounts.items():
                if account_data and account_data.get('is_active', False):
                    platform_info = {
                        "platform": platform_name,
                        "username": account_data.get('username', ''),
                        "display_name": account_data.get('display_name', ''),
                        "profile_image_url": account_data.get('profile_image_url', ''),
                        "followers_count": account_data.get('followers_count', 0),
                        "following_count": account_data.get('following_count', 0),
                        "verified": account_data.get('verified', False),
                        "connected_at": account_data.get('connected_at'),
                        "connection_status": "active" if not account_data.get('auth_error', False) else "error",
                        "auth_error": account_data.get('auth_error', False),
                        "last_error": account_data.get('last_error'),
                        "cookies": account_data.get('cookies', []),
                        "has_cookies": bool(account_data.get('cookies', [])),
                        "cookies_count": len(account_data.get('cookies', []))
                    }
                    
                    if platform_name == "twitter":
                        platform_info["metrics"] = {
                            "tweet_count": account_data.get('tweet_count', 0),
                            "bio": account_data.get('bio', ''),
                            "location": account_data.get('location', ''),
                            "language": account_data.get('language', 'en'),
                            "proxy": account_data.get('proxy'),
                            "captcha_solver": account_data.get('captcha_solver')
                        }
                    elif platform_name == "instagram":
                        platform_info["metrics"] = {
                            "post_count": account_data.get('post_count', 0),
                            "bio": account_data.get('bio', ''),
                            "proxy": account_data.get('proxy')
                        }
                    
                    connected_platforms.append(platform_info)
            
            if connected_platforms:
                character_info = {
                    "character_id": str(character['_id']),
                    "character_name": character.get('name', character.get('character_name', '')),
                    "character_description": character.get('description', character.get('bio', '')),
                    "character_avatar": character.get('avatar_url', character.get('profile_image', '')),
                    "character_personality": character.get('personality', {}),
                    "created_at": character.get('created_at'),
                    "connected_platforms": connected_platforms,
                    "total_connections": len(connected_platforms),
                    "active_connections": len([p for p in connected_platforms if p["connection_status"] == "active"]),
                    "error_connections": len([p for p in connected_platforms if p["connection_status"] == "error"])
                }
                
                characters_with_connections.append(character_info)
        
        characters_with_connections.sort(key=lambda x: x["character_name"])
        
        logger.debug(f"Retrieved {len(characters_with_connections)} characters with connections", extra={
            'user_id': current_user['user_id'],
            'platform_filter': platform,
            'characters_count': len(characters_with_connections),
            'total_connections': sum(c["total_connections"] for c in characters_with_connections)
        })
        
        return characters_with_connections
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting connected characters: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'platform_filter': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get connected characters: {str(e)}"
        )

@router.post("/characters/{character_id}/{platform}/refresh", response_model=ConnectionResponse)
async def refresh_platform_connection(
    character_id: str = Path(..., description="Character ID"),
    platform: str = Path(..., description="Platform name"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Refresh a character's connection to a social platform using existing credentials.
    
    Args:
        character_id: Character ID
        platform: Platform name (twitter, instagram, etc.)
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Refresh result
    """
    try:
        logger.debug(f"Refreshing character {character_id} connection to {platform}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            logger.warning(f"Unsupported platform refresh attempt", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        logger.info(f"Refresh Debug: character_id={character_id}, user_id={current_user['user_id']}")
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        character = await req.app.character_manager.get_character(character_id)
        logger.info(f"Refresh Debug: character found = {character is not None}")
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        social_accounts = character.social_accounts or {}
        platform_account = social_accounts.get(platform)
        
        if not platform_account:
            logger.warning(f"No existing connection found for platform", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail=f"No existing connection found for {platform}. Please connect first."
            )
        
        stored_credentials = {}
        
        if platform == "twitter":
            cookies = platform_account.get('cookies', [])
            if not cookies:
                logger.warning(f"No stored cookies found for Twitter refresh", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'platform': platform
                })
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="No stored cookies found for Twitter. Please reconnect with new credentials."
                )
            
            stored_credentials = {
                "cookies": cookies,
                "language": platform_account.get('language', 'en'),
                "proxy": platform_account.get('proxy'),
                "captcha_solver": platform_account.get('captcha_solver')
            }
            
        elif platform == "instagram":
            username = platform_account.get('username')
            password = platform_account.get('password')
            
            if not username:
                logger.warning(f"No stored credentials found for Instagram refresh", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'platform': platform
                })
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="No stored credentials found for Instagram. Please reconnect with new credentials."
                )
            
            stored_credentials = {
                "username": username,
                "proxy": platform_account.get('proxy')
            }
            
            if password:
                stored_credentials["password"] = password
            else:
                session_data = platform_account.get('session_data')
                if session_data:
                    stored_credentials["session_data"] = session_data
                else:
                    raise HTTPException(
                        status_code=http_status.HTTP_400_BAD_REQUEST,
                        detail="No stored session data found for Instagram. Please reconnect with new credentials."
                    )
        
        else:
            stored_credentials = platform_account.get('credentials', {})
            if not stored_credentials:
                logger.warning(f"No stored credentials found for platform refresh", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'platform': platform
                })
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail=f"No stored credentials found for {platform}. Please reconnect with new credentials."
                )
        
        if not check_user_limits(current_user, "max_social_connections", 1):
            logger.warning(f"User exceeded social connection limits", extra={
                'user_id': current_user['user_id'],
                'platform': platform
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN,
                detail="Social connection limit exceeded"
            )
        
        result = await req.app.character_manager.connect_social_platform(
            character_id,
            platform,
            stored_credentials
        )
        
        if not result["success"]:
            logger.error(f"Failed to refresh platform connection", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform,
                'error': result.get("error")
            })
            
            try:
                await req.app.character_manager.db.characters.update_one(
                    {"character_id": character_id},
                    {
                        "$set": {
                            f"social_accounts.{platform}.auth_error": True,
                            f"social_accounts.{platform}.last_error": result.get("error", "Refresh failed"),
                            f"social_accounts.{platform}.last_refresh_attempt": datetime.utcnow()
                        }
                    }
                )
                logger.debug(f"Marked platform connection as having auth error", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'platform': platform
                })
            except Exception as update_error:
                logger.error(f"Failed to update auth error status: {update_error}", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'platform': platform
                })
            
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        try:
            await req.app.character_manager.db.characters.update_one(
                {"character_id": character_id},
                {
                    "$set": {
                        f"social_accounts.{platform}.auth_error": False,
                        f"social_accounts.{platform}.last_error": None,
                        f"social_accounts.{platform}.last_refresh": datetime.utcnow(),
                        f"social_accounts.{platform}.last_successful_action": datetime.utcnow()
                    }
                }
            )
        except Exception as update_error:
            logger.warning(f"Failed to update refresh timestamp: {update_error}", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'platform': platform
            })
        
        logger.debug(f"Platform connection refreshed successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform
        })
        
        result["refreshed"] = True
        result["refresh_time"] = datetime.utcnow().isoformat()
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error refreshing platform connection: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to refresh platform connection: {str(e)}"
        )

@router.get("/stats/overview", response_model=Dict[str, Any])
async def get_social_stats_overview(
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get social media statistics overview from character metrics.
    
    Args:
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Social media statistics overview
    """
    try:
        logger.debug(f"Getting social stats overview for user", extra={
            'user_id': current_user['user_id']
        })
        
        characters_cursor = req.app.character_manager.db.characters.find({
            "owner_id": current_user['user_id']
        })
        user_characters = await characters_cursor.to_list(length=None)
        
        connected_platforms = set()
        
        aggregated_metrics = {
            "total_conversations": 0,
            "total_messages": 0,
            "average_response_length": 0,
            "average_engagement_score": 0,
            "total_twitter_actions": 0,
            "total_check_timeline_actions": 0,
            "total_social_posts": 0,
            "total_reply_actions": 0,
            "total_search_actions": 0,
            "total_post_actions": 0,
            "total_like_actions": 0
        }
        
        character_count = 0
        total_response_length = 0
        total_engagement_score = 0
        
        for character in user_characters:
            character_metrics = character.get('metrics', {})
            
            for key in aggregated_metrics.keys():
                if key in ['average_response_length', 'average_engagement_score']:
                    if key == 'average_response_length':
                        total_response_length += character_metrics.get(key, 0)
                    elif key == 'average_engagement_score':
                        total_engagement_score += character_metrics.get(key, 0)
                else:
                    aggregated_metrics[key] += character_metrics.get(key, 0)
            
            if character_metrics:
                character_count += 1
            
            social_accounts = character.get('social_accounts', {})
            for platform_name, account_data in social_accounts.items():
                if account_data and account_data.get('is_active', False):
                    connected_platforms.add(platform_name)
        
        if character_count > 0:
            aggregated_metrics['average_response_length'] = round(total_response_length / character_count, 2)
            aggregated_metrics['average_engagement_score'] = round(total_engagement_score / character_count, 2)
        
        engagement_rate = 0.0
        if aggregated_metrics['total_social_posts'] > 0:
            total_interactions = (
                aggregated_metrics['total_like_actions'] + 
                aggregated_metrics['total_reply_actions'] + 
                aggregated_metrics['total_search_actions']
            )
            engagement_rate = (total_interactions / aggregated_metrics['total_social_posts']) * 100
        
        activity_score = 0.0
        if aggregated_metrics['total_twitter_actions'] > 0:
            action_types = [
                aggregated_metrics['total_post_actions'],
                aggregated_metrics['total_like_actions'],
                aggregated_metrics['total_reply_actions'],
                aggregated_metrics['total_search_actions'],
                aggregated_metrics['total_check_timeline_actions']
            ]
            
            active_action_types = sum(1 for action in action_types if action > 0)
            diversity_score = (active_action_types / 5) * 100  # 5 is max action types
            
            if aggregated_metrics['total_social_posts'] > 0:
                volume_score = min(100, (aggregated_metrics['total_twitter_actions'] / aggregated_metrics['total_social_posts']) * 10)
            else:
                volume_score = 0
            
            activity_score = (diversity_score * 0.4) + (volume_score * 0.6)
        
        posts_this_month = aggregated_metrics['total_post_actions']
        estimated_monthly_average = aggregated_metrics['total_social_posts'] / 12 if aggregated_metrics['total_social_posts'] > 0 else 0
        posts_growth = posts_this_month - estimated_monthly_average if estimated_monthly_average > 0 else posts_this_month
        
        result = {
            'engagement_rate': round(engagement_rate, 2),
            'activity_score': round(activity_score, 2),
            'total_engagements': aggregated_metrics['total_like_actions'] + aggregated_metrics['total_reply_actions'],
            'total_posts': aggregated_metrics['total_social_posts'],
            'posts_this_month': posts_this_month,
            'posts_growth': round(posts_growth, 1),
            'platforms_count': len(connected_platforms),
            'connected_platforms': list(connected_platforms),
            'metrics': aggregated_metrics
        }
        
        logger.debug(f"Social stats overview calculated successfully", extra={
            'user_id': current_user['user_id'],
            'platforms_count': len(connected_platforms),
            'character_count': character_count,
            'engagement_rate': engagement_rate,
            'activity_score': activity_score
        })
        
        return result
        
    except Exception as e:
        logger.error(f"Error getting social stats overview: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get social stats overview: {str(e)}"
        )

@router.get("/stats/characters", response_model=List[Dict[str, Any]])
async def get_character_social_stats(
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get social media statistics for each character with their metrics.
    
    Args:
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of character social statistics with metrics
    """
    try:
        logger.debug(f"Getting character social stats", extra={
            'user_id': current_user['user_id']
        })
        
        characters_cursor = req.app.character_manager.db.characters.find({
            "owner_id": current_user['user_id']
        })
        user_characters = await characters_cursor.to_list(length=None)
        
        character_stats = []
        
        for character in user_characters:
            social_accounts = character.get('social_accounts', {})
            character_metrics = character.get('metrics', {})
            
            if not social_accounts:
                continue
            
            character_id = str(character['_id'])
            
            connected_platforms = []
            for platform_name, account_data in social_accounts.items():
                if account_data and account_data.get('is_active', False):
                    connected_platforms.append({
                        'platform': platform_name,
                        'username': account_data.get('username', ''),
                        'verified': account_data.get('verified', False)
                    })
            
            engagement_rate = 0.0
            if character_metrics.get('total_social_posts', 0) > 0:
                total_interactions = (
                    character_metrics.get('total_like_actions', 0) + 
                    character_metrics.get('total_reply_actions', 0) + 
                    character_metrics.get('total_search_actions', 0)
                )
                engagement_rate = (total_interactions / character_metrics.get('total_social_posts', 1)) * 100
            
            activity_score = 0.0
            if character_metrics.get('total_twitter_actions', 0) > 0:
                action_types = [
                    character_metrics.get('total_post_actions', 0),
                    character_metrics.get('total_like_actions', 0),
                    character_metrics.get('total_reply_actions', 0),
                    character_metrics.get('total_search_actions', 0),
                    character_metrics.get('total_check_timeline_actions', 0)
                ]
                
                active_action_types = sum(1 for action in action_types if action > 0)
                diversity_score = (active_action_types / 5) * 100
                
                if character_metrics.get('total_social_posts', 0) > 0:
                    volume_score = min(100, (character_metrics.get('total_twitter_actions', 0) / character_metrics.get('total_social_posts', 1)) * 10)
                else:
                    volume_score = 0
                
                activity_score = (diversity_score * 0.4) + (volume_score * 0.6)
            
            character_stat = {
                'character_id': character_id,
                'character_name': character.get('name', ''),
                'character_avatar': character.get('avatar_url', ''),
                'total_posts': character_metrics.get('total_social_posts', 0),
                'total_engagements': character_metrics.get('total_like_actions', 0) + character_metrics.get('total_reply_actions', 0),
                'engagement_rate': round(engagement_rate, 2),
                'activity_score': round(activity_score, 2),
                'connected_platforms': connected_platforms,
                'platforms_count': len(connected_platforms),
                'metrics': character_metrics
            }
            
            character_stats.append(character_stat)
        
        character_stats.sort(key=lambda x: x['engagement_rate'], reverse=True)
        
        logger.debug(f"Character social stats calculated successfully", extra={
            'user_id': current_user['user_id'],
            'characters_count': len(character_stats)
        })
        
        return character_stats
        
    except Exception as e:
        logger.error(f"Error getting character social stats: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get character social stats: {str(e)}"
        )

@router.get("/stats/platform/{platform}", response_model=Dict[str, Any])
async def get_platform_stats(
    platform: str = Path(..., description="Platform name"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed statistics for a specific platform across all characters.
    
    Args:
        platform: Platform name
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Platform-specific statistics
    """
    try:
        logger.debug(f"Getting stats for platform {platform}", extra={
            'user_id': current_user['user_id'],
            'platform': platform
        })
        
        if not await check_platform_supported(platform, req.app.integrations_manager):
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Unsupported platform: {platform}"
            )
        
        characters_cursor = req.app.character_manager.db.characters.find({
            "owner_id": current_user['user_id'],
            f"social_accounts.{platform}.is_active": True
        })
        platform_characters = await characters_cursor.to_list(length=None)
        
        if not platform_characters:
            return {
                'platform': platform,
                'total_characters': 0,
                'total_followers': 0,
                'total_posts': 0,
                'total_engagements': 0,
                'engagement_rate': 0.0,
                'characters': []
            }
        
        total_followers = 0
        total_posts = 0
        total_engagements = 0
        characters_data = []
        
        for character in platform_characters:
            account_data = character['social_accounts'][platform]
            character_id = str(character['_id'])
            
            followers = account_data.get('followers_count', 0)
            total_followers += followers
            
            if platform == "twitter":
                posts = account_data.get('tweet_count', 0)
            elif platform == "instagram":
                posts = account_data.get('post_count', 0)
            elif platform == "youtube":
                posts = account_data.get('video_count', 0)
            else:
                posts = account_data.get('post_count', 0)
            
            total_posts += posts
            
            posts_cursor = req.app.character_manager.db.social_posts.find({
                "character_id": character_id,
                "platform": platform
            })
            character_posts = await posts_cursor.to_list(length=None)
            
            character_engagements = 0
            for post in character_posts:
                metrics = post.get('metrics', {})
                likes = metrics.get('likes_count', 0)
                shares = metrics.get('shares_count', metrics.get('retweets_count', 0))
                comments = metrics.get('comments_count', metrics.get('replies_count', 0))
                character_engagements += likes + shares + comments
            
            total_engagements += character_engagements
            
            char_engagement_rate = 0.0
            if followers > 0 and posts > 0:
                char_engagement_rate = (character_engagements / (followers * posts)) * 100
            
            characters_data.append({
                'character_id': character_id,
                'character_name': character.get('name', ''),
                'character_avatar': character.get('avatar_url', ''),
                'username': account_data.get('username', ''),
                'display_name': account_data.get('display_name', ''),
                'followers': followers,
                'posts': posts,
                'engagements': character_engagements,
                'engagement_rate': round(char_engagement_rate, 2),
                'verified': account_data.get('verified', False),
                'profile_image_url': account_data.get('profile_image_url', '')
            })
        
        overall_engagement_rate = 0.0
        if total_followers > 0 and total_posts > 0:
            overall_engagement_rate = (total_engagements / (total_followers * total_posts)) * 100
        
        characters_data.sort(key=lambda x: x['followers'], reverse=True)
        
        result = {
            'platform': platform,
            'total_characters': len(platform_characters),
            'total_followers': total_followers,
            'total_posts': total_posts,
            'total_engagements': total_engagements,
            'engagement_rate': round(overall_engagement_rate, 2),
            'characters': characters_data
        }
        
        logger.debug(f"Platform stats calculated successfully", extra={
            'user_id': current_user['user_id'],
            'platform': platform,
            'total_characters': len(platform_characters),
            'total_followers': total_followers
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting platform stats: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get platform stats: {str(e)}"
        )

@router.get("/characters/{character_id}/stats", response_model=Dict[str, Any])
async def get_character_social_stats_detailed(
    character_id: str = Path(..., description="Character ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get detailed social media statistics for a specific character.
    
    Args:
        character_id: Character ID
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Detailed character social statistics
    """
    try:
        logger.debug(f"Getting detailed social stats for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        social_accounts = getattr(character, 'social_accounts', {}) or {}
        character_metrics = getattr(character, 'metrics', {}) or {}
        
        connected_platforms = []
        for platform_name, account_data in social_accounts.items():
            if account_data and account_data.get('is_active', False):
                connected_platforms.append(platform_name)
        
        engagement_rate = 0.0
        if character_metrics.get('total_social_posts', 0) > 0:
            total_interactions = (
                character_metrics.get('total_like_actions', 0) + 
                character_metrics.get('total_reply_actions', 0) + 
                character_metrics.get('total_search_actions', 0)
            )
            engagement_rate = (total_interactions / character_metrics.get('total_social_posts', 1)) * 100
        
        activity_score = 0.0
        if character_metrics.get('total_twitter_actions', 0) > 0:
            action_types = [
                character_metrics.get('total_post_actions', 0),
                character_metrics.get('total_like_actions', 0),
                character_metrics.get('total_reply_actions', 0),
                character_metrics.get('total_search_actions', 0),
                character_metrics.get('total_check_timeline_actions', 0)
            ]
            
            active_action_types = sum(1 for action in action_types if action > 0)
            diversity_score = (active_action_types / 5) * 100
            
            if character_metrics.get('total_social_posts', 0) > 0:
                volume_score = min(100, (character_metrics.get('total_twitter_actions', 0) / character_metrics.get('total_social_posts', 1)) * 10)
            else:
                volume_score = 0
            
            activity_score = (diversity_score * 0.4) + (volume_score * 0.6)
        
        posts_this_month = character_metrics.get('total_post_actions', 0)
        estimated_monthly_average = character_metrics.get('total_social_posts', 0) / 12 if character_metrics.get('total_social_posts', 0) > 0 else 0
        posts_growth = posts_this_month - estimated_monthly_average if estimated_monthly_average > 0 else posts_this_month
        
        result = {
            'character_id': character_id,
            'character_name': getattr(character, 'name', getattr(character, 'character_name', '')),
            'character_avatar': getattr(character, 'avatar_url', getattr(character, 'profile_image', '')),
            'character_description': getattr(character, 'description', getattr(character, 'bio', '')),
            'engagement_rate': round(engagement_rate, 2),
            'activity_score': round(activity_score, 2),
            'total_engagements': character_metrics.get('total_like_actions', 0) + character_metrics.get('total_reply_actions', 0),
            'total_posts': character_metrics.get('total_social_posts', 0),
            'posts_this_month': posts_this_month,
            'posts_growth': round(posts_growth, 1),
            'platforms_count': len(connected_platforms),
            'connected_platforms': connected_platforms,
            'metrics': character_metrics
        }
        
        logger.debug(f"Character social stats calculated successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platforms_count': len(connected_platforms),
            'engagement_rate': engagement_rate,
            'activity_score': activity_score
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting character social stats: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get character social stats: {str(e)}"
        )

@router.get("/characters/{character_id}/stats/platforms", response_model=List[Dict[str, Any]])
async def get_character_platform_stats(
    character_id: str = Path(..., description="Character ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get platform-specific statistics for a character.
    
    Args:
        character_id: Character ID
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of platform statistics for the character
    """
    try:
        logger.debug(f"Getting platform stats for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        social_accounts = getattr(character, 'social_accounts', {}) or {}
        character_metrics = getattr(character, 'metrics', {}) or {}
        platform_stats = []
        
        for platform_name, account_data in social_accounts.items():
            if account_data and account_data.get('is_active', False):
                platform_stat = {
                    'platform': platform_name,
                    'username': account_data.get('username', ''),
                    'display_name': account_data.get('display_name', ''),
                    'profile_image_url': account_data.get('profile_image_url', ''),
                    'followers_count': account_data.get('followers_count', 0),
                    'following_count': account_data.get('following_count', 0),
                    'verified': account_data.get('verified', False),
                    'connected_at': account_data.get('connected_at'),
                    'last_activity': account_data.get('last_activity'),
                    'connection_status': 'active' if not account_data.get('auth_error', False) else 'error',
                    'auth_error': account_data.get('auth_error', False),
                    'last_error': account_data.get('last_error'),
                    'bio': account_data.get('bio', ''),
                    'location': account_data.get('location', ''),
                    'url': account_data.get('url'),
                    'cookies_count': len(account_data.get('cookies', [])),
                    'has_cookies': bool(account_data.get('cookies', []))
                }
                
                if platform_name == "twitter":
                    platform_stat.update({
                        'tweet_count': account_data.get('tweet_count', 0),
                        'created_at': account_data.get('created_at', ''),
                        'profile_banner_url': account_data.get('profile_banner_url', ''),
                        'language': account_data.get('language', 'en'),
                        'proxy': account_data.get('proxy'),
                        'captcha_solver': account_data.get('captcha_solver'),
                        'platform_metrics': {
                            'total_tweets': character_metrics.get('total_post_actions', 0),
                            'total_likes': character_metrics.get('total_like_actions', 0),
                            'total_replies': character_metrics.get('total_reply_actions', 0),
                            'total_searches': character_metrics.get('total_search_actions', 0),
                            'timeline_checks': character_metrics.get('total_check_timeline_actions', 0),
                            'total_actions': character_metrics.get('total_twitter_actions', 0)
                        }
                    })
                elif platform_name == "instagram":
                    platform_stat.update({
                        'post_count': account_data.get('post_count', 0),
                        'is_private': account_data.get('is_private', False),
                        'is_business': account_data.get('is_business', False),
                        'proxy': account_data.get('proxy'),
                        'platform_metrics': {
                            'total_posts': character_metrics.get('total_post_actions', 0),
                            'total_likes': character_metrics.get('total_like_actions', 0),
                            'total_comments': character_metrics.get('total_reply_actions', 0)
                        }
                    })
                elif platform_name == "linkedin":
                    platform_stat.update({
                        'headline': account_data.get('headline', ''),
                        'industry': account_data.get('industry', ''),
                        'connections_count': account_data.get('connections_count', 0),
                        'platform_metrics': {
                            'total_posts': character_metrics.get('total_post_actions', 0),
                            'total_likes': character_metrics.get('total_like_actions', 0),
                            'total_comments': character_metrics.get('total_reply_actions', 0)
                        }
                    })
                elif platform_name == "youtube":
                    platform_stat.update({
                        'channel_id': account_data.get('channel_id', ''),
                        'subscriber_count': account_data.get('subscriber_count', 0),
                        'video_count': account_data.get('video_count', 0),
                        'view_count': account_data.get('view_count', 0),
                        'platform_metrics': {
                            'total_videos': character_metrics.get('total_post_actions', 0),
                            'total_likes': character_metrics.get('total_like_actions', 0),
                            'total_comments': character_metrics.get('total_reply_actions', 0)
                        }
                    })
                
                platform_posts = platform_stat.get('platform_metrics', {}).get('total_posts', 0) or platform_stat.get('platform_metrics', {}).get('total_tweets', 0) or platform_stat.get('platform_metrics', {}).get('total_videos', 0)
                platform_interactions = (
                    platform_stat.get('platform_metrics', {}).get('total_likes', 0) +
                    platform_stat.get('platform_metrics', {}).get('total_replies', 0) +
                    platform_stat.get('platform_metrics', {}).get('total_comments', 0)
                )
                
                platform_engagement_rate = 0.0
                if platform_posts > 0:
                    platform_engagement_rate = (platform_interactions / platform_posts) * 100
                
                platform_stat['engagement_rate'] = round(platform_engagement_rate, 2)
                platform_stat['total_interactions'] = platform_interactions
                platform_stat['total_platform_posts'] = platform_posts
                
                platform_stats.append(platform_stat)
        
        platform_stats.sort(key=lambda x: x['followers_count'], reverse=True)
        
        logger.debug(f"Character platform stats calculated successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platforms_count': len(platform_stats)
        })
        
        return platform_stats
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting character platform stats: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get character platform stats: {str(e)}"
        )

@router.get("/stats/posting-times", response_model=Dict[str, Any])
async def get_optimal_posting_times(
    character_id: Optional[str] = Query(None, description="Filter by specific character"),
    platform: Optional[str] = Query(None, description="Filter by specific platform"),
    days: int = Query(30, description="Number of days to analyze", ge=7, le=365),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get optimal posting times analysis based on engagement data.
    
    Args:
        character_id: Optional character filter
        platform: Optional platform filter
        days: Number of days to analyze
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Optimal posting times analysis with engagement by hour
    """
    try:
        logger.debug(f"Getting optimal posting times analysis", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'days': days
        })
        
        # Build query filter
        query_filter = {}
        
        # If character_id is specified, check ownership
        if character_id:
            await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
            query_filter["character_id"] = character_id
        else:
            # Get all user's characters
            characters_cursor = req.app.character_manager.db.characters.find({
                "owner_id": current_user['user_id']
            })
            user_characters = await characters_cursor.to_list(length=None)
            character_ids = [str(char['_id']) for char in user_characters]
            query_filter["character_id"] = {"$in": character_ids}
        
        # Add platform filter if specified
        if platform:
            if not await check_platform_supported(platform, req.app.integrations_manager):
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported platform: {platform}"
                )
            query_filter["platform"] = platform
        
        # Add date filter
        from datetime import datetime, timedelta
        start_date = datetime.utcnow() - timedelta(days=days)
        query_filter["published_at"] = {"$gte": start_date}
        query_filter["status"] = "published"
        
        # Get posts from database
        posts_cursor = req.app.character_manager.db.social_posts.find(query_filter)
        posts = await posts_cursor.to_list(length=None)
        
        if not posts:
            # Return default structure with no data
            return {
                "analysis_period": f"Last {days} days",
                "total_posts": 0,
                "best_time": "08:00-12:00",
                "best_engagement_rate": 0.0,
                "hourly_analysis": [
                    {"time_range": "00:00-04:00", "posts_count": 0, "avg_engagement": 0, "engagement_rate": 0.0},
                    {"time_range": "04:00-08:00", "posts_count": 0, "avg_engagement": 0, "engagement_rate": 0.0},
                    {"time_range": "08:00-12:00", "posts_count": 0, "avg_engagement": 0, "engagement_rate": 0.0},
                    {"time_range": "12:00-16:00", "posts_count": 0, "avg_engagement": 0, "engagement_rate": 0.0},
                    {"time_range": "16:00-20:00", "posts_count": 0, "avg_engagement": 0, "engagement_rate": 0.0},
                    {"time_range": "20:00-24:00", "posts_count": 0, "avg_engagement": 0, "engagement_rate": 0.0}
                ],
                "daily_breakdown": [],
                "platform_breakdown": {},
                "recommendations": [
                    "Not enough data available for analysis",
                    "Try posting at different times to gather engagement data",
                    "Recommended posting times: 08:00-12:00 and 16:00-20:00"
                ]
            }
        
        # Initialize hourly data structure
        hourly_data = {
            "00:00-04:00": {"posts": [], "total_engagement": 0, "posts_count": 0},
            "04:00-08:00": {"posts": [], "total_engagement": 0, "posts_count": 0},
            "08:00-12:00": {"posts": [], "total_engagement": 0, "posts_count": 0},
            "12:00-16:00": {"posts": [], "total_engagement": 0, "posts_count": 0},
            "16:00-20:00": {"posts": [], "total_engagement": 0, "posts_count": 0},
            "20:00-24:00": {"posts": [], "total_engagement": 0, "posts_count": 0}
        }
        
        # Daily breakdown
        daily_data = {}
        platform_data = {}
        
        # Process each post
        for post in posts:
            published_at = post.get('published_at')
            if not published_at:
                continue
            
            # Get engagement metrics
            platform_metrics = post.get('platform_metrics', {})
            likes = platform_metrics.get('likes', 0)
            shares = platform_metrics.get('shares', 0)
            comments = platform_metrics.get('comments', 0)
            views = platform_metrics.get('views', 0)
            
            # Calculate total engagement
            total_engagement = likes + shares + comments
            
            # Get hour from published_at
            hour = published_at.hour
            
            # Determine time range
            if 0 <= hour < 4:
                time_range = "00:00-04:00"
            elif 4 <= hour < 8:
                time_range = "04:00-08:00"
            elif 8 <= hour < 12:
                time_range = "08:00-12:00"
            elif 12 <= hour < 16:
                time_range = "12:00-16:00"
            elif 16 <= hour < 20:
                time_range = "16:00-20:00"
            else:
                time_range = "20:00-24:00"
            
            # Add to hourly data
            hourly_data[time_range]["posts"].append(post)
            hourly_data[time_range]["total_engagement"] += total_engagement
            hourly_data[time_range]["posts_count"] += 1
            
            # Add to daily data
            day_key = published_at.strftime("%Y-%m-%d")
            if day_key not in daily_data:
                daily_data[day_key] = {"posts_count": 0, "total_engagement": 0}
            daily_data[day_key]["posts_count"] += 1
            daily_data[day_key]["total_engagement"] += total_engagement
            
            # Add to platform data
            post_platform = post.get('platform', 'unknown')
            if post_platform not in platform_data:
                platform_data[post_platform] = {"posts_count": 0, "total_engagement": 0}
            platform_data[post_platform]["posts_count"] += 1
            platform_data[post_platform]["total_engagement"] += total_engagement
        
        # Calculate hourly analysis
        hourly_analysis = []
        best_time_range = None
        best_engagement_rate = 0.0
        
        for time_range, data in hourly_data.items():
            posts_count = data["posts_count"]
            total_engagement = data["total_engagement"]
            
            avg_engagement = total_engagement / posts_count if posts_count > 0 else 0
            
            # Calculate engagement rate (engagement per post)
            engagement_rate = avg_engagement
            
            hourly_analysis.append({
                "time_range": time_range,
                "posts_count": posts_count,
                "avg_engagement": round(avg_engagement, 1),
                "engagement_rate": round(engagement_rate, 1)
            })
            
            # Track best time
            if engagement_rate > best_engagement_rate:
                best_engagement_rate = engagement_rate
                best_time_range = time_range
        
        # Sort hourly analysis by time
        time_order = ["00:00-04:00", "04:00-08:00", "08:00-12:00", "12:00-16:00", "16:00-20:00", "20:00-24:00"]
        hourly_analysis.sort(key=lambda x: time_order.index(x["time_range"]))
        
        # Prepare daily breakdown (last 7 days)
        daily_breakdown = []
        for i in range(7):
            date = datetime.utcnow() - timedelta(days=i)
            day_key = date.strftime("%Y-%m-%d")
            day_name = date.strftime("%A")
            
            day_data = daily_data.get(day_key, {"posts_count": 0, "total_engagement": 0})
            daily_breakdown.append({
                "date": day_key,
                "day_name": day_name,
                "posts_count": day_data["posts_count"],
                "total_engagement": day_data["total_engagement"],
                "avg_engagement": round(day_data["total_engagement"] / day_data["posts_count"], 1) if day_data["posts_count"] > 0 else 0
            })
        
        daily_breakdown.reverse()  # Show oldest to newest
        
        # Prepare platform breakdown
        platform_breakdown = {}
        for platform_name, data in platform_data.items():
            platform_breakdown[platform_name] = {
                "posts_count": data["posts_count"],
                "total_engagement": data["total_engagement"],
                "avg_engagement": round(data["total_engagement"] / data["posts_count"], 1) if data["posts_count"] > 0 else 0
            }
        
        # Generate recommendations
        recommendations = []
        
        if best_time_range:
            recommendations.append(f"Best time to post: {best_time_range} ({round(best_engagement_rate, 1)}% avg engagement)")
        
        # Find top 2 time ranges
        sorted_hours = sorted(hourly_analysis, key=lambda x: x["engagement_rate"], reverse=True)
        top_times = [h["time_range"] for h in sorted_hours[:2] if h["posts_count"] > 0]
        
        if len(top_times) >= 2:
            recommendations.append(f"Consider posting during: {', '.join(top_times)}")
        
        # Analyze posting frequency
        total_posts = len(posts)
        avg_posts_per_day = total_posts / days
        
        if avg_posts_per_day < 1:
            recommendations.append("Consider increasing posting frequency for better engagement analysis")
        elif avg_posts_per_day > 5:
            recommendations.append("High posting frequency detected - focus on quality over quantity")
        
        # Platform-specific recommendations
        if len(platform_breakdown) > 1:
            best_platform = max(platform_breakdown.items(), key=lambda x: x[1]["avg_engagement"])
            recommendations.append(f"Best performing platform: {best_platform[0]} ({best_platform[1]['avg_engagement']} avg engagement)")
        
        result = {
            "analysis_period": f"Last {days} days",
            "total_posts": total_posts,
            "best_time": best_time_range or "08:00-12:00",
            "best_engagement_rate": round(best_engagement_rate, 1),
            "hourly_analysis": hourly_analysis,
            "daily_breakdown": daily_breakdown,
            "platform_breakdown": platform_breakdown,
            "recommendations": recommendations
        }
        
        logger.debug(f"Optimal posting times analysis completed", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'total_posts': total_posts,
            'best_time': best_time_range,
            'best_engagement_rate': best_engagement_rate
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting optimal posting times: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get optimal posting times: {str(e)}"
        )

@router.get("/posts", response_model=Dict[str, Any])
async def get_all_posts(
    character_id: Optional[str] = Query(None, description="Filter by specific character"),
    platform: Optional[str] = Query(None, description="Filter by specific platform"),
    status: Optional[str] = Query(None, description="Filter by status (published, scheduled, draft, failed)"),
    limit: int = Query(50, description="Maximum number of posts to retrieve", ge=1, le=200),
    offset: int = Query(0, description="Offset for pagination", ge=0),
    sort_by: str = Query("published_at", description="Sort field (published_at, created_at, engagement)"),
    sort_order: str = Query("desc", description="Sort order (asc, desc)"),
    search: Optional[str] = Query(None, description="Search in post content"),
    date_from: Optional[str] = Query(None, description="Filter posts from date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="Filter posts to date (YYYY-MM-DD)"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Get all social media posts with filtering, pagination and search.
    
    Args:
        character_id: Optional character filter
        platform: Optional platform filter
        status: Optional status filter
        limit: Maximum number of posts to retrieve
        offset: Offset for pagination
        sort_by: Sort field
        sort_order: Sort order
        search: Search in post content
        date_from: Filter posts from date
        date_to: Filter posts to date
        req: Request object
        current_user: Authenticated user
        
    Returns:
        List of posts with metadata
    """
    try:
        logger.debug(f"Getting all posts with filters", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'status': status,
            'limit': limit,
            'offset': offset
        })
        
        # Build query filter
        query_filter = {}
        
        # If character_id is specified, check ownership
        if character_id:
            await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
            query_filter["character_id"] = character_id
        else:
            # Get all user's characters
            characters_cursor = req.app.character_manager.db.characters.find({
                "owner_id": current_user['user_id']
            })
            user_characters = await characters_cursor.to_list(length=None)
            character_ids = [str(char['_id']) for char in user_characters]
            
            if not character_ids:
                return {
                    "posts": [],
                    "total_count": 0,
                    "filtered_count": 0,
                    "pagination": {
                        "limit": limit,
                        "offset": offset,
                        "has_more": False,
                        "total_pages": 0,
                        "current_page": 1
                    },
                    "filters": {
                        "character_id": character_id,
                        "platform": platform,
                        "status": status,
                        "search": search,
                        "date_from": date_from,
                        "date_to": date_to
                    }
                }
            
            query_filter["character_id"] = {"$in": character_ids}
        
        # Add platform filter if specified
        if platform:
            if not await check_platform_supported(platform, req.app.integrations_manager):
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail=f"Unsupported platform: {platform}"
                )
            query_filter["platform"] = platform
        
        # Add status filter if specified
        if status:
            valid_statuses = ["published", "scheduled", "draft", "failed"]
            if status not in valid_statuses:
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail=f"Invalid status. Must be one of: {', '.join(valid_statuses)}"
                )
            query_filter["status"] = status
        
        # Add search filter if specified
        if search:
            query_filter["content"] = {"$regex": search, "$options": "i"}
        
        # Add date filters if specified
        date_filter = {}
        if date_from:
            try:
                from datetime import datetime
                date_from_obj = datetime.strptime(date_from, "%Y-%m-%d")
                date_filter["$gte"] = date_from_obj
            except ValueError:
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date_from format. Use YYYY-MM-DD"
                )
        
        if date_to:
            try:
                from datetime import datetime, timedelta
                date_to_obj = datetime.strptime(date_to, "%Y-%m-%d") + timedelta(days=1)
                date_filter["$lt"] = date_to_obj
            except ValueError:
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="Invalid date_to format. Use YYYY-MM-DD"
                )
        
        if date_filter:
            # Use published_at for published posts, created_at for others
            if status == "published":
                query_filter["published_at"] = date_filter
            else:
                query_filter["created_at"] = date_filter
        
        # Get total count for pagination
        total_count = await req.app.character_manager.db.social_posts.count_documents(query_filter)
        
        # Build sort criteria
        sort_field = sort_by
        if sort_by == "engagement":
            # Sort by total engagement (likes + shares + comments)
            sort_criteria = []
        else:
            sort_direction = 1 if sort_order == "asc" else -1
            sort_criteria = [(sort_field, sort_direction)]
        
        # Get posts from database
        if sort_by == "engagement":
            # For engagement sorting, we need to use aggregation pipeline
            pipeline = [
                {"$match": query_filter},
                {
                    "$addFields": {
                        "total_engagement": {
                            "$add": [
                                {"$ifNull": ["$platform_metrics.likes", 0]},
                                {"$ifNull": ["$platform_metrics.shares", 0]},
                                {"$ifNull": ["$platform_metrics.comments", 0]}
                            ]
                        }
                    }
                },
                {"$sort": {"total_engagement": -1 if sort_order == "desc" else 1}},
                {"$skip": offset},
                {"$limit": limit}
            ]
            posts_cursor = req.app.character_manager.db.social_posts.aggregate(pipeline)
            posts = await posts_cursor.to_list(length=None)
        else:
            posts_cursor = req.app.character_manager.db.social_posts.find(query_filter).sort(sort_criteria).skip(offset).limit(limit)
            posts = await posts_cursor.to_list(length=None)
        
        # Get character names for posts
        character_names = {}
        if posts:
            unique_character_ids = list(set(post.get('character_id') for post in posts))
            for char_id in unique_character_ids:
                try:
                    character = await req.app.character_manager.get_character(char_id)
                    if character:
                        character_names[char_id] = getattr(character, 'name', getattr(character, 'character_name', 'Unknown'))
                    else:
                        character_names[char_id] = 'Unknown Character'
                except:
                    character_names[char_id] = 'Unknown Character'
        
        # Format posts for response
        formatted_posts = []
        for post in posts:
            # Calculate engagement metrics
            platform_metrics = post.get('platform_metrics', {})
            likes = platform_metrics.get('likes', 0)
            shares = platform_metrics.get('shares', 0)
            comments = platform_metrics.get('comments', 0)
            views = platform_metrics.get('views', 0)
            total_engagement = likes + shares + comments
            
            # Calculate engagement rate (if views available)
            engagement_rate = 0.0
            if views > 0:
                engagement_rate = (total_engagement / views) * 100
            
            formatted_post = {
                "id": str(post.get('_id')),
                "character_id": post.get('character_id'),
                "character_name": character_names.get(post.get('character_id'), 'Unknown'),
                "platform": post.get('platform'),
                "content": post.get('content', ''),
                "media_paths": post.get('media_paths', []),
                "created_at": post.get('created_at'),
                "published_at": post.get('published_at'),
                "scheduled_for": post.get('scheduled_for'),
                "status": post.get('status'),
                "platform_post_id": post.get('platform_post_id'),
                "url": post.get('url'),
                "metrics": {
                    "likes": likes,
                    "shares": shares,
                    "comments": comments,
                    "views": views,
                    "total_engagement": total_engagement,
                    "engagement_rate": round(engagement_rate, 2)
                },
                "has_media": bool(post.get('media_paths')),
                "media_count": len(post.get('media_paths', [])),
                "content_length": len(post.get('content', '')),
                "hashtags": _extract_hashtags(post.get('content', '')),
                "mentions": _extract_mentions(post.get('content', ''))
            }
            
            # Add platform-specific data
            if post.get('platform') == 'twitter':
                formatted_post.update({
                    "is_retweet": post.get('is_retweet', False),
                    "is_reply": post.get('is_reply', False),
                    "reply_to_id": post.get('reply_to_id'),
                    "thread_id": post.get('thread_id')
                })
            elif post.get('platform') == 'instagram':
                formatted_post.update({
                    "is_story": post.get('is_story', False),
                    "is_reel": post.get('is_reel', False),
                    "location": post.get('location')
                })
            
            formatted_posts.append(formatted_post)
        
        # Calculate pagination info
        total_pages = (total_count + limit - 1) // limit
        current_page = (offset // limit) + 1
        has_more = offset + limit < total_count
        
        result = {
            "posts": formatted_posts,
            "total_count": total_count,
            "filtered_count": len(formatted_posts),
            "pagination": {
                "limit": limit,
                "offset": offset,
                "has_more": has_more,
                "total_pages": total_pages,
                "current_page": current_page
            },
            "filters": {
                "character_id": character_id,
                "platform": platform,
                "status": status,
                "search": search,
                "date_from": date_from,
                "date_to": date_to,
                "sort_by": sort_by,
                "sort_order": sort_order
            },
            "summary": {
                "total_posts": total_count,
                "published_posts": 0,
                "scheduled_posts": 0,
                "draft_posts": 0,
                "failed_posts": 0,
                "total_engagement": sum(post["metrics"]["total_engagement"] for post in formatted_posts),
                "avg_engagement": 0,
                "platforms": list(set(post["platform"] for post in formatted_posts)),
                "characters": list(set(post["character_name"] for post in formatted_posts))
            }
        }
        
        # Calculate summary statistics
        if formatted_posts:
            result["summary"]["avg_engagement"] = round(
                result["summary"]["total_engagement"] / len(formatted_posts), 1
            )
        
        # Get status counts
        character_ids_for_status = character_ids if not character_id else [character_id]
        status_counts = await req.app.character_manager.db.social_posts.aggregate([
            {"$match": {"character_id": {"$in": character_ids_for_status}}},
            {"$group": {"_id": "$status", "count": {"$sum": 1}}}
        ]).to_list(length=None)
        
        for status_count in status_counts:
            status_name = status_count["_id"]
            count = status_count["count"]
            if status_name == "published":
                result["summary"]["published_posts"] = count
            elif status_name == "scheduled":
                result["summary"]["scheduled_posts"] = count
            elif status_name == "draft":
                result["summary"]["draft_posts"] = count
            elif status_name == "failed":
                result["summary"]["failed_posts"] = count
        
        logger.debug(f"Posts retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'total_count': total_count,
            'filtered_count': len(formatted_posts),
            'character_id': character_id,
            'platform': platform
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting posts: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'platform': platform,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get posts: {str(e)}"
        )

def _extract_hashtags(content: str) -> List[str]:
    """Extract hashtags from post content."""
    import re
    if not content:
        return []
    hashtags = re.findall(r'#\w+', content)
    return [tag.lower() for tag in hashtags]

def _extract_mentions(content: str) -> List[str]:
    """Extract mentions from post content."""
    import re
    if not content:
        return []
    mentions = re.findall(r'@\w+', content)
    return [mention.lower() for mention in mentions]