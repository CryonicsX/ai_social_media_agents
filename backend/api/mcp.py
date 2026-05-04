#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP API Router
==============

This module provides REST API endpoints for interacting with the MCP (Model Context Protocol)
system. It enables conversation enhancement through character self-awareness tools and
System AI coordination capabilities.

Features:
- MCP-enhanced conversation endpoints
- Character self-awareness tool execution
- System AI coordination and management
- Creative request processing
- Real-time MCP server management
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field

from middleware.auth_middleware import get_current_user
from modules.user.user import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/mcp", tags=["MCP"])


class MCPMessageRequest(BaseModel):
    """Request model for MCP-enhanced character conversations."""
    message: str = Field(..., description="Message content")
    character_id: str = Field(..., description="Character ID to interact with")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID")
    enable_character_tools: bool = Field(True, description="Enable character MCP tools")
    enable_system_coordination: bool = Field(False, description="Enable System AI coordination")


class MCPToolExecutionRequest(BaseModel):
    """Request model for direct MCP tool execution."""
    character_id: str = Field(..., description="Character ID to execute tools for")
    tool_name: str = Field(..., description="Name of the tool to execute")
    parameters: Optional[Dict[str, Any]] = Field({}, description="Tool parameters")
    timeout: Optional[float] = Field(None, description="Execution timeout in seconds")


class MCPCreativeRequest(BaseModel):
    """Request model for creative MCP requests."""
    request_description: str = Field(..., description="Natural language description of the request")
    target_characters: Optional[List[str]] = Field([], description="Target character IDs")
    request_type: str = Field("general", description="Type of creative request")
    parameters: Optional[Dict[str, Any]] = Field({}, description="Additional parameters")


class MCPMessageResponse(BaseModel):
    """Response model for MCP-enhanced conversations."""
    success: bool
    message: Optional[str] = None
    conversation_id: Optional[str] = None
    mcp_insights: Optional[Dict[str, Any]] = None
    character_state_updates: Optional[Dict[str, Any]] = None
    system_coordination: Optional[Dict[str, Any]] = None
    delay_ms: Optional[int] = None
    error: Optional[str] = None


class MCPToolResponse(BaseModel):
    """Response model for MCP tool execution."""
    success: bool
    tool_name: str
    result: Optional[Any] = None
    execution_time: float
    character_id: str
    timestamp: str
    error: Optional[str] = None


class MCPCreativeResponse(BaseModel):
    """Response model for creative MCP requests."""
    success: bool
    request_description: str
    execution_results: List[Dict[str, Any]]
    created_content: Dict[str, Any]
    affected_characters: List[str]
    system_changes: List[str]
    timestamp: str
    error: Optional[str] = None


class MCPStatusResponse(BaseModel):
    """Response model for MCP system status."""
    system_healthy: bool
    total_instances: int
    active_character_mcps: int
    system_ai_status: str
    recent_activity: Dict[str, Any]
    performance_metrics: Dict[str, Any]


