#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character Management API

This module provides REST API endpoints for managing AI characters.
It handles character creation, conversations, detailed analytics,
and character interaction capabilities.
"""

import logging
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, status, Request
from pydantic import BaseModel, Field

from middleware.auth_middleware import get_current_user
from modules.user.user import User

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/characters", tags=["characters"])


class CreateCharacterRequest(BaseModel):
    """Request model for creating a new character."""
    name: str = Field(..., description="Character name")
    description: str = Field(..., description="Character description")
    is_public: bool = Field(False, description="Whether the character is public")


class MessageRequest(BaseModel):
    """Request model for sending a message to a character."""
    message: str = Field(..., description="Message content")
    conversation_id: Optional[str] = Field(None, description="Optional conversation ID")


class CharacterResponse(BaseModel):
    """Standard response model for character data."""
    id: str
    name: str
    bio: Dict[str, Any]
    personality: Dict[str, float]
    summary: str
    created_at: str
    is_public: bool
    is_active: bool


class MessageResponse(BaseModel):
    """Response model for character message responses."""
    success: bool
    message: Optional[str] = None
    conversation_id: Optional[str] = None
    delay_ms: Optional[int] = None
    error: Optional[str] = None
    research_triggered: Optional[bool] = None
    reflection_triggered: Optional[bool] = None


class ConversationResponse(BaseModel):
    """Response model for conversation data."""
    id: str
    character_id: str
    character_name: str
    last_message: Optional[str] = None
    last_message_time: str
    message_count: int
    is_active: bool
    created_at: str


class MessageHistoryResponse(BaseModel):
    """Response model for message history."""
    id: str
    sender_type: str
    sender_id: str
    content: str
    timestamp: str
    metadata: Optional[Dict[str, Any]] = None


class ConversationDetailResponse(BaseModel):
    """Response model for detailed conversation data."""
    id: str
    character_id: str
    character_name: str
    character_avatar: Optional[str] = None
    is_active: bool
    created_at: str
    updated_at: str
    message_count: int
    messages: List[MessageHistoryResponse]


class CharacterListResponse(BaseModel):
    """Enhanced response model for character list with stats."""
    id: str
    name: str
    bio: Dict[str, Any]
    personality: Dict[str, float]
    summary: str
    created_at: str
    last_updated: str
    is_public: bool
    is_active: bool
    stats: Dict[str, Any]
    social_platforms: List[str]
    recent_activity: Dict[str, Any]


class CharacterDetailResponse(BaseModel):
    """Detailed response model for individual character view."""
    id: str
    name: str
    bio: Dict[str, Any]
    personality: Dict[str, float]
    summary: str
    created_at: str
    last_updated: str
    is_public: bool
    is_active: bool
    stats: Dict[str, Any]
    social_platforms: List[str]
    social_accounts: List[Dict[str, Any]]
    knowledge_base: List[Dict[str, Any]]
    recent_conversations: List[Dict[str, Any]]
    social_posts: List[Dict[str, Any]]
    activity_chart_data: List[Dict[str, Any]]


class CharacterEventResponse(BaseModel):
    """Response model for character events."""
    id: str
    character_id: str
    event_type: str
    event_data: Dict[str, Any]
    message: Dict[str, Any]
    timestamp: str
    created_at: str


def format_datetime(dt) -> str:
    """
    Helper function to format datetime objects consistently.
    
    Args:
        dt: Datetime object, dict with $date key, or string to format
        
    Returns:
        ISO formatted datetime string
    """
    if isinstance(dt, datetime):
        return dt.isoformat()
    elif isinstance(dt, dict) and "$date" in dt:
        date_str = dt["$date"]
        try:
            parsed_date = datetime.fromisoformat(date_str.replace('Z', '+00:00'))
            return parsed_date.isoformat()
        except:
            return date_str
    return str(dt) if dt else ""


async def verify_character_access(
    character_id: str, 
    user_id: str, 
    character_manager,
    require_ownership: bool = False
) -> Any:
    """
    Verify character access permissions.
    
    Args:
        character_id: Character ID to verify
        user_id: User ID attempting access
        character_manager: Character manager instance
        require_ownership: Whether to require ownership (vs public access)
        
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
    
    if require_ownership:
        if character.owner_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: You don't own this character"
            )
    else:
        has_access = character.is_public or character.owner_id == user_id
        if not has_access:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied: Insufficient permissions"
            )
    
    return character


