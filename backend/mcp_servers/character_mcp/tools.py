#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character MCP Tools
===================

This module defines all tools available to individual Character MCP servers.
Each character has isolated access to only their own data and capabilities,
ensuring security and preventing cross-character data access.

Tool Categories:
- Self-Awareness: Access to own character data and metrics
- Behavior Management: Control over own behaviors and activities
- Social Media Control: Management of own social media accounts
- Performance Monitoring: Personal analytics and optimization
- Memory Management: Access to own conversations and interactions
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime, timedelta
from dataclasses import dataclass

logger = logging.getLogger(__name__)


@dataclass
class CharacterMCPTools:
    """
    Character MCP Tools implementation.
    
    This class provides tools that allow a character to access and manage
    their own data, behaviors, and social media presence. All tools are
    scoped to the specific character and cannot access other characters' data.
    
    Security Note: All methods validate that operations are performed only
    on data belonging to the character associated with this MCP instance.
    """
    
    def __init__(
        self,
        character_id: str,
        db_client,
        character_manager,
        behavior_manager,
        integrations_manager
    ):
        """
        Initialize Character MCP tools for a specific character.
        
        Args:
            character_id: ID of the character this MCP instance serves
            db_client: Database client for data operations
            character_manager: Character management service
            behavior_manager: Behavior management service
            integrations_manager: Social media integrations service
        """
        self.character_id = character_id
        self.db = db_client
        self.character_manager = character_manager
        self.behavior_manager = behavior_manager
        self.integrations_manager = integrations_manager
        
        logger.info(f"Character MCP tools initialized for character: {character_id}")
    
    # ==================== Self-Awareness Tools ====================
    
    async def get_my_info(self) -> Dict[str, Any]:
        """
        Get comprehensive information about myself (this character).
        
        Returns:
            Dictionary containing complete character information
        """
        try:
            logger.info(f"Character {self.character_id} accessing own information")
            
            # Get character data from manager
            character = await self.character_manager.get_character(self.character_id)
            if not character:
                return {
                    "success": False,
                    "error": "Character data not found"
                }
            
            # Build comprehensive self-information
            result = {
                "success": True,
                "character_info": {
                    "identity": {
                        "id": self.character_id,
                        "name": getattr(character, 'name', 'Unknown'),
                        "bio": getattr(character, 'bio', {}),
                        "personality": getattr(character, 'personality', {}),
                        "core_values": getattr(character, 'core_values', []),
                        "backstory": getattr(character, 'backstory', ''),
                        "quirks": getattr(character, 'quirks', [])
                    },
                    "status": {
                        "is_active": getattr(character, 'is_active', False),
                        "is_public": getattr(character, 'is_public', False),
                        "created_at": getattr(character, 'created_at', None),
                        "updated_at": getattr(character, 'updated_at', None)
                    },
                    "configuration": {
                        "daily_rhythms": getattr(character, 'daily_rhythms', {}),
                        "growth_parameters": getattr(character, 'growth_parameters', {}),
                        "current_state": getattr(character, 'current_state', {}),
                        "llm_config": getattr(character, 'llm_config', {})
                    },
                    "metrics": getattr(character, 'metrics', {}),
                    "social_accounts": getattr(character, 'social_accounts', {})
                }
            }
            
            logger.info(f"Character {self.character_id} retrieved own information successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error getting character info for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get character info: {str(e)}"
            }
    
    async def get_my_current_state(self) -> Dict[str, Any]:
        """
        Get my current emotional and mental state.
        
        Returns:
            Dictionary containing current character state
        """
        try:
            logger.info(f"Character {self.character_id} checking current state")
            
            character = await self.character_manager.get_character(self.character_id)
            if not character:
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            current_state = getattr(character, 'current_state', {})
            
            # Add runtime information
            state_info = {
                "success": True,
                "current_state": current_state,
                "state_analysis": {
                    "mood": current_state.get("mood", "unknown"),
                    "energy_level": current_state.get("energy_level", "unknown"),
                    "curiosity_level": current_state.get("curiosity_level", 0),
                    "attention_capacity": current_state.get("attention_capacity", 0),
                    "active_conversations": current_state.get("active_conversation_count", 0),
                    "last_interaction": current_state.get("last_interaction_time")
                },
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Character {self.character_id} state check completed")
            return state_info
            
        except Exception as e:
            logger.error(f"Error getting current state for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get current state: {str(e)}"
            }
    
    async def update_my_state(self, new_state: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update my current emotional and mental state.
        
        Args:
            new_state: Dictionary of state updates
            
        Returns:
            Dictionary containing update result
        """
        try:
            logger.info(f"Character {self.character_id} updating state: {list(new_state.keys())}")
            
            character = await self.character_manager.get_character(self.character_id)
            if not character:
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            # Update character state
            character.update_state(new_state)
            
            # Save to database
            if self.db is not None:
                await self.db.characters.update_one(
                    {"character_id": self.character_id},
                    {"$set": {
                        "current_state": character.current_state,
                        "updated_at": datetime.now().isoformat()
                    }}
                )
            
            result = {
                "success": True,
                "updated_fields": list(new_state.keys()),
                "new_state": character.current_state,
                "timestamp": datetime.now().isoformat()
            }
            
            logger.info(f"Character {self.character_id} state updated successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error updating state for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to update state: {str(e)}"
            }
    
    # ==================== Social Media Tools ====================
    
    async def get_my_social_accounts(self) -> Dict[str, Any]:
        """
        Get information about my connected social media accounts.
        
        Returns:
            Dictionary containing social media account information
        """
        try:
            logger.info(f"Character {self.character_id} accessing social accounts info")
            
            character = await self.character_manager.get_character(self.character_id)
            if not character:
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            social_accounts = getattr(character, 'social_accounts', {})
            
            # Process account information (remove sensitive data)
            processed_accounts = {}
            for platform, account_data in social_accounts.items():
                if isinstance(account_data, dict):
                    processed_accounts[platform] = {
                        "platform": platform,
                        "username": account_data.get("username"),
                        "display_name": account_data.get("display_name"),
                        "is_active": account_data.get("is_active", False),
                        "connected_at": account_data.get("connected_at"),
                        "followers_count": account_data.get("followers_count", 0),
                        "following_count": account_data.get("following_count", 0),
                        "verified": account_data.get("verified", False),
                        "profile_image_url": account_data.get("profile_image_url"),
                        "bio": account_data.get("bio"),
                        "location": account_data.get("location"),
                        "url": account_data.get("url")
                    }
            
            result = {
                "success": True,
                "social_accounts": processed_accounts,
                "connected_platforms": list(processed_accounts.keys()),
                "active_platforms": [
                    platform for platform, data in processed_accounts.items()
                    if data.get("is_active", False)
                ]
            }
            
            logger.info(f"Character {self.character_id} retrieved social accounts info")
            return result
            
        except Exception as e:
            logger.error(f"Error getting social accounts for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get social accounts: {str(e)}"
            }
    
    async def get_my_social_stats(
        self,
        platform: Optional[str] = None,
        time_range: str = "7d"
    ) -> Dict[str, Any]:
        """
        Get my social media statistics and performance metrics.
        
        Args:
            platform: Specific platform to get stats for, or None for all
            time_range: Time range for statistics (1d, 7d, 30d)
            
        Returns:
            Dictionary containing social media statistics
        """
        try:
            logger.info(f"Character {self.character_id} getting social stats for {platform or 'all platforms'}")
            
            # Calculate time range
            time_ranges = {
                "1d": timedelta(days=1),
                "7d": timedelta(days=7),
                "30d": timedelta(days=30)
            }
            
            if time_range not in time_ranges:
                return {
                    "success": False,
                    "error": f"Invalid time range: {time_range}"
                }
            
            start_time = datetime.now() - time_ranges[time_range]
            
            # Build query filter
            query_filter = {
                "character_id": self.character_id,
                "created_at": {"$gte": start_time.isoformat()}
            }
            
            if platform:
                query_filter["platform"] = platform
            
            # Get social posts statistics
            stats = {}
            if self.db is not None:
                # Get post counts and engagement
                posts = await self.db.social_posts.find(query_filter).to_list(length=None)
                
                platform_stats = {}
                for post in posts:
                    plat = post.get("platform", "unknown")
                    if plat not in platform_stats:
                        platform_stats[plat] = {
                            "posts_count": 0,
                            "total_likes": 0,
                            "total_shares": 0,
                            "total_comments": 0,
                            "total_views": 0
                        }
                    
                    platform_stats[plat]["posts_count"] += 1
                    metrics = post.get("metrics", {})
                    platform_stats[plat]["total_likes"] += metrics.get("likes", 0)
                    platform_stats[plat]["total_shares"] += metrics.get("shares", 0)
                    platform_stats[plat]["total_comments"] += metrics.get("comments", 0)
                    platform_stats[plat]["total_views"] += metrics.get("views", 0)
                
                # Calculate engagement rates
                for plat, data in platform_stats.items():
                    posts_count = data["posts_count"]
                    if posts_count > 0:
                        data["avg_likes_per_post"] = data["total_likes"] / posts_count
                        data["avg_shares_per_post"] = data["total_shares"] / posts_count
                        data["avg_comments_per_post"] = data["total_comments"] / posts_count
                        data["avg_views_per_post"] = data["total_views"] / posts_count
                        
                        total_engagement = data["total_likes"] + data["total_shares"] + data["total_comments"]
                        data["total_engagement"] = total_engagement
                        data["avg_engagement_per_post"] = total_engagement / posts_count
                
                stats = platform_stats
            
            result = {
                "success": True,
                "time_range": time_range,
                "platform": platform or "all",
                "statistics": stats,
                "summary": {
                    "total_platforms": len(stats),
                    "total_posts": sum(s.get("posts_count", 0) for s in stats.values()),
                    "total_engagement": sum(s.get("total_engagement", 0) for s in stats.values())
                },
                "generated_at": datetime.now().isoformat()
            }
            
            logger.info(f"Character {self.character_id} retrieved social stats successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error getting social stats for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get social stats: {str(e)}"
            }
    
    async def get_my_recent_posts(
        self,
        platform: Optional[str] = None,
        limit: int = 20
    ) -> Dict[str, Any]:
        """
        Get my recent social media posts.
        
        Args:
            platform: Specific platform to get posts from
            limit: Maximum number of posts to return
            
        Returns:
            Dictionary containing recent posts
        """
        try:
            logger.info(f"Character {self.character_id} getting recent posts from {platform or 'all platforms'}")
            
            if self.db is None:
                return {
                    "success": False,
                    "error": "Database not available"
                }
            
            # Build query filter
            query_filter = {"character_id": self.character_id}
            if platform:
                query_filter["platform"] = platform
            
            # Get recent posts
            cursor = self.db.social_posts.find(query_filter).sort("created_at", -1).limit(limit)
            posts = await cursor.to_list(length=limit)
            
            # Format posts for response
            formatted_posts = []
            for post in posts:
                formatted_posts.append({
                    "id": str(post.get("_id")),
                    "platform": post.get("platform"),
                    "content": post.get("content", ""),
                    "created_at": post.get("created_at"),
                    "status": post.get("status"),
                    "platform_post_id": post.get("platform_post_id"),
                    "url": post.get("url"),
                    "metrics": post.get("metrics", {}),
                    "post_type": post.get("post_type", "original")
                })
            
            result = {
                "success": True,
                "posts": formatted_posts,
                "count": len(formatted_posts),
                "platform": platform or "all",
                "limit": limit
            }
            
            logger.info(f"Character {self.character_id} retrieved {len(formatted_posts)} recent posts")
            return result
            
        except Exception as e:
            logger.error(f"Error getting recent posts for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get recent posts: {str(e)}"
            }
    
    # ==================== Behavior Management Tools ====================
    
    async def get_my_behaviors(self, status: Optional[str] = None) -> Dict[str, Any]:
        """
        Get information about my current behaviors.
        
        Args:
            status: Filter by behavior status (active, inactive, error)
            
        Returns:
            Dictionary containing behavior information
        """
        try:
            logger.info(f"Character {self.character_id} getting own behaviors with status: {status}")
            
            if self.db is None:
                return {
                    "success": False,
                    "error": "Database not available"
                }
            
            # Build query filter
            query_filter = {"character_id": self.character_id}
            if status:
                query_filter["status"] = status
            
            # Get behaviors
            behaviors = await self.db.behaviors.find(query_filter).sort("updated_at", -1).to_list(length=None)
            
            # Format behaviors for response
            formatted_behaviors = []
            for behavior in behaviors:
                plan = behavior.get("plan", {})
                actions = plan.get("actions", [])
                
                formatted_behaviors.append({
                    "id": str(behavior.get("_id")),
                    "name": behavior.get("name"),
                    "platform": behavior.get("platform"),
                    "status": behavior.get("status"),
                    "created_at": behavior.get("created_at"),
                    "updated_at": behavior.get("updated_at"),
                    "last_run": behavior.get("last_run", {}),
                    "global_settings": plan.get("global_settings", {}),
                    "actions": [
                        {
                            "type": action.get("type"),
                            "interval_minutes": action.get("interval_minutes"),
                            "parameters": action.get("parameters", {})
                        }
                        for action in actions
                    ],
                    "actions_count": len(actions)
                })
            
            # Calculate statistics
            total_behaviors = len(formatted_behaviors)
            active_behaviors = len([b for b in formatted_behaviors if b["status"] == "active"])
            
            result = {
                "success": True,
                "behaviors": formatted_behaviors,
                "statistics": {
                    "total_behaviors": total_behaviors,
                    "active_behaviors": active_behaviors,
                    "inactive_behaviors": total_behaviors - active_behaviors
                },
                "filter": {"status": status} if status else {}
            }
            
            logger.info(f"Character {self.character_id} retrieved {total_behaviors} behaviors")
            return result
            
        except Exception as e:
            logger.error(f"Error getting behaviors for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get behaviors: {str(e)}"
            }
    
    async def manage_my_behavior(
        self,
        behavior_id: str,
        action: str,
        parameters: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Manage one of my behaviors (start, stop, modify).
        
        Args:
            behavior_id: ID of the behavior to manage
            action: Action to perform (start, stop, restart, modify)
            parameters: Additional parameters for modify action
            
        Returns:
            Dictionary containing operation result
        """
        try:
            logger.info(f"Character {self.character_id} managing behavior {behavior_id} with action: {action}")
            
            # Verify behavior belongs to this character
            if self.db is not None:
                behavior = await self.db.behaviors.find_one({"_id": behavior_id})
                if not behavior or behavior.get("character_id") != self.character_id:
                    return {
                        "success": False,
                        "error": "Behavior not found or access denied"
                    }
            
            # Perform the action through behavior manager
            result = await self.behavior_manager.manage_behavior(
                behavior_id=behavior_id,
                action=action,
                parameters=parameters
            )
            
            # Add character context to result
            if result.get("success"):
                result["character_id"] = self.character_id
                result["managed_by"] = "character_self"
            
            logger.info(f"Character {self.character_id} behavior management result: {result.get('success', False)}")
            return result
            
        except Exception as e:
            logger.error(f"Error managing behavior for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to manage behavior: {str(e)}"
            }
    
    async def create_my_behavior(
        self,
        platform: str,
        behavior_description: str
    ) -> Dict[str, Any]:
        """
        Create a new behavior for myself.
        
        Args:
            platform: Platform for the behavior
            behavior_description: Natural language description of desired behavior
            
        Returns:
            Dictionary containing creation result
        """
        try:
            logger.info(f"Character {self.character_id} creating new behavior for {platform}")
            
            # Create behavior through behavior manager
            result = await self.behavior_manager.create_behavior_plan(
                character_id=self.character_id,
                platform=platform,
                behavior_prompt=behavior_description
            )
            
            # Add character context to result
            if result.get("success"):
                result["created_by"] = "character_self"
                result["character_id"] = self.character_id
            
            logger.info(f"Character {self.character_id} behavior creation result: {result.get('success', False)}")
            return result
            
        except Exception as e:
            logger.error(f"Error creating behavior for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to create behavior: {str(e)}"
            }
    
    # ==================== Performance Monitoring Tools ====================
    
    async def get_my_performance_metrics(self, time_range: str = "7d") -> Dict[str, Any]:
        """
        Get comprehensive performance metrics for myself.
        
        Args:
            time_range: Time range for metrics (1d, 7d, 30d)
            
        Returns:
            Dictionary containing performance metrics
        """
        try:
            logger.info(f"Character {self.character_id} getting performance metrics for {time_range}")
            
            # Get character metrics
            character = await self.character_manager.get_character(self.character_id)
            if not character:
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            base_metrics = getattr(character, 'metrics', {})
            
            # Get social stats for the time range
            social_stats = await self.get_my_social_stats(time_range=time_range)
            
            # Get behavior performance
            behaviors = await self.get_my_behaviors(status="active")
            
            # Compile comprehensive metrics
            performance_metrics = {
                "character_metrics": base_metrics,
                "social_performance": social_stats.get("statistics", {}) if social_stats.get("success") else {},
                "behavior_performance": {
                    "active_behaviors": behaviors.get("statistics", {}).get("active_behaviors", 0) if behaviors.get("success") else 0,
                    "total_behaviors": behaviors.get("statistics", {}).get("total_behaviors", 0) if behaviors.get("success") else 0
                },
                "time_range": time_range,
                "analysis": {
                    "overall_activity": "high" if base_metrics.get("total_messages", 0) > 100 else "low",
                    "social_presence": "active" if social_stats.get("success") and social_stats.get("statistics") else "inactive",
                    "behavior_status": "automated" if behaviors.get("statistics", {}).get("active_behaviors", 0) > 0 else "manual"
                }
            }
            
            result = {
                "success": True,
                "performance_metrics": performance_metrics,
                "generated_at": datetime.now().isoformat()
            }
            
            logger.info(f"Character {self.character_id} retrieved performance metrics successfully")
            return result
            
        except Exception as e:
            logger.error(f"Error getting performance metrics for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get performance metrics: {str(e)}"
            }
    
    # ==================== Memory and Conversation Tools ====================
    
    async def get_my_conversation_history(
        self,
        limit: int = 20,
        user_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Get my recent conversation history.
        
        Args:
            limit: Maximum number of conversations to return
            user_id: Filter by specific user (optional)
            
        Returns:
            Dictionary containing conversation history
        """
        try:
            logger.info(f"Character {self.character_id} accessing conversation history")
            
            if self.db is None:
                return {
                    "success": False,
                    "error": "Database not available"
                }
            
            # Build query filter
            query_filter = {"character_id": self.character_id}
            if user_id:
                query_filter["user_id"] = user_id
            
            # Check if conversations collection exists
            collections = await self.db.list_collection_names()
            if "conversations" not in collections:
                return {
                    "success": True,
                    "conversations": [],
                    "count": 0,
                    "message": "No conversation history available"
                }
            
            # Get conversation history
            cursor = self.db.conversations.find(query_filter).sort("created_at", -1).limit(limit)
            conversations = await cursor.to_list(length=limit)
            
            # Format conversations for response
            formatted_conversations = []
            for conv in conversations:
                formatted_conversations.append({
                    "id": str(conv.get("_id")),
                    "user_id": conv.get("user_id"),
                    "created_at": conv.get("created_at"),
                    "updated_at": conv.get("updated_at"),
                    "message_count": len(conv.get("messages", [])),
                    "last_message": conv.get("messages", [])[-1] if conv.get("messages") else None,
                    "status": conv.get("status", "active")
                })
            
            result = {
                "success": True,
                "conversations": formatted_conversations,
                "count": len(formatted_conversations),
                "filter": {"user_id": user_id} if user_id else {},
                "limit": limit
            }
            
            logger.info(f"Character {self.character_id} retrieved {len(formatted_conversations)} conversations")
            return result
            
        except Exception as e:
            logger.error(f"Error getting conversation history for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get conversation history: {str(e)}"
            }