@router.post("/conversation", response_model=MCPMessageResponse)
async def mcp_enhanced_conversation(
    request: MCPMessageRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Send a message to a character with MCP enhancement capabilities.
    
    This endpoint processes messages through the character's MCP tools to provide
    enhanced responses with self-awareness, context understanding, and adaptive behavior.
    
    Args:
        request: MCP conversation request with tool preferences
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        MCPMessageResponse: Enhanced conversation response with MCP insights
        
    Raises:
        HTTPException: When character not found, MCP unavailable, or processing fails
    """
    logger.info(
        f"MCP-enhanced conversation request from user {current_user['user_id']} to character {request.character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': request.character_id}
    )
    
    try:
        # Verify character access
        character = await req.app.character_manager.get_character(request.character_id)
        if not character:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        # Check character access permissions
        has_access = character.is_public or character.owner_id == current_user['user_id']
        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Insufficient permissions"
            )
        
        # Get MCP manager
        if not hasattr(req.app, 'mcp_manager'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MCP system not available"
            )
        
        mcp_manager = req.app.mcp_manager
        
        # Prepare conversation context
        conversation_context = {
            "user_id": current_user['user_id'],
            "character_id": request.character_id,
            "conversation_id": request.conversation_id,
            "message": request.message,
            "timestamp": datetime.now().isoformat()
        }
        
        mcp_insights = {}
        character_state_updates = {}
        system_coordination = {}
        
        # Execute character MCP tools if enabled
        if request.enable_character_tools:
            character_client = await mcp_manager.get_character_mcp_client(request.character_id)
            
            if not character_client:
                # Create character MCP if it doesn't exist
                logger.info(f"Creating MCP instance for character {request.character_id}")
                success = await mcp_manager.create_character_mcp(request.character_id)
                if success:
                    character_client = await mcp_manager.get_character_mcp_client(request.character_id)
            
            if character_client:
                logger.debug(f"Executing character MCP tools for conversation")
                tool_results = await character_client.execute_conversation_tools(
                    user_message=request.message,
                    character_id=request.character_id,
                    conversation_context=conversation_context
                )
                
                if tool_results.get("success"):
                    mcp_insights = tool_results.get("character_insights", {})
                    character_state_updates = tool_results.get("conversation_enhancements", {})
                    
                    logger.info(f"Character MCP tools executed: {len(tool_results.get('tools_executed', []))} tools")
                else:
                    logger.warning(f"Character MCP tools execution failed: {tool_results.get('error')}")
        
        # Execute System AI coordination if enabled
        if request.enable_system_coordination:
            system_client = await mcp_manager.get_system_mcp_client()
            
            if system_client:
                logger.debug(f"Executing System AI coordination for conversation")
                # System AI can analyze conversation patterns and suggest optimizations
                coordination_result = await system_client.execute_tool(
                    "analyze_performance_metrics",
                    {"character_id": request.character_id, "time_range": "24h"}
                )
                
                if coordination_result.success:
                    system_coordination = {
                        "performance_analysis": coordination_result.result,
                        "coordination_timestamp": datetime.now().isoformat()
                    }
        
        # Process the actual conversation through character manager
        conversation_result = await req.app.character_manager.process_message(
            character_id=request.character_id,
            user_id=current_user['user_id'],
            message=request.message,
            conversation_id=request.conversation_id,
            mcp_context=mcp_insights  # Pass MCP insights to enhance response
        )
        
        if not conversation_result.get("success", False):
            logger.error(f"Conversation processing failed: {conversation_result.get('error')}")
            return {
                "success": False,
                "error": conversation_result.get("error", "Conversation processing failed")
            }
        
        logger.info(f"MCP-enhanced conversation completed successfully")
        
        return {
            "success": True,
            "message": conversation_result.get("message"),
            "conversation_id": conversation_result.get("conversation_id"),
            "mcp_insights": mcp_insights if mcp_insights else None,
            "character_state_updates": character_state_updates if character_state_updates else None,
            "system_coordination": system_coordination if system_coordination else None,
            "delay_ms": conversation_result.get("delay_ms")
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in MCP-enhanced conversation: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"MCP conversation processing failed: {str(e)}"
        )


@router.post("/tool/execute", response_model=MCPToolResponse)
async def execute_character_tool(
    request: MCPToolExecutionRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Execute a specific MCP tool for a character.
    
    This endpoint allows direct execution of character MCP tools for testing,
    debugging, or advanced user interactions.
    
    Args:
        request: Tool execution request with tool name and parameters
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        MCPToolResponse: Tool execution results
        
    Raises:
        HTTPException: When character not found, tool unavailable, or execution fails
    """
    logger.info(
        f"Direct MCP tool execution: {request.tool_name} for character {request.character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': request.character_id}
    )
    
    try:
        # Verify character access and ownership
        character = await req.app.character_manager.get_character(request.character_id)
        if not character:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id']:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You don't own this character"
            )
        
        # Get MCP manager and character client
        if not hasattr(req.app, 'mcp_manager'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MCP system not available"
            )
        
        mcp_manager = req.app.mcp_manager
        character_client = await mcp_manager.ensure_character_mcp(request.character_id)
        
        if not character_client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Character MCP not available"
            )
        
        # Execute the tool
        start_time = datetime.now()
        result = await character_client.execute_tool(
            request.tool_name,
            request.parameters,
            request.timeout
        )
        
        if result.success:
            logger.info(f"Tool {request.tool_name} executed successfully")
            return {
                "success": True,
                "tool_name": request.tool_name,
                "result": result.result,
                "execution_time": result.execution_time,
                "character_id": request.character_id,
                "timestamp": start_time.isoformat()
            }
        else:
            logger.warning(f"Tool {request.tool_name} execution failed: {result.error}")
            return {
                "success": False,
                "tool_name": request.tool_name,
                "execution_time": result.execution_time,
                "character_id": request.character_id,
                "timestamp": start_time.isoformat(),
                "error": result.error
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing MCP tool: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Tool execution failed: {str(e)}"
        )