async def _process_intelligent_message(
    req: Request,
    character_id: str,
    user_id: str,
    message: str,
    conversation_id: Optional[str]
) -> Optional[Dict[str, Any]]:
    """
    🧠 Intelligent Message Processing - Automatic MCP Decision Making
    
    Sistem otomatik olarak karar verir:
    - MCP kullanılsın mı?
    - Hangi tools çalıştırılsın?
    - System AI devreye girsin mi?
    
    Kullanıcı hiçbir şey fark etmez, sadece daha akıllı cevaplar alır.
    """
    try:
        # MCP manager var mı kontrol et
        if not hasattr(req.app, 'mcp_manager'):
            logger.debug("MCP Manager not available, using normal processing")
            return None
        
        mcp_manager = req.app.mcp_manager
        
        # 🎯 AKILLI KARAR VERME - Mesaja göre MCP kullanıp kullanmayacağına karar ver
        should_use_mcp = _should_use_mcp_for_message(message)
        enable_system_ai = _should_use_system_ai(message)
        
        if not should_use_mcp:
            logger.debug("Message doesn't require MCP enhancement")
            return None
        
        logger.debug(f"Using intelligent MCP processing for message: {message[:50]}...")
        
        # Character MCP client'ı al veya oluştur
        character_client = await mcp_manager.ensure_character_mcp(character_id)
        
        # Conversation context hazırla
        conversation_context = {
            "user_id": user_id,
            "character_id": character_id,
            "conversation_id": conversation_id,
            "message": message,
            "timestamp": datetime.now().isoformat()
        }
        
        mcp_insights = {}
        system_coordination = {}
        
        # Character MCP tools çalıştır (eğer gerekirse)
        if character_client and should_use_mcp:
            tool_results = await character_client.execute_conversation_tools(
                user_message=message,
                character_id=character_id,
                conversation_context=conversation_context
            )
            
            if tool_results.get("success"):
                mcp_insights = tool_results.get("character_insights", {})
                logger.debug(f"MCP tools executed: {len(tool_results.get('tools_executed', []))} tools")
        
        # System AI coordination (eğer gerekirse)
        if enable_system_ai:
            system_client = await mcp_manager.get_system_mcp_client()
            if system_client:
                coordination_result = await system_client.execute_tool(
                    "analyze_performance_metrics",
                    {"character_id": character_id, "time_range": "24h"}
                )
                
                if coordination_result.success:
                    system_coordination = {
                        "performance_analysis": coordination_result.result,
                        "coordination_timestamp": datetime.now().isoformat()
                    }
        
        # Ana conversation processing - MCP context ile
        result = await req.app.character_manager.process_message(
            character_id=character_id,
            user_id=user_id,
            message=message,
            conversation_id=conversation_id,
            mcp_context=mcp_insights  # MCP insights'ları geç
        )
        
        # Sonucu enhance et - kullanıcı MCP kullandığını bilmez
        if result.get("success"):
            # MCP bilgilerini gizli tutabilir veya ekstra info olarak ekleyebiliriz
            # Kullanıcı sadece daha iyi cevap aldığını fark eder
            
            # Optional: Response'a subtle hints ekle (kullanıcı fark etmez)
            if mcp_insights:
                # Karakterin daha "aware" olduğunu hissettirecek subtle değişiklikler
                pass
            
            logger.info(f"Intelligent MCP processing completed for character {character_id}")
            return result
        
        logger.warning("MCP processing failed, falling back to normal processing")
        return None
        
    except Exception as e:
        logger.error(f"Error in intelligent MCP processing: {e}")
        # MCP hata verirse, normal processing'e fallback
        return None


