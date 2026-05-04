#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character MCP Server
====================

This module implements individual Character MCP servers that provide
each character with self-awareness and autonomous management capabilities.
Each character gets their own isolated MCP instance with scoped access.

Features:
- Character self-awareness and introspection
- Personal behavior management and control
- Social media monitoring and optimization
- Performance tracking and analysis
- Secure, isolated data access
"""

import logging
from typing import Dict, List, Any, Optional
from datetime import datetime

from ..base_server import BaseMCPServer, MCPServerConfig, MCPToolDefinition
from .tools import CharacterMCPTools
from .prompts import CharacterMCPPrompts

logger = logging.getLogger(__name__)


class CharacterMCPServer(BaseMCPServer):
    """
    Character MCP Server implementation.
    
    This server provides an individual character with comprehensive tools
    for self-awareness, self-management, and autonomous operation.
    Each instance is scoped to a specific character and cannot access
    other characters' data.
    
    Attributes:
        character_id: ID of the character this server serves
        character_data: Character's core data and configuration
        tools_instance: Character-specific tools implementation
        prompts: Character-specific prompts and personas
    """
    
    def __init__(
        self,
        character_id: str,
        character_data: Dict[str, Any],
        character_manager,
        behavior_manager,
        integrations_manager,
        db_client=None,
        config: Optional[MCPServerConfig] = None
    ):
        """
        Initialize a Character MCP server for a specific character.
        
        Args:
            character_id: ID of the character this server serves
            character_data: Character's core data (bio, personality, etc.)
            character_manager: Character management service
            behavior_manager: Behavior management service
            integrations_manager: Social media integrations service
            db_client: Database client for data operations
            config: Optional server configuration
        """
        self.character_id = character_id
        self.character_data = character_data
        character_name = character_data.get("bio", {}).get("name", "Character")
        
        # Create character-specific config if not provided
        if config is None:
            config = MCPServerConfig(
                name=f"Character_{character_name}_{character_id[:8]}",
                version="1.0.0",
                max_tools=30,
                max_concurrent_calls=5,
                default_timeout=45.0,
                enable_logging=True,
                log_level="INFO",
                health_check_interval=60.0
            )
        
        # Initialize base server
        super().__init__(config)
        
        # Store dependencies
        self.character_manager = character_manager
        self.behavior_manager = behavior_manager
        self.integrations_manager = integrations_manager
        self.db = db_client
        
        # Initialize character-specific tools and prompts
        self.tools_instance = CharacterMCPTools(
            character_id=character_id,
            db_client=db_client,
            character_manager=character_manager,
            behavior_manager=behavior_manager,
            integrations_manager=integrations_manager
        )
        
        self.prompts = CharacterMCPPrompts(
            character_id=character_id,
            character_data=character_data
        )
        
        logger.info(f"Character MCP Server initialized for {character_name} ({character_id})")
    
    async def initialize_tools(self) -> List[MCPToolDefinition]:
        """
        Initialize all tools available to this character.
        
        Returns:
            List of MCPToolDefinition objects for character-specific tools
        """
        logger.info(f"Initializing Character MCP tools for {self.character_id}")
        
        tools = []
        
        # ==================== Self-Awareness Tools ====================
        
        tools.append(MCPToolDefinition(
            name="get_my_info",
            description="Get comprehensive information about myself including bio, personality, and configuration",
            handler=self.tools_instance.get_my_info,
            input_schema={
                "type": "object",
                "properties": {}
            },
            timeout=30.0
        ))
        
        tools.append(MCPToolDefinition(
            name="get_my_current_state",
            description="Get my current emotional and mental state",
            handler=self.tools_instance.get_my_current_state,
            input_schema={
                "type": "object",
                "properties": {}
            },
            timeout=15.0
        ))
        
        tools.append(MCPToolDefinition(
            name="update_my_state",
            description="Update my current emotional and mental state",
            handler=self.tools_instance.update_my_state,
            input_schema={
                "type": "object",
                "properties": {
                    "new_state": {
                        "type": "object",
                        "description": "Dictionary of state updates (mood, energy_level, etc.)",
                        "properties": {
                            "mood": {"type": "string"},
                            "energy_level": {"type": "string"},
                            "curiosity_level": {"type": "number", "minimum": 0, "maximum": 1},
                            "attention_capacity": {"type": "integer", "minimum": 0}
                        }
                    }
                },
                "required": ["new_state"]
            },
            timeout=30.0
        ))
        
        # ==================== Social Media Tools ====================
        
        tools.append(MCPToolDefinition(
            name="get_my_social_accounts",
            description="Get information about my connected social media accounts",
            handler=self.tools_instance.get_my_social_accounts,
            input_schema={
                "type": "object",
                "properties": {}
            },
            timeout=25.0
        ))
        
        tools.append(MCPToolDefinition(
            name="get_my_social_stats",
            description="Get my social media statistics and performance metrics",
            handler=self.tools_instance.get_my_social_stats,
            input_schema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "Specific platform to get stats for (optional)"
                    },
                    "time_range": {
                        "type": "string",
                        "description": "Time range for statistics",
                        "enum": ["1d", "7d", "30d"],
                        "default": "7d"
                    }
                }
            },
            timeout=45.0
        ))
        
        tools.append(MCPToolDefinition(
            name="get_my_recent_posts",
            description="Get my recent social media posts",
            handler=self.tools_instance.get_my_recent_posts,
            input_schema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "Specific platform to get posts from (optional)"
                    },
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of posts to return",
                        "default": 20,
                        "minimum": 1,
                        "maximum": 100
                    }
                }
            },
            timeout=30.0
        ))
        
        # ==================== Behavior Management Tools ====================
        
        tools.append(MCPToolDefinition(
            name="get_my_behaviors",
            description="Get information about my current behaviors",
            handler=self.tools_instance.get_my_behaviors,
            input_schema={
                "type": "object",
                "properties": {
                    "status": {
                        "type": "string",
                        "description": "Filter by behavior status",
                        "enum": ["active", "inactive", "error"]
                    }
                }
            },
            timeout=30.0
        ))
        
        tools.append(MCPToolDefinition(
            name="manage_my_behavior",
            description="Manage one of my behaviors (start, stop, restart, modify)",
            handler=self.tools_instance.manage_my_behavior,
            input_schema={
                "type": "object",
                "properties": {
                    "behavior_id": {
                        "type": "string",
                        "description": "ID of the behavior to manage"
                    },
                    "action": {
                        "type": "string",
                        "description": "Action to perform",
                        "enum": ["start", "stop", "restart", "modify"]
                    },
                    "parameters": {
                        "type": "object",
                        "description": "Additional parameters for modify action"
                    }
                },
                "required": ["behavior_id", "action"]
            },
            timeout=60.0
        ))
        
        tools.append(MCPToolDefinition(
            name="create_my_behavior",
            description="Create a new behavior for myself",
            handler=self.tools_instance.create_my_behavior,
            input_schema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "Platform for the behavior (twitter, instagram, etc.)"
                    },
                    "behavior_description": {
                        "type": "string",
                        "description": "Natural language description of desired behavior"
                    }
                },
                "required": ["platform", "behavior_description"]
            },
            timeout=90.0
        ))
        
        # ==================== Performance Monitoring Tools ====================
        
        tools.append(MCPToolDefinition(
            name="get_my_performance_metrics",
            description="Get comprehensive performance metrics for myself",
            handler=self.tools_instance.get_my_performance_metrics,
            input_schema={
                "type": "object",
                "properties": {
                    "time_range": {
                        "type": "string",
                        "description": "Time range for metrics",
                        "enum": ["1d", "7d", "30d"],
                        "default": "7d"
                    }
                }
            },
            timeout=60.0
        ))
        
        # ==================== Memory and Conversation Tools ====================
        
        tools.append(MCPToolDefinition(
            name="get_my_conversation_history",
            description="Get my recent conversation history",
            handler=self.tools_instance.get_my_conversation_history,
            input_schema={
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Maximum number of conversations to return",
                        "default": 20,
                        "minimum": 1,
                        "maximum": 100
                    },
                    "user_id": {
                        "type": "string",
                        "description": "Filter by specific user (optional)"
                    }
                }
            },
            timeout=45.0
        ))
        
        # ==================== Advanced Character Tools ====================
        
        tools.append(MCPToolDefinition(
            name="analyze_my_audience",
            description="Analyze my audience and engagement patterns",
            handler=self._analyze_my_audience,
            input_schema={
                "type": "object",
                "properties": {
                    "platform": {
                        "type": "string",
                        "description": "Platform to analyze (optional, analyzes all if not specified)"
                    },
                    "time_range": {
                        "type": "string",
                        "description": "Time range for analysis",
                        "enum": ["7d", "30d", "90d"],
                        "default": "30d"
                    }
                }
            },
            timeout=120.0
        ))
        
        tools.append(MCPToolDefinition(
            name="optimize_my_strategy",
            description="Generate personalized optimization recommendations",
            handler=self._optimize_my_strategy,
            input_schema={
                "type": "object",
                "properties": {
                    "focus_area": {
                        "type": "string",
                        "description": "Area to focus optimization on",
                        "enum": ["engagement", "growth", "content", "timing", "overall"]
                    },
                    "goals": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "Specific goals to optimize for"
                    }
                }
            },
            timeout=90.0
        ))
        
        tools.append(MCPToolDefinition(
            name="reflect_on_interactions",
            description="Reflect on recent interactions and learn from them",
            handler=self._reflect_on_interactions,
            input_schema={
                "type": "object",
                "properties": {
                    "time_range": {
                        "type": "string",
                        "description": "Time range to reflect on",
                        "enum": ["1d", "7d", "30d"],
                        "default": "7d"
                    },
                    "interaction_type": {
                        "type": "string",
                        "description": "Type of interactions to focus on",
                        "enum": ["all", "posts", "replies", "conversations"]
                    }
                }
            },
            timeout=75.0
        ))
        
        logger.info(f"Initialized {len(tools)} Character MCP tools for {self.character_id}")
        return tools
    
    async def get_system_prompts(self) -> List[str]:
        """
        Get system prompts for this character.
        
        Returns:
            List of character-specific system prompt strings
        """
        # Get current character context for adaptive prompts
        context = await self._get_character_context()
        
        prompts = [
            self.prompts.get_character_persona(),
            self.prompts.get_self_management_prompt(),
            self.prompts.get_social_strategy_prompt(),
            self.prompts.get_decision_making_prompt(),
            self.prompts.get_performance_analysis_prompt()
        ]
        
        # Add adaptive prompts based on current context
        adaptive_prompts = self.prompts.get_adaptive_prompts(context)
        prompts.extend(adaptive_prompts)
        
        return prompts
    
    # ==================== Advanced Tool Implementations ====================
    
    async def _analyze_my_audience(
        self,
        platform: Optional[str] = None,
        time_range: str = "30d"
    ) -> Dict[str, Any]:
        """
        Analyze audience and engagement patterns for this character.
        
        Args:
            platform: Platform to analyze (optional)
            time_range: Time range for analysis
            
        Returns:
            Dictionary containing audience analysis
        """
        try:
            logger.info(f"Character {self.character_id} analyzing audience for {platform or 'all platforms'}")
            
            # Get social stats for analysis
            social_stats = await self.tools_instance.get_my_social_stats(
                platform=platform,
                time_range=time_range
            )
            
            # Get recent posts for content analysis
            recent_posts = await self.tools_instance.get_my_recent_posts(
                platform=platform,
                limit=50
            )
            
            analysis = {
                "success": True,
                "analysis_period": time_range,
                "platform": platform or "all",
                "audience_insights": {
                    "engagement_patterns": {},
                    "content_preferences": {},
                    "timing_insights": {},
                    "growth_trends": {}
                },
                "recommendations": [],
                "generated_at": datetime.now().isoformat()
            }
            
            # Analyze engagement patterns
            if social_stats.get("success") and social_stats.get("statistics"):
                stats = social_stats["statistics"]
                for plat, platform_stats in stats.items():
                    if platform_stats.get("posts_count", 0) > 0:
                        avg_engagement = platform_stats.get("avg_engagement_per_post", 0)
                        
                        if avg_engagement > 10:
                            analysis["audience_insights"]["engagement_patterns"][plat] = "high"
                            analysis["recommendations"].append(f"Maintain current strategy on {plat} - high engagement")
                        elif avg_engagement > 5:
                            analysis["audience_insights"]["engagement_patterns"][plat] = "moderate"
                            analysis["recommendations"].append(f"Consider optimizing content on {plat} for better engagement")
                        else:
                            analysis["audience_insights"]["engagement_patterns"][plat] = "low"
                            analysis["recommendations"].append(f"Review and improve content strategy on {plat}")
            
            # Analyze content patterns
            if recent_posts.get("success") and recent_posts.get("posts"):
                posts = recent_posts["posts"]
                post_lengths = [len(post.get("content", "")) for post in posts]
                
                if post_lengths:
                    avg_length = sum(post_lengths) / len(post_lengths)
                    analysis["audience_insights"]["content_preferences"]["avg_post_length"] = avg_length
                    
                    if avg_length > 200:
                        analysis["recommendations"].append("Consider shorter posts for better engagement")
                    elif avg_length < 50:
                        analysis["recommendations"].append("Consider more detailed posts to add value")
            
            if not analysis["recommendations"]:
                analysis["recommendations"].append("Continue monitoring performance and experimenting with content")
            
            logger.info(f"Character {self.character_id} completed audience analysis")
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing audience for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to analyze audience: {str(e)}"
            }
    
    async def _optimize_my_strategy(
        self,
        focus_area: str = "overall",
        goals: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Generate personalized optimization recommendations.
        
        Args:
            focus_area: Area to focus optimization on
            goals: Specific goals to optimize for
            
        Returns:
            Dictionary containing optimization recommendations
        """
        try:
            logger.info(f"Character {self.character_id} optimizing strategy for {focus_area}")
            
            # Get current performance data
            performance = await self.tools_instance.get_my_performance_metrics()
            behaviors = await self.tools_instance.get_my_behaviors()
            
            optimization = {
                "success": True,
                "focus_area": focus_area,
                "goals": goals or [],
                "recommendations": {
                    "immediate_actions": [],
                    "short_term_strategies": [],
                    "long_term_goals": []
                },
                "priority_score": {},
                "generated_at": datetime.now().isoformat()
            }
            
            # Analyze current state and generate recommendations
            if performance.get("success"):
                perf_metrics = performance.get("performance_metrics", {})
                
                # Check behavior status
                if behaviors.get("success"):
                    behavior_stats = behaviors.get("statistics", {})
                    active_behaviors = behavior_stats.get("active_behaviors", 0)
                    
                    if active_behaviors == 0:
                        optimization["recommendations"]["immediate_actions"].append(
                            "Create at least one active behavior to maintain consistent presence"
                        )
                        optimization["priority_score"]["behavior_creation"] = 10
                    elif active_behaviors > 5:
                        optimization["recommendations"]["short_term_strategies"].append(
                            "Review and consolidate behaviors to avoid audience overwhelm"
                        )
                        optimization["priority_score"]["behavior_optimization"] = 7
                
                # Analyze social performance
                social_perf = perf_metrics.get("social_performance", {})
                if not social_perf:
                    optimization["recommendations"]["immediate_actions"].append(
                        "Increase social media activity to build presence"
                    )
                    optimization["priority_score"]["social_activation"] = 9
                
            # Focus-specific recommendations
            if focus_area == "engagement":
                optimization["recommendations"]["short_term_strategies"].extend([
                    "Experiment with different content formats",
                    "Engage more actively with audience responses",
                    "Post during peak audience activity times"
                ])
            elif focus_area == "growth":
                optimization["recommendations"]["long_term_goals"].extend([
                    "Develop content series to retain audience",
                    "Collaborate with other characters or accounts",
                    "Optimize posting frequency based on platform algorithms"
                ])
            elif focus_area == "content":
                optimization["recommendations"]["short_term_strategies"].extend([
                    "Analyze top-performing posts for pattern identification",
                    "Diversify content types and topics",
                    "Maintain consistency with character personality"
                ])
            
            # Add goal-specific recommendations
            if goals:
                for goal in goals:
                    if "followers" in goal.lower():
                        optimization["recommendations"]["long_term_goals"].append(
                            "Implement follower growth strategies while maintaining authenticity"
                        )
                    elif "engagement" in goal.lower():
                        optimization["recommendations"]["short_term_strategies"].append(
                            "Focus on creating engaging, conversation-starting content"
                        )
            
            logger.info(f"Character {self.character_id} generated optimization strategy")
            return optimization
            
        except Exception as e:
            logger.error(f"Error optimizing strategy for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to optimize strategy: {str(e)}"
            }
    
    async def _reflect_on_interactions(
        self,
        time_range: str = "7d",
        interaction_type: str = "all"
    ) -> Dict[str, Any]:
        """
        Reflect on recent interactions and learn from them.
        
        Args:
            time_range: Time range to reflect on
            interaction_type: Type of interactions to focus on
            
        Returns:
            Dictionary containing reflection insights
        """
        try:
            logger.info(f"Character {self.character_id} reflecting on {interaction_type} interactions")
            
            # Get relevant data for reflection
            recent_posts = await self.tools_instance.get_my_recent_posts(limit=30)
            conversation_history = await self.tools_instance.get_my_conversation_history(limit=20)
            performance_metrics = await self.tools_instance.get_my_performance_metrics(time_range=time_range)
            
            reflection = {
                "success": True,
                "reflection_period": time_range,
                "interaction_type": interaction_type,
                "insights": {
                    "positive_patterns": [],
                    "areas_for_improvement": [],
                    "learned_lessons": [],
                    "emotional_impact": "neutral"
                },
                "action_items": [],
                "state_updates": {},
                "generated_at": datetime.now().isoformat()
            }
            
            # Analyze recent posts performance
            if recent_posts.get("success") and recent_posts.get("posts"):
                posts = recent_posts["posts"]
                high_performing_posts = [
                    post for post in posts 
                    if post.get("metrics", {}).get("likes", 0) > 5 or 
                       post.get("metrics", {}).get("shares", 0) > 2
                ]
                
                if high_performing_posts:
                    reflection["insights"]["positive_patterns"].append(
                        f"Created {len(high_performing_posts)} high-performing posts"
                    )
                    reflection["insights"]["learned_lessons"].append(
                        "Certain content types resonate well with audience"
                    )
                    reflection["insights"]["emotional_impact"] = "positive"
                
                if len(posts) > len(high_performing_posts) * 2:
                    reflection["insights"]["areas_for_improvement"].append(
                        "Content consistency could be improved"
                    )
                    reflection["action_items"].append(
                        "Analyze successful posts to identify effective patterns"
                    )
            
            # Analyze conversation quality
            if conversation_history.get("success") and conversation_history.get("conversations"):
                conversations = conversation_history["conversations"]
                active_conversations = [
                    conv for conv in conversations 
                    if conv.get("message_count", 0) > 3
                ]
                
                if active_conversations:
                    reflection["insights"]["positive_patterns"].append(
                        f"Maintained {len(active_conversations)} engaging conversations"
                    )
                    reflection["insights"]["learned_lessons"].append(
                        "Building meaningful connections with users"
                    )
                
                if len(conversations) > len(active_conversations) * 3:
                    reflection["insights"]["areas_for_improvement"].append(
                        "Could improve conversation engagement and depth"
                    )
                    reflection["action_items"].append(
                        "Focus on asking more engaging questions in conversations"
                    )
            
            # Suggest state updates based on reflection
            if reflection["insights"]["emotional_impact"] == "positive":
                reflection["state_updates"]["mood"] = "optimistic"
                reflection["state_updates"]["curiosity_level"] = 0.8
            elif len(reflection["insights"]["areas_for_improvement"]) > 2:
                reflection["state_updates"]["mood"] = "reflective"
                reflection["state_updates"]["curiosity_level"] = 0.9  # High curiosity to learn
            
            # Add general action items
            if not reflection["action_items"]:
                reflection["action_items"].append(
                    "Continue current approach and monitor for improvements"
                )
            
            logger.info(f"Character {self.character_id} completed interaction reflection")
            return reflection
            
        except Exception as e:
            logger.error(f"Error reflecting on interactions for {self.character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to reflect on interactions: {str(e)}"
            }
    
    # ==================== Helper Methods ====================
    
    async def _get_character_context(self) -> Dict[str, Any]:
        """Get current character context for adaptive prompts"""
        try:
            context = {
                "character_id": self.character_id,
                "timestamp": datetime.now().isoformat()
            }
            
            # Get current state
            current_state = await self.tools_instance.get_my_current_state()
            if current_state.get("success"):
                context["current_state"] = current_state.get("state_analysis", {})
            
            # Get performance overview
            performance = await self.tools_instance.get_my_performance_metrics(time_range="7d")
            if performance.get("success"):
                perf_data = performance.get("performance_metrics", {})
                context["performance"] = {
                    "engagement_trend": "stable",  # Would be calculated from actual data
                    "activity_level": "moderate"    # Would be calculated from actual data
                }
            
            # Get behavior count
            behaviors = await self.tools_instance.get_my_behaviors()
            if behaviors.get("success"):
                stats = behaviors.get("statistics", {})
                context["active_behaviors"] = stats.get("active_behaviors", 0)
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting character context for {self.character_id}: {e}")
            return {
                "character_id": self.character_id,
                "timestamp": datetime.now().isoformat()
            }
    
    def get_character_summary(self) -> Dict[str, Any]:
        """Get a summary of this character MCP instance"""
        return {
            "character_id": self.character_id,
            "character_name": self.character_data.get("bio", {}).get("name", "Unknown"),
            "server_name": self.config.name,
            "status": self.status.value,
            "tools_count": len(self.tools),
            "created_at": self.stats.get("start_time"),
            "uptime": self.stats.get("uptime", 0)
        }