@router.post("/creative", response_model=MCPCreativeResponse)
async def execute_creative_request(
    request: MCPCreativeRequest,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Execute creative and advanced requests through the MCP system.
    
    This endpoint handles complex, creative requests that may involve multiple
    characters, system-wide changes, or advanced AI coordination.
    
    Args:
        request: Creative request with description and parameters
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        MCPCreativeResponse: Creative request execution results
        
    Raises:
        HTTPException: When MCP unavailable or execution fails
    """
    logger.info(
        f"Creative MCP request from user {current_user['user_id']}: {request.request_description[:100]}...",
        extra={'user_id': current_user['user_id'], 'request_type': request.request_type}
    )
    
    try:
        # Get MCP manager and System AI client
        if not hasattr(req.app, 'mcp_manager'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MCP system not available"
            )
        
        mcp_manager = req.app.mcp_manager
        system_client = await mcp_manager.get_system_mcp_client()
        
        if not system_client:
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="System AI MCP not available"
            )
        
        # Verify character ownership if specific characters are targeted
        verified_characters = []
        if request.target_characters:
            for character_id in request.target_characters:
                character = await req.app.character_manager.get_character(character_id)
                if character and character.owner_id == current_user['user_id']:
                    verified_characters.append(character_id)
                else:
                    logger.warning(f"Skipping character {character_id}: not found or not owned by user")
        
        # Prepare request parameters
        enhanced_parameters = {
            **request.parameters,
            "user_id": current_user['user_id'],
            "character_ids": verified_characters,
            "request_type": request.request_type,
            "timestamp": datetime.now().isoformat()
        }
        
        # Execute creative request through System AI
        start_time = datetime.now()
        result = await system_client.execute_creative_request(
            request.request_description,
            enhanced_parameters
        )
        
        if result.get("success"):
            logger.info(f"Creative request executed successfully")
            return {
                "success": True,
                "request_description": request.request_description,
                "execution_results": result.get("execution_results", []),
                "created_content": result.get("created_content", {}),
                "affected_characters": verified_characters,
                "system_changes": result.get("system_changes", []),
                "timestamp": start_time.isoformat()
            }
        else:
            logger.warning(f"Creative request failed: {result.get('error')}")
            return {
                "success": False,
                "request_description": request.request_description,
                "execution_results": [],
                "created_content": {},
                "affected_characters": [],
                "system_changes": [],
                "timestamp": start_time.isoformat(),
                "error": result.get("error", "Creative request execution failed")
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error executing creative request: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Creative request execution failed: {str(e)}"
        )


@router.get("/status", response_model=MCPStatusResponse)
async def get_mcp_status(
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get comprehensive MCP system status and health information.
    
    Args:
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        MCPStatusResponse: MCP system status and metrics
        
    Raises:
        HTTPException: When MCP system not available
    """
    logger.debug(f"MCP status request from user {current_user['user_id']}")
    
    try:
        if not hasattr(req.app, 'mcp_manager'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MCP system not available"
            )
        
        mcp_manager = req.app.mcp_manager
        
        # Get instance statistics
        instance_stats = await mcp_manager.get_instance_stats()
        
        # Check System AI status
        system_client = await mcp_manager.get_system_mcp_client()
        system_ai_status = "healthy" if system_client else "unavailable"
        
        # Get user's character MCP statuses
        user_characters = await req.app.character_manager.get_owner_characters(current_user['user_id'])
        user_character_mcps = 0
        
        for character in user_characters:
            character_client = await mcp_manager.get_character_mcp_client(character.id)
            if character_client:
                user_character_mcps += 1
        
        # Calculate recent activity
        recent_activity = {
            "user_character_mcps": user_character_mcps,
            "total_user_characters": len(user_characters),
            "mcp_coverage": round(user_character_mcps / len(user_characters), 2) if user_characters else 0
        }
        
        # System health check
        system_healthy = (
            system_ai_status == "healthy" and
            instance_stats.get("total_stats", {}).get("current_active_instances", 0) > 0
        )
        
        return {
            "system_healthy": system_healthy,
            "total_instances": instance_stats.get("active_instances", {}).get("total", 0),
            "active_character_mcps": instance_stats.get("active_instances", {}).get("characters", 0),
            "system_ai_status": system_ai_status,
            "recent_activity": recent_activity,
            "performance_metrics": instance_stats.get("resource_usage", {})
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting MCP status: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get MCP status: {str(e)}"
        )


@router.get("/characters/{character_id}/tools")
async def get_character_tools(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Get available MCP tools for a specific character.
    
    Args:
        character_id: Character ID to get tools for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        Dictionary containing available tools and their definitions
        
    Raises:
        HTTPException: When character not found or MCP unavailable
    """
    logger.debug(f"Getting MCP tools for character {character_id}")
    
    try:
        # Verify character access
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        # Check access permissions
        has_access = character.is_public or character.owner_id == current_user['user_id']
        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Insufficient permissions"
            )
        
        # Get MCP manager and character client
        if not hasattr(req.app, 'mcp_manager'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MCP system not available"
            )
        
        mcp_manager = req.app.mcp_manager
        character_client = await mcp_manager.get_character_mcp_client(character_id)
        
        if not character_client:
            return {
                "character_id": character_id,
                "mcp_available": False,
                "tools": [],
                "message": "Character MCP instance not active"
            }
        
        # Get available tools
        tools = await character_client.get_available_tools()
        
        return {
            "character_id": character_id,
            "mcp_available": True,
            "tools": tools,
            "total_tools": len(tools)
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting character tools: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get character tools: {str(e)}"
        )


@router.post("/characters/{character_id}/mcp/create")
async def create_character_mcp(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Create an MCP instance for a specific character.
    
    Args:
        character_id: Character ID to create MCP for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        Dictionary containing creation result
        
    Raises:
        HTTPException: When character not found, access denied, or creation fails
    """
    logger.info(f"Creating MCP instance for character {character_id}")
    
    try:
        # Verify character ownership
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id']:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You don't own this character"
            )
        
        # Get MCP manager
        if not hasattr(req.app, 'mcp_manager'):
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="MCP system not available"
            )
        
        mcp_manager = req.app.mcp_manager
        
        # Check if MCP already exists
        existing_client = await mcp_manager.get_character_mcp_client(character_id)
        if existing_client:
            return {
                "success": True,
                "message": "Character MCP instance already exists",
                "character_id": character_id,
                "created": False
            }
        
        # Create new MCP instance
        success = await mcp_manager.create_character_mcp(character_id)
        
        if success:
            logger.info(f"Successfully created MCP instance for character {character_id}")
            return {
                "success": True,
                "message": "Character MCP instance created successfully",
                "character_id": character_id,
                "created": True
            }
        else:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Failed to create character MCP instance"
            )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error creating character MCP: {e}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"MCP creation failed: {str(e)}"
        )