def _should_use_mcp_for_message(message: str) -> bool:
    """
    🎯 Mesaja bakarak MCP kullanılıp kullanılmayacağına karar verir
    
    MCP kullanılacak durumlar:
    - Duygusal sorular ("How are you feeling?")
    - Performans soruları ("How have you been doing?")
    - Kişisel sorular ("Tell me about yourself")
    - Behavior/plan soruları ("What's your behavior plan?")
    - Analiz gerektiren sorular
    """
    message_lower = message.lower()
    
    # Duygusal/kişisel sorular
    emotional_keywords = [
        "how are you", "feeling", "mood", "emotion", "state", 
        "energy", "tired", "happy", "sad", "excited", "yourself"
    ]
    
    # Performans/analiz soruları
    performance_keywords = [
        "performance", "doing", "been", "recently", "progress",
        "improvement", "analytics", "stats", "metrics"
    ]
    
    # Behavior/plan soruları
    behavior_keywords = [
        "behavior", "plan", "strategy", "how do you work",
        "what do you do", "your approach", "your method"
    ]
    
    # Kompleks conversation keywords
    complex_keywords = [
        "remember", "history", "past", "conversations", "learn",
        "growth", "development", "change", "evolve"
    ]
    
    all_keywords = emotional_keywords + performance_keywords + behavior_keywords + complex_keywords
    
    # Eğer bu keywordlerden biri varsa MCP kullan
    for keyword in all_keywords:
        if keyword in message_lower:
            return True
    
    # Uzun mesajlar için MCP kullan (daha kompleks processing gerekebilir)
    if len(message) > 100:
        return True
    
    # Soru işareti olan mesajlar için MCP kullan
    if "?" in message:
        return True
    
    # Default: Basit mesajlar için MCP kullanma
    return False


def _should_use_system_ai(message: str) -> bool:
    """
    🤖 System AI coordination gerekli mi karar verir
    
    System AI kullanılacak durumlar:
    - System-wide requests
    - Analytics requests
    - Multiple character mentions
    """
    message_lower = message.lower()
    
    system_keywords = [
        "all characters", "system", "overall", "analytics", 
        "performance", "comparison", "stats", "metrics",
        "analyze", "report", "overview"
    ]
    
    for keyword in system_keywords:
        if keyword in message_lower:
            return True
    
    return False


