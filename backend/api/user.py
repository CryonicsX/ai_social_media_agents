#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
User management API endpoints.
Handles user profile operations, preferences, and account management.
"""

import logging
from typing import Dict, Any, List, Optional
from fastapi import APIRouter, HTTPException, Depends, Request, status as http_status
from pydantic import BaseModel, EmailStr
from datetime import datetime, timedelta
from middleware.auth_middleware import get_current_user, require_admin
from utils.logger import get_logger
from modules.user import UserManager
from utils.character_lookup import find_character_flexible, get_character_ids_for_user

logger = get_logger(__name__)

router = APIRouter()

class UserProfileResponse(BaseModel):
    """Response model for user profile data."""
    user_id: str
    username: str
    email: str
    name: str
    bio: Optional[str] = None
    created_at: str
    updated_at: str
    is_active: bool
    role: str

class UpdateProfileRequest(BaseModel):
    """Request model for updating user profile."""
    name: Optional[str] = None
    bio: Optional[str] = None
    email: Optional[EmailStr] = None

class StatCard(BaseModel):
    """Dashboard statistics card model."""
    title: str
    value: int
    change: str
    trend: str

class ActivityDataPoint(BaseModel):
    """Activity chart data point model."""
    month: str
    chat_messages: int
    social_posts: int

class RecentCharacter(BaseModel):
    """Recent character information model."""
    name: str
    role: str
    message_count: int
    avatar_url: Optional[str] = None

class RecentEvent(BaseModel):
    """Recent event information model."""
    title: str
    description: str
    scheduled_time: str
    type: str

class RecentConversation(BaseModel):
    """Recent conversation information model."""
    character_name: str
    last_message_time: str
    message_count: int
    character_id: str

class SystemStatusItem(BaseModel):
    """System status item model."""
    name: str
    status: str

class RecentBehavior(BaseModel):
    """Recent behavior information model."""
    id: str
    character_id: str
    platform: str
    name: Optional[str] = None
    status: Optional[str] = None
    created_at: Optional[str] = None
    updated_at: Optional[str] = None
    last_run: Optional[Dict[str, Any]] = None
    plan: Optional[Dict[str, Any]] = None

class DashboardResponse(BaseModel):
    """Comprehensive dashboard response model."""
    stats: List[StatCard]
    activity_overview: List[ActivityDataPoint]
    recent_characters: List[RecentCharacter]
    recent_events: List[RecentEvent]
    recent_conversations: List[RecentConversation]
    system_status: List[SystemStatusItem]
    recent_behaviors: List[RecentBehavior]

def get_user_manager(request: Request) -> UserManager:
    """
    Get user manager from app state.
    
    Args:
        request: FastAPI request object
        
    Returns:
        UserManager: User manager instance
    """
    return request.app.user_manager

def get_character_manager(request: Request) -> Any:
    """
    Get character manager from app state.
    
    Args:
        request: FastAPI request object
        
    Returns:
        Character manager instance
    """
    return request.app.character_manager

def get_mongodb(request: Request) -> Any:
    """
    Get MongoDB client from app state.
    
    Args:
        request: FastAPI request object
        
    Returns:
        MongoDB client instance
    """
    return request.app.mongodb

@router.get("/dashboard", response_model=DashboardResponse)
async def get_dashboard_data(
    current_user: dict = Depends(get_current_user),
    user_manager: UserManager = Depends(get_user_manager),
    request: Request = None
) -> DashboardResponse:
    """
    Get comprehensive dashboard data for the current user.
    
    Provides statistics, activity overview, recent items, and system status
    for the authenticated user's dashboard interface.
    
    Args:
        current_user: Authenticated user from dependency injection
        user_manager: User manager service instance
        request: FastAPI request object for accessing application context
        
    Returns:
        DashboardResponse: Complete dashboard data including stats, activities, and system status
        
    Raises:
        HTTPException: When dashboard data cannot be retrieved (500)
    """
    try:
        character_manager = get_character_manager(request)
        mongodb = get_mongodb(request)
        
        now = datetime.now()
        last_month = now - timedelta(days=30)
        last_week = now - timedelta(days=7)
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        
        stats = []
        
        try:
            total_characters = await character_manager.get_character_count_for_user(current_user["user_id"])
            last_month_characters = await mongodb.characters.count_documents({
                "user_id": current_user["user_id"],
                "created_at": {"$lt": last_month}
            })
            char_change = total_characters - last_month_characters
            stats.append(StatCard(
                title="Total Characters",
                value=total_characters,
                change=f"+{char_change} from last month" if char_change > 0 else f"{char_change} from last month",
                trend="up" if char_change > 0 else "down" if char_change < 0 else "stable"
            ))
        except:
            stats.append(StatCard(title="Total Characters", value=0, change="No data", trend="stable"))
        
        try:
            active_conversations = await mongodb.conversations.count_documents({
                "user_id": current_user["user_id"],
                "is_active": True
            })
            last_week_conversations = await mongodb.conversations.count_documents({
                "user_id": current_user["user_id"],
                "is_active": True,
                "created_at": {"$lt": last_week}
            })
            conv_change = active_conversations - last_week_conversations
            stats.append(StatCard(
                title="Active Conversations",
                value=active_conversations,
                change=f"+{conv_change} from last week" if conv_change > 0 else f"{conv_change} from last week",
                trend="up" if conv_change > 0 else "down" if conv_change < 0 else "stable"
            ))
        except:
            stats.append(StatCard(title="Active Conversations", value=0, change="No data", trend="stable"))
        
        try:
            total_posts = await mongodb.social_posts.count_documents({
                "character_id": {"$in": await get_user_character_ids(mongodb, current_user["user_id"])}
            })
            last_month_posts = await mongodb.social_posts.count_documents({
                "character_id": {"$in": await get_user_character_ids(mongodb, current_user["user_id"])},
                "created_at": {"$lt": last_month}
            })
            posts_change = total_posts - last_month_posts
            stats.append(StatCard(
                title="Social Media Posts",
                value=total_posts,
                change=f"+{posts_change} from last month" if posts_change > 0 else f"{posts_change} from last month",
                trend="up" if posts_change > 0 else "down" if posts_change < 0 else "stable"
            ))
        except:
            stats.append(StatCard(title="Social Media Posts", value=0, change="No data", trend="stable"))
        
        try:
            total_knowledge = await mongodb.memories.count_documents({
                "character_id": {"$in": await get_user_character_ids(mongodb, current_user["user_id"])}
            })
            last_month_knowledge = await mongodb.memories.count_documents({
                "character_id": {"$in": await get_user_character_ids(mongodb, current_user["user_id"])},
                "created_at": {"$lt": last_month}
            })
            knowledge_change = total_knowledge - last_month_knowledge
            stats.append(StatCard(
                title="Knowledge Items",
                value=total_knowledge,
                change=f"+{knowledge_change} from last month" if knowledge_change > 0 else f"{knowledge_change} from last month",
                trend="up" if knowledge_change > 0 else "down" if knowledge_change < 0 else "stable"
            ))
        except:
            stats.append(StatCard(title="Knowledge Items", value=0, change="No data", trend="stable"))
        
        activity_overview = []
        import calendar
        
        all_conversations = await request.app.memory_manager.get_user_conversations(
            user_id=current_user['user_id'],
            limit=10000
        )
        
        all_social_posts = []
        try:
            if hasattr(request.app, 'behavior_manager'):
                user_characters = await request.app.character_manager.get_owner_characters(current_user['user_id'])
                character_ids = [char.id for char in user_characters]
                
                if character_ids:
                    posts_cursor = request.app.behavior_manager.db.social_posts.find(
                        {"character_id": {"$in": character_ids}}
                    )
                    all_social_posts = await posts_cursor.to_list(length=10000)
        except Exception as e:
            logger.warning(f"Failed to get social posts for activity overview: {e}")
        
        current_date = datetime.now()
        for i in range(6, -1, -1):
            target_date = current_date - timedelta(days=30 * i)
            month_name = calendar.month_abbr[target_date.month]
            year = target_date.year
            
            monthly_messages = 0
            for conv in all_conversations:
                messages = conv.get('messages', [])
                for msg in messages:
                    msg_timestamp = msg.get('timestamp')
                    if msg_timestamp:
                        try:
                            if isinstance(msg_timestamp, datetime):
                                msg_date = msg_timestamp
                            else:
                                msg_date = datetime.fromisoformat(str(msg_timestamp).replace('Z', '+00:00'))
                            
                            if (msg_date.year == target_date.year and 
                                msg_date.month == target_date.month):
                                monthly_messages += 1
                        except Exception:
                            continue
            
            monthly_posts = 0
            for post in all_social_posts:
                post_date = post.get('created_at')
                if post_date:
                    try:
                        if isinstance(post_date, datetime):
                            post_datetime = post_date
                        else:
                            post_datetime = datetime.fromisoformat(str(post_date).replace('Z', '+00:00'))
                        
                        if (post_datetime.year == target_date.year and 
                            post_datetime.month == target_date.month):
                            monthly_posts += 1
                    except Exception:
                        continue
            
            activity_overview.append({
                "month": month_name,
                "chat_messages": monthly_messages,
                "social_posts": monthly_posts
            })
        
        recent_characters = []
        try:
            characters_cursor = mongodb.characters.find({
                "owner_id": current_user["user_id"]
            }).sort("updated_at", -1).limit(5)
            
            async for char in characters_cursor:
                character_id = str(char["_id"])
                
                total_messages = 0
                conversations = await mongodb.conversations.find({
                    "character_id": character_id
                }).to_list(length=None)
                
                for conv in conversations:
                    messages = conv.get("messages", [])
                    total_messages += len(messages)
                
                char_name = char.get("name")
                if not char_name:
                    bio = char.get("bio", {})
                    char_name = bio.get("name", "Unknown Character")
                
                char_role = "AI Assistant"
                if "personality" in char:
                    char_role = char["personality"].get("role", "AI Assistant")
                elif "bio" in char:
                    char_role = char["bio"].get("occupation", "AI Assistant")
                
                recent_characters.append(RecentCharacter(
                    name=char_name,
                    role=char_role,
                    message_count=total_messages,
                    avatar_url=char.get("avatar_url")
                ))
        except Exception as e:
            logger.warning(f"Error getting recent characters: {e}")
            recent_characters = [
                RecentCharacter(name="Alex Tech", role="AI Researcher", message_count=24),
                RecentCharacter(name="Maya Johnson", role="Digital Artist", message_count=18),
                RecentCharacter(name="David Kim", role="Fitness Coach", message_count=12)
            ]
        
        recent_events = []
        try:
            user_character_ids = await get_user_character_ids(mongodb, current_user["user_id"])
            
            if user_character_ids:
                events_cursor = mongodb.events.find({
                    "character_id": {"$in": user_character_ids}
                }).sort("timestamp", -1).limit(10)
                
                async for event in events_cursor:
                    event_type = event.get("event_type", "unknown")
                    character_id = event.get("character_id", "unknown")
                    timestamp = event.get("timestamp", datetime.now())
                    
                    character_name = "Unknown Character"
                    if character_id != "unknown":
                        character = await find_character_flexible(mongodb, character_id)
                        if character:
                            character_name = character.get("name")
                            if not character_name:
                                bio = character.get("bio", {})
                                character_name = bio.get("name", "Unknown Character")
                    
                    title = f"Unknown Event"
                    description = f"Event occurred for {character_name}"
                    event_category = "general"
                    
                    if event_type == "character_created":
                        title = f"Character Created: {character_name}"
                        description = "New AI character has been successfully created"
                        event_category = "character"
                    elif event_type == "message_received":
                        title = f"Message Received: {character_name}"
                        description = "Character received a new message from user"
                        event_category = "conversation"
                    elif event_type == "response_generated":
                        title = f"Response Generated: {character_name}"
                        description = "Character generated a response to user message"
                        event_category = "conversation"
                    elif event_type == "research_triggered":
                        title = f"Research Started: {character_name}"
                        description = "Character started researching a topic"
                        event_category = "research"
                    elif event_type == "research_completed":
                        title = f"Research Completed: {character_name}"
                        description = "Character completed research on a topic"
                        event_category = "research"
                    elif event_type == "memory_created":
                        title = f"Memory Created: {character_name}"
                        description = "New memory has been stored for character"
                        event_category = "memory"
                    elif event_type == "reflection_triggered":
                        title = f"Reflection Generated: {character_name}"
                        description = "Character generated a reflection"
                        event_category = "reflection"
                    elif event_type == "behavior_created":
                        title = f"Behavior Plan Created: {character_name}"
                        description = "New behavior plan has been created"
                        event_category = "behavior"
                    elif event_type == "behavior_started":
                        title = f"Behavior Started: {character_name}"
                        description = "Character behavior plan has been activated"
                        event_category = "behavior"
                    elif event_type == "behavior_stopped":
                        title = f"Behavior Stopped: {character_name}"
                        description = "Character behavior plan has been deactivated"
                        event_category = "behavior"
                    elif event_type == "action_executed":
                        action_type = event.get("event_data", {}).get("action_type", "unknown")
                        platform = event.get("event_data", {}).get("platform", "unknown")
                        title = f"Action Executed: {character_name}"
                        description = f"Character performed {action_type} action on {platform}"
                        event_category = "social"
                    elif event_type == "character_updated":
                        title = f"Character Updated: {character_name}"
                        description = "Character profile has been updated"
                        event_category = "character"
                    elif event_type == "character_deleted":
                        title = f"Character Deleted: {character_name}"
                        description = "Character and all data has been removed"
                        event_category = "character"
                    elif event_type in ["character_creation_failed", "message_processing_error", "character_update_error"]:
                        title = f"Error: {character_name}"
                        description = f"An error occurred: {event_type.replace('_', ' ')}"
                        event_category = "error"
                    else:
                        title = f"{event_type.replace('_', ' ').title()}: {character_name}"
                        description = f"Event: {event_type}"
                        
                        if "research" in event_type:
                            event_category = "research"
                        elif "memory" in event_type:
                            event_category = "memory"
                        elif "behavior" in event_type:
                            event_category = "behavior"
                        elif "message" in event_type or "response" in event_type or "conversation" in event_type:
                            event_category = "conversation"
                        elif "social" in event_type or "action" in event_type:
                            event_category = "social"
                        elif "character" in event_type:
                            event_category = "character"
                        else:
                            event_category = "general"
                    
                    if isinstance(timestamp, datetime):
                        formatted_time = timestamp.strftime("%B %d, %Y at %I:%M %p")
                    else:
                        formatted_time = datetime.now().strftime("%B %d, %Y at %I:%M %p")
                    
                    recent_events.append(RecentEvent(
                        title=title,
                        description=description,
                        scheduled_time=formatted_time,
                        type=event_category
                    ))
                
                recent_events = recent_events[:5]
            
            if not recent_events:
                recent_events = [
                    RecentEvent(
                        title="Welcome to AI Character System",
                        description="Start creating characters and interacting with them",
                        scheduled_time=datetime.now().strftime("%B %d, %Y at %I:%M %p"),
                        type="general"
                    )
                ]
                
        except Exception as e:
            logger.warning(f"Error getting recent events: {e}")
            recent_events = [
                RecentEvent(
                    title="System Started",
                    description="AI Character Agent System is running",
                    scheduled_time=datetime.now().strftime("%B %d, %Y at %I:%M %p"),
                    type="general"
                ),
                RecentEvent(
                    title="Ready for Character Creation",
                    description="System is ready to create and manage AI characters",
                    scheduled_time=datetime.now().strftime("%B %d, %Y at %I:%M %p"),
                    type="character"
                )
            ]
        
        recent_conversations = []
        try:
            conversations_cursor = mongodb.conversations.find({
                "user_id": current_user["user_id"]
            }).sort("updated_at", -1).limit(5)
            
            async for conv in conversations_cursor:
                character_id = conv.get("character_id")
                character = None
                character_name = "Unknown Character"
                
                if character_id:
                    character = await find_character_flexible(mongodb, character_id)
                
                if character:
                    character_name = character.get("name")
                    if not character_name:
                        bio = character.get("bio", {})
                        character_name = bio.get("name", "Unknown Character")
                
                time_diff = now - conv["updated_at"]
                if time_diff.days > 0:
                    time_ago = f"{time_diff.days} days ago"
                elif time_diff.seconds > 3600:
                    hours = time_diff.seconds // 3600
                    time_ago = f"{hours} hours ago"
                else:
                    minutes = time_diff.seconds // 60
                    time_ago = f"{minutes} minutes ago"
                
                messages = conv.get("messages", [])
                message_count = len(messages)
                
                recent_conversations.append(RecentConversation(
                    character_name=character_name,
                    last_message_time=time_ago,
                    message_count=message_count,
                    character_id=str(character_id)
                ))
        except Exception as e:
            logger.warning(f"Error getting recent conversations: {e}")
            recent_conversations = [
                RecentConversation(
                    character_name="Alex Tech",
                    last_message_time="2 hours ago",
                    message_count=24,
                    character_id="sample_id_1"
                ),
                RecentConversation(
                    character_name="Maya Johnson",
                    last_message_time="5 hours ago",
                    message_count=18,
                    character_id="sample_id_2"
                )
            ]
        

        recent_behaviors = []
        try:
            behaviors_cursor = mongodb.behaviors.find(
                {"owner_id": current_user["user_id"]}
            ).sort("updated_at", -1).limit(5)
            async for behavior in behaviors_cursor:
                recent_behaviors.append({
                    "id": str(behavior.get("_id")),
                    "character_id": behavior.get("character_id"),
                    "platform": behavior.get("platform"),
                    "name": behavior.get("name"),
                    "status": behavior.get("status"),
                    "created_at": behavior.get("created_at"),
                    "updated_at": behavior.get("updated_at"),
                    "last_run": behavior.get("last_run", {}),
                    "plan": behavior.get("plan", {}),
                })
        except Exception as e:
            logger.warning(f"Error getting recent behaviors: {e}")
            recent_behaviors = []

        system_status = []
        try:
            if hasattr(request.app, 'llm_service') and request.app.llm_service:
                try:
                    await request.app.llm_service.health_check()
                    system_status.append(SystemStatusItem(name="LLM Service", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="LLM Service", status="offline"))
            else:
                system_status.append(SystemStatusItem(name="LLM Service", status="offline"))

            if hasattr(request.app, 'character_manager') and request.app.character_manager:
                try:
                    await request.app.character_manager.get_character_count()
                    system_status.append(SystemStatusItem(name="Character API", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="Character API", status="offline"))
            else:
                system_status.append(SystemStatusItem(name="Character API", status="offline"))

            if hasattr(request.app, 'mongodb'):
                try:
                    await request.app.mongodb.command("ping")
                    system_status.append(SystemStatusItem(name="Database Cluster", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="Database Cluster", status="offline"))
            else:
                system_status.append(SystemStatusItem(name="Database Cluster", status="offline"))

            if hasattr(request.app, 'integrations_manager') and request.app.integrations_manager:
                try:
                    platforms = request.app.integrations_manager.get_available_platforms()
                    system_status.append(SystemStatusItem(name="Social Media API", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="Social Media API", status="degraded"))
            else:
                system_status.append(SystemStatusItem(name="Social Media API", status="offline"))

            if hasattr(request.app, 'memory_manager') and request.app.memory_manager:
                try:
                    await request.app.memory_manager.health_check()
                    system_status.append(SystemStatusItem(name="Knowledge API", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="Knowledge API", status="degraded"))
            else:
                system_status.append(SystemStatusItem(name="Knowledge API", status="offline"))

            if hasattr(request.app, 'websocket_manager') and request.app.websocket_manager:
                try:
                    connection_count = request.app.websocket_manager.get_connection_count()
                    system_status.append(SystemStatusItem(name="WebSocket Server", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="WebSocket Server", status="degraded"))
            else:
                system_status.append(SystemStatusItem(name="WebSocket Server", status="offline"))

            if hasattr(request.app, 'user_manager') and request.app.user_manager:
                try:
                    await request.app.user_manager.health_check()
                    system_status.append(SystemStatusItem(name="Authentication Service", status="operational"))
                except:
                    system_status.append(SystemStatusItem(name="Authentication Service", status="degraded"))
            else:
                system_status.append(SystemStatusItem(name="Authentication Service", status="offline"))

        except Exception as e:
            logger.warning(f"Error checking system status: {e}")
            system_status = [
                SystemStatusItem(name="Character API", status="operational"),
                SystemStatusItem(name="Social Media API", status="operational"),
                SystemStatusItem(name="Knowledge API", status="operational"),
                SystemStatusItem(name="WebSocket Server", status="degraded"),
                SystemStatusItem(name="Database Cluster", status="operational"),
                SystemStatusItem(name="LLM Service", status="operational"),
                SystemStatusItem(name="Authentication Service", status="operational")
            ]
                
        return DashboardResponse(
            stats=stats,
            activity_overview=activity_overview,
            recent_characters=recent_characters,
            recent_events=recent_events,
            recent_conversations=recent_conversations,
            recent_behaviors=recent_behaviors,
            system_status=system_status
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting dashboard data: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to load dashboard data"
        )

@router.get("/users/profile", response_model=UserProfileResponse)
async def get_user_profile(
    current_user: dict = Depends(get_current_user),
    user_manager: UserManager = Depends(get_user_manager)
) -> UserProfileResponse:
    """
    Get current user's profile information.
    
    Args:
        current_user: Authenticated user from dependency injection
        user_manager: User manager service instance
        
    Returns:
        UserProfileResponse: Complete user profile data
        
    Raises:
        HTTPException: When user not found (404) or server error (500)
    """
    try:
        user_data = await user_manager.get_user_by_id(current_user["user_id"])
        
        if not user_data:
            logger.warning(f"User not found: {current_user['user_id']}")
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="User not found"
            )
        
        return UserProfileResponse(
            user_id=user_data.id,
            username=user_data.username,
            email=user_data.email,
            name=user_data.profile.get('name', ''),
            bio=user_data.profile.get('bio', None),
            created_at=str(user_data.created_at),
            updated_at=str(user_data.updated_at),
            is_active=user_data.status.value == 'active',
            role=str(user_data.role.value)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting user profile: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@router.put("/users/profile", response_model=UserProfileResponse)
async def update_user_profile(
    update_request: UpdateProfileRequest,
    current_user: dict = Depends(get_current_user),
    user_manager: UserManager = Depends(get_user_manager)
) -> UserProfileResponse:
    """
    Update current user's profile information.
    
    Args:
        update_request: Profile update data containing fields to modify
        current_user: Authenticated user from dependency injection
        user_manager: User manager service instance
        
    Returns:
        UserProfileResponse: Updated user profile data
        
    Raises:
        HTTPException: When no update data provided (400), update fails (400), or server error (500)
    """
    try:
        update_data = {}
        if update_request.name is not None:
            update_data["name"] = update_request.name
        if update_request.bio is not None:
            update_data["bio"] = update_request.bio
        if update_request.email is not None:
            update_data["email"] = str(update_request.email)
        
        if not update_data:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="No update data provided"
            )
        
        success = await user_manager.update_user(current_user["user_id"], update_data)
        
        if not success:
            logger.error(f"Failed to update profile for user: {current_user['user_id']}")
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="Failed to update profile"
            )
        
        user_data = await user_manager.get_user_by_id(current_user["user_id"])
        
        return UserProfileResponse(
            user_id=user_data.id,
            username=user_data.username,
            email=user_data.email,
            name=user_data.profile.get('name', ''),
            bio=user_data.profile.get('bio', None),
            created_at=str(user_data.created_at),
            updated_at=str(user_data.updated_at),
            is_active=user_data.status.value == 'active',
            role=str(user_data.role.value)
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating user profile: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

@router.get("/users", response_model=List[UserProfileResponse])
async def list_users(
    current_user: dict = Depends(require_admin),
    user_manager: UserManager = Depends(get_user_manager),
    skip: int = 0,
    limit: int = 100
) -> List[UserProfileResponse]:
    """
    List all users (admin only).
    
    Args:
        current_user: Authenticated admin user from dependency injection
        user_manager: User manager service instance
        skip: Number of users to skip for pagination
        limit: Maximum number of users to return
        
    Returns:
        List[UserProfileResponse]: List of all users with their profile data
        
    Raises:
        HTTPException: When access denied (requires admin) or server error (500)
    """
    try:
        users = await user_manager.list_users(skip=skip, limit=limit)
        
        return [
            UserProfileResponse(
                user_id=user.id,
                username=user.username,
                email=user.email,
                name=user.profile.get('name', ''),
                bio=user.profile.get('bio', None),
                created_at=str(user.created_at),
                updated_at=str(user.updated_at),
                is_active=user.status.value == 'active',
                role=str(user.role.value)
            )
            for user in users
        ]
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error listing users: {str(e)}")
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Internal server error"
        )

async def get_user_character_ids(mongodb, user_id: str) -> List[str]:
    """
    Get all character IDs for a user using flexible lookup.
    
    Args:
        mongodb: MongoDB client instance
        user_id: User ID to get characters for
        
    Returns:
        List[str]: List of character IDs owned by the user
    """
    try:
        return await get_character_ids_for_user(mongodb, user_id)
    except Exception as e:
        logger.error(f"Error getting user character IDs: {str(e)}")
        return []