@router.post("/", response_model=CharacterResponse, status_code=status.HTTP_201_CREATED)
async def create_character(
    request: CreateCharacterRequest, 
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    Create a new AI character with specified personality and traits.
    
    Args:
        request: Character creation data containing name, description, and visibility
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        CharacterResponse: Created character information and metadata
        
    Raises:
        HTTPException: When character creation fails (500)
    """
    logger.debug(
        f"Creating character for user {current_user['user_id']}",
        extra={'user_id': current_user['user_id'], 'character_name': request.name}
    )
    
    character = await req.app.character_manager.create_character(
        owner_id=current_user['user_id'],
        name=request.name,
        description=request.description,
        is_public=request.is_public
    )

    if not character:
        logger.error(
            f"Failed to create character for user {current_user['user_id']}",
            extra={'user_id': current_user['user_id'], 'character_name': request.name}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to create character"
        )
    
    logger.debug(
        f"Character created successfully: {character.id}",
        extra={'user_id': current_user['user_id'], 'character_id': character.id}
    )
    
    return {
        "id": character.id,
        "name": character.bio.get("name", "Unknown"),
        "bio": character.bio,
        "personality": character.personality,
        "summary": character.get_summary(),
        "created_at": character.created_at.isoformat(),
        "is_public": character.is_public,
        "is_active": character.is_active
    }


@router.get("/recent", response_model=List[CharacterResponse])
async def get_recent_characters(
    req: Request,
    limit: int = 10,
    current_user: User = Depends(get_current_user)
) -> list[dict[str, Any]]:
    """
    Get recently interacted characters for the current user.
    
    Args:
        req: FastAPI request object for accessing application context
        limit: Maximum number of characters to return
        current_user: Authenticated user from dependency injection
        
    Returns:
        List[CharacterResponse]: Recently accessed characters
        
    Raises:
        HTTPException: When database access fails
    """
    logger.debug(
        f"Fetching recent characters for user {current_user['user_id']}",
        extra={'user_id': current_user['user_id'], 'limit': limit}
    )
    
    recent_conversations = await req.app.memory_manager.get_recent_conversations(
        user_id=current_user['user_id'],
        limit=limit
    )
    
    recent_character_ids = []
    seen_characters = set()
    
    for conv in recent_conversations:
        char_id = conv.get('character_id')
        if char_id and char_id not in seen_characters:
            recent_character_ids.append(char_id)
            seen_characters.add(char_id)
    
    recent_characters = []
    for char_id in recent_character_ids:
        try:
            character = await verify_character_access(
                char_id, current_user['user_id'], req.app.character_manager
            )
            recent_characters.append(character)
        except HTTPException:
            continue
    
    logger.debug(
        f"Found {len(recent_characters)} recent characters",
        extra={'user_id': current_user['user_id'], 'character_count': len(recent_characters)}
    )
    
    return [
        {
            "id": char.id,
            "name": char.bio.get("name", "Unknown"),
            "bio": char.bio,
            "personality": char.personality,
            "summary": char.get_summary(),
            "created_at": char.created_at.isoformat(),
            "is_public": char.is_public,
            "is_active": char.is_active
        }
        for char in recent_characters
    ]


@router.get("/conversations", response_model=List[ConversationResponse])
async def get_all_user_conversations(
    req: Request,
    limit: int = 50,
    current_user: User = Depends(get_current_user)
) -> list[dict[str, Any]]:
    """
    Get all conversations for the current user across all characters.
    
    Args:
        req: FastAPI request object for accessing application context
        limit: Maximum number of conversations to return
        current_user: Authenticated user from dependency injection
        
    Returns:
        List[ConversationResponse]: User's conversations with metadata
        
    Raises:
        HTTPException: When database access fails
    """
    logger.debug(
        f"Fetching all conversations for user {current_user['user_id']}",
        extra={'user_id': current_user['user_id'], 'limit': limit}
    )
    
    conversations = await req.app.memory_manager.get_user_conversations(
        user_id=current_user['user_id'],
        limit=limit
    )
    
    conversation_responses = []
    for conv in conversations:
        character_id = conv.get('character_id')
        try:
            character = await req.app.character_manager.get_character(character_id)
            character_name = character.bio.get("name", "Unknown") if character else "Unknown Character"
        except:
            character_name = "Unknown Character"
        
        last_message = None
        messages = conv.get('messages', [])
        if messages:
            last_message = messages[-1].get('content', '')
        
        conversation_responses.append({
            "id": conv.get('_id', conv.get('id', '')),
            "character_id": character_id,
            "character_name": character_name,
            "last_message": last_message,
            "last_message_time": format_datetime(conv.get('updated_at', conv.get('created_at', ''))),
            "message_count": len(messages),
            "is_active": conv.get('is_active', False),
            "created_at": format_datetime(conv.get('started_at', conv.get('created_at', '')))
        })
    
    logger.debug(
        f"Found {len(conversation_responses)} conversations",
        extra={'user_id': current_user['user_id'], 'conversation_count': len(conversation_responses)}
    )
    
    return conversation_responses


@router.get("/conversations/{conversation_id}", response_model=ConversationDetailResponse)
async def get_conversation_detail(
    conversation_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get detailed conversation data including complete message history.
    
    Args:
        conversation_id: Conversation ID to retrieve
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        ConversationDetailResponse: Complete conversation data with messages
        
    Raises:
        HTTPException: When conversation not found (404) or access denied (403)
    """
    logger.debug(
        f"Fetching conversation detail {conversation_id}",
        extra={'user_id': current_user['user_id'], 'conversation_id': conversation_id}
    )
    
    conversation = await req.app.memory_manager.get_conversation_by_id(conversation_id)
    
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )
    
    if conversation.get('user_id') != current_user['user_id']:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied: You don't own this conversation"
        )
    
    character_id = conversation.get('character_id')
    try:
        character = await req.app.character_manager.get_character(character_id)
        character_name = character.bio.get("name", "Unknown") if character else "Unknown Character"
        character_avatar = character.bio.get("avatar_url") if character else None
    except:
        character_name = "Unknown Character"
        character_avatar = None
    
    messages = []
    for msg in conversation.get('messages', []):
        messages.append({
            "id": msg.get('id', ''),
            "sender_type": msg.get('sender_type', ''),
            "sender_id": msg.get('sender_id', ''),
            "content": msg.get('content', ''),
            "timestamp": format_datetime(msg.get('timestamp', '')),
            "metadata": msg.get('metadata', {})
        })
    
    logger.debug(
        f"Retrieved conversation with {len(messages)} messages",
        extra={'user_id': current_user['user_id'], 'conversation_id': conversation_id}
    )
    
    return {
        "id": conversation.get('_id', conversation.get('id', '')),
        "character_id": character_id,
        "character_name": character_name,
        "character_avatar": character_avatar,
        "is_active": conversation.get('is_active', False),
        "created_at": format_datetime(conversation.get('started_at', conversation.get('created_at', ''))),
        "updated_at": format_datetime(conversation.get('updated_at', '')),
        "message_count": len(messages),
        "messages": messages
    }


@router.get("/", response_model=List[CharacterListResponse])
async def get_characters(
    req: Request,
    current_user: User = Depends(get_current_user)
) -> list[dict[str, Any]]:
    """
    Get all characters owned by the current user with comprehensive stats.
    
    Args:
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        List[CharacterListResponse]: Characters with detailed statistics and activity data
        
    Raises:
        HTTPException: When database access fails
    """
    logger.debug(
        f"Fetching characters with stats for user {current_user['user_id']}",
        extra={'user_id': current_user['user_id']}
    )
    
    characters = await req.app.character_manager.get_owner_characters(current_user['user_id'])
    
    character_responses = []
    for char in characters:
        conversations = await req.app.memory_manager.get_user_conversations_with_character(
            user_id=current_user['user_id'],
            character_id=char.id,
            limit=1000
        )
        
        total_conversations = len(conversations)
        total_messages = sum(len(conv.get('messages', [])) for conv in conversations)
        
        knowledge_items_count = 0
        try:
            knowledge_items_count = await req.app.memory_manager.memory_collection.count_documents(
                {"character_id": char.id}
            )
        except Exception as e:
            logger.warning(f"Failed to get knowledge count for character {char.id}: {e}")
        
        social_posts_count = 0
        social_platforms = []
        
        social_accounts = getattr(char, 'social_accounts', {}) or {}
        for platform_name, account_data in social_accounts.items():
            if account_data and account_data.get('is_active', False):
                social_platforms.append(platform_name)
        
        if (hasattr(req.app, 'behavior_manager') and 
            hasattr(req.app.behavior_manager, 'db') and 
            req.app.behavior_manager.db is not None):
            try:
                social_posts_count = await req.app.behavior_manager.db.social_posts.count_documents(
                    {"character_id": char.id}
                )
            except Exception as e:
                logger.warning(f"Failed to get social posts count: {e}")
                social_posts_count = 0
        else:
            social_posts_count = 0
        
        recent_activity = {
            "last_conversation": conversations[0].get('updated_at') if conversations else None,
            "messages_this_week": 0,
            "posts_this_week": 0
        }
        
        character_responses.append({
            "id": char.id,
            "name": char.bio.get("name", "Unknown"),
            "bio": char.bio,
            "personality": char.personality,
            "summary": char.get_summary(),
            "created_at": char.created_at.isoformat(),
            "last_updated": getattr(char, 'updated_at', char.created_at).isoformat(),
            "is_public": char.is_public,
            "is_active": char.is_active,
            "stats": {
                "total_conversations": total_conversations,
                "total_messages": total_messages,
                "social_posts": social_posts_count,
                "knowledge_items": knowledge_items_count
            },
            "social_platforms": social_platforms,
            "recent_activity": recent_activity
        })
    
    logger.debug(
        f"Found {len(character_responses)} characters",
        extra={'user_id': current_user['user_id'], 'character_count': len(character_responses)}
    )
    
    return character_responses


@router.get("/{character_id}", response_model=CharacterResponse)
async def get_character(
    character_id: str, 
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get basic character information by ID.
    
    Args:
        character_id: Character ID to retrieve
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        CharacterResponse: Basic character information
        
    Raises:
        HTTPException: When character not found (404) or access denied (403)
    """
    logger.debug(
        f"Fetching character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager
    )
    
    return {
        "id": character.id,
        "name": character.bio.get("name", "Unknown"),
        "bio": character.bio,
        "personality": character.personality,
        "summary": character.get_summary(),
        "created_at": character.created_at.isoformat(),
        "is_public": character.is_public,
        "is_active": character.is_active
    }


@router.get("/{character_id}/conversations", response_model=List[ConversationResponse])
async def get_character_conversations(
    character_id: str,
    req: Request,
    limit: int = 20,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get all conversations with a specific character.
    
    Args:
        character_id: Character ID to get conversations for
        req: FastAPI request object for accessing application context
        limit: Maximum number of conversations to return
        current_user: Authenticated user from dependency injection
        
    Returns:
        List[ConversationResponse]: Conversations with the specified character
        
    Raises:
        HTTPException: When character not found (404) or access denied (403)
    """
    logger.debug(
        f"Fetching conversations for character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager
    )
    
    conversations = await req.app.memory_manager.get_user_conversations_with_character(
        user_id=current_user['user_id'],
        character_id=character_id,
        limit=limit
    )
    
    logger.debug(
        f"Found {len(conversations)} conversations for character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    return [
        {
            "id": conv.get('_id', conv.get('id', '')),
            "character_id": character_id,
            "character_name": character.bio.get("name", "Unknown"),
            "last_message": conv.get('messages', [])[-1].get('content', '') if conv.get('messages') else None,
            "last_message_time": format_datetime(conv.get('updated_at', conv.get('created_at', ''))),
            "message_count": len(conv.get('messages', [])),
            "is_active": conv.get('is_active', False),
            "created_at": format_datetime(conv.get('started_at', conv.get('created_at', '')))
        }
        for conv in conversations
    ]


@router.post("/{character_id}/message", response_model=MessageResponse)
async def send_message(
    character_id: str, 
    request: MessageRequest, 
    req: Request,
    current_user: User = Depends(get_current_user)
):
    """
    Send a message to a character and receive an AI-generated response.
    
    Args:
        character_id: Character ID to send message to
        request: Message content and optional conversation ID
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        MessageResponse: Character's response and conversation metadata
        
    Raises:
        HTTPException: When character not found (404), access denied (403), or processing fails
    """
    logger.debug(
        f"Sending message to character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager
    )
    
    # 🧠 Intelligent MCP Integration - Automatic Decision Making
    # Sistem otomatik olarak MCP kullanıp kullanmayacağına karar verir
    mcp_enhanced_result = await _process_intelligent_message(
        req=req,
        character_id=character_id,
        user_id=current_user['user_id'],
        message=request.message,
        conversation_id=request.conversation_id
    )
    
    # Fallback to normal processing if MCP fails
    if mcp_enhanced_result:
        result = mcp_enhanced_result
    else:
        result = await req.app.character_manager.process_message(
            character_id=character_id,
            user_id=current_user['user_id'],
            message=request.message,
            conversation_id=request.conversation_id
        )
    
    if not result.get("success", False):
        logger.error(
            f"Message processing failed for character {character_id}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        return {
            "success": False,
            "error": result.get("error", "Unknown error")
        }
    
    logger.debug(
        f"Message processed successfully for character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    return {
        "success": True,
        "message": result.get("message"),
        "conversation_id": result.get("conversation_id"),
        "delay_ms": result.get("delay_ms"),
        "research_triggered": result.get("research_triggered"),
        "reflection_triggered": result.get("reflection_triggered")
    }


@router.delete("/{character_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character(
    character_id: str, 
    req: Request,
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Permanently delete a character and all associated data.
    
    Args:
        character_id: Character ID to delete
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Raises:
        HTTPException: When character not found (404), access denied (403), or deletion fails (500)
    """
    logger.debug(
        f"Deleting character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager, require_ownership=True
    )
    
    success = await req.app.character_manager.delete_character(character_id)
    
    if not success:
        logger.error(
            f"Failed to delete character {character_id}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Character deletion failed"
        ) 
    
    logger.debug(
        f"Character deleted successfully: {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )


@router.get("/{character_id}/detailed", response_model=CharacterDetailResponse)
async def get_character_detailed(
    character_id: str, 
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get comprehensive character information for detailed character profile view.
    
    This endpoint provides extensive character data including conversation history,
    knowledge base items, social media activity, and activity analytics.
    
    Args:
        character_id: Character ID to get detailed information for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        CharacterDetailResponse: Comprehensive character data with analytics
        
    Raises:
        HTTPException: When character not found (404) or access denied (403)
    """
    logger.debug(
        f"Fetching detailed character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager
    )
    
    conversations = await req.app.memory_manager.get_user_conversations_with_character(
        user_id=current_user['user_id'],
        character_id=character_id,
        limit=1000
    )
    
    recent_conversations = []
    for conv in conversations[:5]:
        last_message = None
        messages = conv.get('messages', [])
        if messages:
            last_message = messages[-1].get('content', '')
        
        recent_conversations.append({
            "id": conv.get('_id', ''),
            "last_message": last_message,
            "message_count": len(messages),
            "status": "Active" if conv.get('is_active') else "Closed",
            "started": format_datetime(conv.get('started_at')),
            "last_updated": format_datetime(conv.get('updated_at'))
        })
    
    knowledge_base = []
    try:
        knowledge_items = await req.app.memory_manager.memory_collection.find(
            {"character_id": character_id}
        ).sort("timestamp", -1).to_list(length=100)
        
        for item in knowledge_items:
            knowledge_base.append({
                "content": item.get('text', ''),
                "importance": item.get('importance', 5),
                "tags": item.get('tags', []),
                "source": item.get('source', 'Unknown'),
                "created": format_datetime(item.get('timestamp'))
            })
    except Exception as e:
        logger.warning(f"Failed to get knowledge base for character {character_id}: {e}")
    

    social_platforms = []
    social_accounts_details = []
    social_accounts = getattr(character, 'social_accounts', {}) or {}
    for platform_name, account_data in social_accounts.items():
        if account_data and account_data.get('is_active', False):
            social_platforms.append(platform_name)
        if account_data:
            account_detail = account_data.copy()
            account_detail["platform"] = platform_name
            social_accounts_details.append(account_detail)
    
    social_posts = []
    try:
        if hasattr(req.app, 'behavior_manager') and req.app.behavior_manager.db is not None:
            posts = await req.app.behavior_manager.db.social_posts.find(
                {"character_id": character_id}
            ).sort("created_at", -1).to_list(length=50)
            
            for post in posts:
                social_posts.append({
                    "platform": post.get('platform', 'Unknown'),
                    "content": post.get('content', ''),
                    "date": format_datetime(post.get('created_at')),
                    "engagement": {
                        "likes": 0,
                        "retweets": 0,
                        "comments": 0
                    },
                    "views": 0
                })
    except Exception as e:
        logger.warning(f"Failed to get social posts for character {character_id}: {e}")
    
    activity_chart_data = []
    for i in range(6, -1, -1):
        date = datetime.now() - timedelta(days=i)
        date_str = date.strftime("%Y-%m-%d")
        
        daily_messages = 0
        for conv in conversations:
            messages = conv.get('messages', [])
            for msg in messages:
                msg_date = msg.get('timestamp')
                if isinstance(msg_date, datetime):
                    if msg_date.strftime("%Y-%m-%d") == date_str:
                        daily_messages += 1
                elif isinstance(msg_date, str):
                    try:
                        parsed_date = datetime.fromisoformat(msg_date.replace('Z', '+00:00'))
                        if parsed_date.strftime("%Y-%m-%d") == date_str:
                            daily_messages += 1
                    except:
                        pass
        
        daily_posts = sum(1 for post in social_posts if post.get('date', '').startswith(date_str))
        
        activity_chart_data.append({
            "date": date_str,
            "chat_messages": daily_messages,
            "social_posts": daily_posts
        })
    
    total_conversations = len(conversations)
    total_messages = sum(len(conv.get('messages', [])) for conv in conversations)
    
    return {
        "id": character.id,
        "name": character.bio.get("name", "Unknown"),
        "bio": character.bio,
        "personality": character.personality,
        "summary": character.get_summary(),
        "created_at": character.created_at.isoformat(),
        "last_updated": getattr(character, 'updated_at', character.created_at).isoformat(),
        "is_public": character.is_public,
        "is_active": character.is_active,
        "stats": {
            "total_conversations": total_conversations,
            "total_messages": total_messages,
            "social_posts": len(social_posts),
            "knowledge_items": len(knowledge_base)
        },
        "social_platforms": social_platforms,
        "social_accounts": social_accounts_details,
        "knowledge_base": knowledge_base,
        "recent_conversations": recent_conversations,
        "social_posts": social_posts,
        "activity_chart_data": activity_chart_data
    }


@router.get("/{character_id}/events", response_model=List[CharacterEventResponse])
async def get_character_events(
    character_id: str,
    req: Request,
    limit: int = 100,
    offset: int = 0,
    event_type: Optional[str] = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get event history for a character with optional filtering.
    
    Args:
        character_id: Character ID to get events for
        req: FastAPI request object for accessing application context
        limit: Maximum number of events to return
        offset: Number of events to skip (for pagination)
        event_type: Optional filter by event type
        current_user: Authenticated user from dependency injection
        
    Returns:
        List[CharacterEventResponse]: Character events with metadata
        
    Raises:
        HTTPException: When character not found (404), access denied (403), or database error (500)
    """
    logger.debug(
        f"Fetching events for character {character_id}",
        extra={'user_id': current_user['user_id'], 'character_id': character_id}
    )
    
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager
    )
    
    try:
        db = req.app.mongodb
        events_collection = db.events
        
        query = {"character_id": character_id}
        if event_type:
            query["event_type"] = event_type
        
        events = await events_collection.find(query).sort("timestamp", -1).skip(offset).limit(limit).to_list(length=limit)
        
        event_responses = []
        for event in events:
            event_responses.append({
                "id": str(event.get("_id", "")),
                "character_id": event.get("character_id", ""),
                "event_type": event.get("event_type", ""),
                "event_data": event.get("event_data", {}),
                "message": event.get("message", {}),
                "timestamp": format_datetime(event.get("timestamp")),
                "created_at": format_datetime(event.get("created_at"))
            })
        
        logger.debug(
            f"Found {len(event_responses)} events for character {character_id}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        
        return event_responses
        
    except Exception as e:
        logger.error(
            f"Error fetching events for character {character_id}: {str(e)}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch character events: {str(e)}"
        )


@router.get("/{character_id}/events/types", response_model=List[str])
async def get_character_event_types(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get all available event types for a character.
    
    Args:
        character_id: Character ID to get event types for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        List[str]: Available event types for the character
        
    Raises:
        HTTPException: When character not found (404), access denied (403), or database error (500)
    """
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager
    )
    
    try:
        db = req.app.mongodb
        events_collection = db.events
        
        event_types = await events_collection.distinct("event_type", {"character_id": character_id})
        
        logger.debug(
            f"Found {len(event_types)} event types for character {character_id}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        
        return event_types
        
    except Exception as e:
        logger.error(
            f"Error fetching event types for character {character_id}: {str(e)}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to fetch event types: {str(e)}"
        )


@router.delete("/{character_id}/events", status_code=status.HTTP_204_NO_CONTENT)
async def delete_character_events(
    character_id: str,
    req: Request,
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Delete all events for a specific character.
    
    Args:
        character_id: Character ID to delete events for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Raises:
        HTTPException: When character not found (404), access denied (403), or database error (500)
    """
    character = await verify_character_access(
        character_id, current_user['user_id'], req.app.character_manager, require_ownership=True
    )
    
    try:
        db = req.app.mongodb
        events_collection = db.events
        
        event_count = await events_collection.count_documents({"character_id": character_id})
        delete_result = await events_collection.delete_many({"character_id": character_id})
        
        logger.info(
            f"Deleted {delete_result.deleted_count} events for character {character_id}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        
    except Exception as e:
        logger.error(
            f"Error deleting events for character {character_id}: {str(e)}",
            extra={'user_id': current_user['user_id'], 'character_id': character_id}
        )
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete character events: {str(e)}"
        )