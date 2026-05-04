#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Goal Management System for dynamic goal setting and tracking.
Allows goals to be changed independently from behavior/character configuration.
"""

import json
import re
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
from enum import Enum
from bson import ObjectId

from utils.logger import get_logger

logger = get_logger(__name__)


class GoalStatus(Enum):
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    STOPPED = "stopped"


class GoalPriority(Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    URGENT = "urgent"


class GoalManager:
    """
    Manages dynamic goals that can be set, updated, and changed independently
    from character behavior configuration.
    """
    
    def __init__(self, db_client, llm_service=None):
        self.db = db_client
        self.goals_collection = db_client.character_goals
        self.goal_metrics_collection = db_client.goal_metrics
        self.llm_service = llm_service
        
    async def set_character_goal(
        self,
        character_id: str,
        goal_type: str,
        goal_description: str,
        priority: str = "medium",
        target_metrics: Dict[str, Any] = None,
        duration_days: Optional[int] = None,
        context: Dict[str, Any] = None,
        allow_multiple: bool = True
    ) -> str:
        """
        Set a new goal for a character.
        
        Args:
            character_id: Character ID
            goal_type: Type of goal (convert_to_bitfoot, damage_control, etc.)
            goal_description: Human-readable description
            priority: Goal priority (low, medium, high, urgent)
            target_metrics: Target metrics to achieve
            duration_days: Optional duration in days
            context: Additional context and instructions
            
        Returns:
            Goal ID
        """
        try:
            # Deactivate any existing goals of the same type (if not allowing multiple)
            await self._deactivate_conflicting_goals(character_id, goal_type, allow_multiple)
            
            goal_data = {
                "character_id": character_id,
                "goal_type": goal_type,
                "goal_description": goal_description,
                "priority": priority,
                "status": GoalStatus.ACTIVE.value,
                "target_metrics": target_metrics or {},
                "context": context or {},
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "started_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(days=duration_days) if duration_days else None,
                "current_metrics": {},
                "progress_score": 0.0,
                "strategic_insights": [],
                "completion_criteria": self._get_default_completion_criteria(goal_type, target_metrics)
            }
            
            result = await self.goals_collection.insert_one(goal_data)
            goal_id = str(result.inserted_id)
            
            logger.info(f"Set new goal for {character_id}: {goal_type} - {goal_description}")
            return goal_id
            
        except Exception as e:
            logger.error(f"Error setting character goal: {e}")
            return None
    
    async def _deactivate_conflicting_goals(self, character_id: str, goal_type: str, allow_multiple: bool = True):
        """Deactivate existing goals that conflict with the new goal."""
        if not allow_multiple:
            # Old behavior: Only one goal of same type
            await self.goals_collection.update_many(
                {
                    "character_id": character_id,
                    "goal_type": goal_type,
                    "status": GoalStatus.ACTIVE.value
                },
                {
                    "$set": {
                        "status": GoalStatus.PAUSED.value,
                        "paused_at": datetime.now(),
                        "pause_reason": "replaced_by_new_goal"
                    }
                }
            )
        # If allow_multiple=True, don't deactivate any goals
    
    def _get_default_completion_criteria(self, goal_type: str, target_metrics: Dict[str, Any]) -> Dict[str, Any]:
        """Get default completion criteria for different goal types."""
        if goal_type == "convert_to_bitfoot":
            return {
                "min_conversions": target_metrics.get("target_conversions", 50),
                "min_click_rate": target_metrics.get("target_click_rate", 0.05),
                "min_engagement_rate": target_metrics.get("target_engagement_rate", 0.03)
            }
        elif goal_type == "damage_control":
            return {
                "sentiment_improvement": target_metrics.get("target_sentiment_change", 0.2),
                "negative_mentions_reduction": target_metrics.get("target_reduction", 0.5),
                "response_coverage": target_metrics.get("target_coverage", 0.8)
            }
        elif goal_type == "brand_awareness":
            return {
                "mention_increase": target_metrics.get("target_mentions", 100),
                "reach_increase": target_metrics.get("target_reach", 10000),
                "hashtag_usage": target_metrics.get("target_hashtag_usage", 200)
            }
        else:
            return target_metrics or {}
    
    async def get_active_goals(self, character_id: str) -> List[Dict[str, Any]]:
        """Get all active goals for a character."""
        try:
            goals = await self.goals_collection.find({
                "character_id": character_id,
                "status": GoalStatus.ACTIVE.value
            }).sort("priority_order", -1).to_list(length=50)
            
            # Add priority ordering
            priority_order = {"urgent": 4, "high": 3, "medium": 2, "low": 1}
            for goal in goals:
                goal["priority_order"] = priority_order.get(goal.get("priority", "medium"), 2)
            
            return sorted(goals, key=lambda x: x["priority_order"], reverse=True)
            
        except Exception as e:
            logger.error(f"Error getting active goals: {e}")
            return []
    
    async def get_current_primary_goal(self, character_id: str) -> Optional[Dict[str, Any]]:
        """Get the highest priority active goal for a character."""
        active_goals = await self.get_active_goals(character_id)
        return active_goals[0] if active_goals else None
    
    async def update_goal_progress(
        self,
        character_id: str,
        goal_type: str,
        new_metrics: Dict[str, Any],
        interaction_context: Dict[str, Any] = None
    ):
        """Update progress on a goal based on new metrics."""
        try:
            goal = await self.goals_collection.find_one({
                "character_id": character_id,
                "goal_type": goal_type,
                "status": GoalStatus.ACTIVE.value
            })
            
            if not goal:
                return False
            
            # Update current metrics
            current_metrics = goal.get("current_metrics", {})
            for metric, value in new_metrics.items():
                if metric in current_metrics:
                    current_metrics[metric] += value
                else:
                    current_metrics[metric] = value
            
            # Calculate progress score
            progress_score = self._calculate_progress_score(
                goal["completion_criteria"], 
                current_metrics
            )
            
            # Store metric update
            metric_update = {
                "character_id": character_id,
                "goal_id": str(goal["_id"]),
                "goal_type": goal_type,
                "metrics_delta": new_metrics,
                "current_metrics": current_metrics.copy(),
                "progress_score": progress_score,
                "timestamp": datetime.now(),
                "context": interaction_context or {}
            }
            
            await self.goal_metrics_collection.insert_one(metric_update)
            
            # Update goal
            await self.goals_collection.update_one(
                {"_id": goal["_id"]},
                {
                    "$set": {
                        "current_metrics": current_metrics,
                        "progress_score": progress_score,
                        "updated_at": datetime.now()
                    }
                }
            )
            
            # Check if goal is completed
            if progress_score >= 1.0:
                await self._complete_goal(goal["_id"])
            
            return True
            
        except Exception as e:
            logger.error(f"Error updating goal progress: {e}")
            return False
    
    def _calculate_progress_score(self, completion_criteria: Dict[str, Any], current_metrics: Dict[str, Any]) -> float:
        """Calculate overall progress score (0.0 to 1.0) based on completion criteria."""
        if not completion_criteria:
            return 0.0
        
        progress_scores = []
        
        for criterion, target_value in completion_criteria.items():
            current_value = current_metrics.get(criterion, 0)
            
            if target_value > 0:
                score = min(current_value / target_value, 1.0)
            else:
                score = 1.0 if current_value >= target_value else 0.0
            
            progress_scores.append(score)
        
        return sum(progress_scores) / len(progress_scores) if progress_scores else 0.0
    
    async def _complete_goal(self, goal_id):
        """Mark a goal as completed."""
        await self.goals_collection.update_one(
            {"_id": goal_id},
            {
                "$set": {
                    "status": GoalStatus.COMPLETED.value,
                    "completed_at": datetime.now()
                }
            }
        )
        
        goal = await self.goals_collection.find_one({"_id": goal_id})
        if goal:
            logger.info(f"Goal completed: {goal['goal_type']} for character {goal['character_id']}")
    
    async def change_character_goal(
        self,
        character_id: str,
        new_goal_type: str,
        new_goal_description: str,
        priority: str = "high",
        target_metrics: Dict[str, Any] = None,
        context: Dict[str, Any] = None
    ) -> str:
        """
        Change character's current goal to a new one.
        Useful for switching between different objectives (e.g., conversion → damage control).
        """
        try:
            # Pause all current active goals
            await self.goals_collection.update_many(
                {
                    "character_id": character_id,
                    "status": GoalStatus.ACTIVE.value
                },
                {
                    "$set": {
                        "status": GoalStatus.PAUSED.value,
                        "paused_at": datetime.now(),
                        "pause_reason": "goal_changed"
                    }
                }
            )
            
            # Set new goal
            new_goal_id = await self.set_character_goal(
                character_id=character_id,
                goal_type=new_goal_type,
                goal_description=new_goal_description,
                priority=priority,
                target_metrics=target_metrics,
                context=context
            )
            
            logger.info(f"Changed goal for {character_id} to: {new_goal_type}")
            return new_goal_id
            
        except Exception as e:
            logger.error(f"Error changing character goal: {e}")
            return None
    
    async def get_goal_context_for_interaction(self, character_id: str) -> Dict[str, Any]:
        """
        Get goal context that should be included in character interactions.
        This is what gets passed to the strategic learning system.
        """
        try:
            primary_goal = await self.get_current_primary_goal(character_id)
            
            if not primary_goal:
                return {
                    "goal_type": "general_engagement",
                    "goal_description": "General social media engagement",
                    "priority": "medium",
                    "context": {}
                }
            
            return {
                "goal_type": primary_goal["goal_type"],
                "goal_description": primary_goal["goal_description"],
                "priority": primary_goal["priority"],
                "context": primary_goal.get("context", {}),
                "target_metrics": primary_goal.get("target_metrics", {}),
                "current_progress": primary_goal.get("progress_score", 0.0)
            }
            
        except Exception as e:
            logger.error(f"Error getting goal context: {e}")
            return {
                "goal_type": "general_engagement",
                "goal_description": "General social media engagement",
                "priority": "medium",
                "context": {}
            }
    
    async def get_goal_specific_instructions(self, character_id: str) -> Dict[str, Any]:
        """
        Get specific instructions for the current goal that can guide behavior.
        """
        try:
            primary_goal = await self.get_current_primary_goal(character_id)
            
            if not primary_goal:
                return {}
            
            goal_type = primary_goal["goal_type"]
            context = primary_goal.get("context", {})
            
            if goal_type == "convert_to_bitfoot":
                return {
                    "content_focus": ["productivity", "efficiency", "business tools"],
                    "call_to_action": "Try Bitfoot",
                    "messaging_style": "enthusiastic and persuasive",
                    "key_features": context.get("key_features", ["productivity", "automation", "collaboration"]),
                    "target_audience": context.get("target_audience", "business professionals")
                }
            
            elif goal_type == "damage_control":
                return {
                    "monitoring_keywords": context.get("negative_keywords", ["bitfoot sucks", "bitfoot problems"]),
                    "response_tone": "empathetic and solution-focused",
                    "escalation_triggers": context.get("escalation_triggers", ["legal threat", "major complaint"]),
                    "response_strategy": "acknowledge, empathize, offer solution",
                    "priority_sentiment": "negative mentions about Bitfoot"
                }
            
            elif goal_type == "brand_awareness":
                return {
                    "hashtag_strategy": context.get("target_hashtags", ["#productivity", "#businesstools"]),
                    "content_themes": ["industry insights", "tips", "thought leadership"],
                    "engagement_focus": "build community and authority",
                    "collaboration_targets": context.get("influencers", [])
                }
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting goal instructions: {e}")
            return {}
    
    # Predefined goal templates for common scenarios
    async def set_conversion_goal(
        self,
        character_id: str,
        product_name: str = "Bitfoot",
        target_conversions: int = 50,
        duration_days: int = 7
    ) -> str:
        """Quick setup for conversion goals."""
        return await self.set_character_goal(
            character_id=character_id,
            goal_type="convert_to_bitfoot",
            goal_description=f"Convert users to {product_name} over {duration_days} days",
            priority="high",
            target_metrics={
                "target_conversions": target_conversions,
                "target_click_rate": 0.05,
                "target_engagement_rate": 0.03
            },
            duration_days=duration_days,
            context={
                "product_name": product_name,
                "key_features": ["productivity", "automation", "collaboration"],
                "target_audience": "business professionals"
            }
        )
    
    async def set_damage_control_goal(
        self,
        character_id: str,
        negative_keywords: List[str],
        duration_days: int = 3
    ) -> str:
        """Quick setup for damage control goals."""
        return await self.set_character_goal(
            character_id=character_id,
            goal_type="damage_control",
            goal_description=f"Address negative sentiment and diffuse criticism",
            priority="urgent",
            target_metrics={
                "target_sentiment_change": 0.3,
                "target_reduction": 0.6,
                "target_coverage": 0.9
            },
            duration_days=duration_days,
            context={
                "negative_keywords": negative_keywords,
                "response_strategy": "acknowledge, empathize, offer solution",
                "escalation_triggers": ["legal threat", "major complaint"]
            }
        )
    
    async def create_goal_plan_with_llm(
        self,
        character_id: str,
        platform: str,
        goal_prompt: str,
        priority: str = "medium"
    ) -> Dict[str, Any]:
        """
        Create a comprehensive goal plan using LLM, similar to behavior creation.
        
        Args:
            character_id: Character ID
            platform: Target platform (twitter, instagram, etc.)
            goal_prompt: User's description of what they want to achieve
            priority: Goal priority level
            
        Returns:
            Dictionary containing the generated goal plan
        """
        if not self.llm_service:
            raise ValueError("LLM service not available for goal generation")
        
        try:
            # Create system prompt for goal generation
            system_prompt = self._get_goal_generation_system_prompt()
            
            # Create enhanced prompt with character context
            enhanced_prompt = await self._create_enhanced_goal_prompt(
                character_id, platform, goal_prompt, priority
            )
            
            logger.info(f"Generating goal plan for character {character_id} on {platform}")
            
            # Generate goal plan with LLM
            response = await self.llm_service.generate_text(
                prompt=enhanced_prompt,
                system_message=system_prompt,
                temperature=0.2,  # Low temperature for structured output
                max_tokens=2000
            )
            
            # Parse and validate the response
            goal_plan = await self._parse_and_validate_goal_response(response, platform)
            
            if goal_plan:
                logger.info(f"Successfully generated goal plan for {character_id}")
                return goal_plan
            else:
                raise ValueError("Failed to generate valid goal plan")
                
        except Exception as e:
            logger.error(f"Error creating goal plan with LLM: {e}")
            raise
    
    def _get_goal_generation_system_prompt(self) -> str:
        """Get the system prompt for LLM goal generation."""
        return """
You are a strategic goal planning system for AI characters on social media platforms.
Parse the user's goal description and create a detailed, structured goal plan with specific targets and strategies.

EXAMPLE INPUT: "Increase brand awareness for our productivity app by 30% over the next month"

EXAMPLE OUTPUT:
{
  "goal_type": "brand_awareness",
  "goal_description": "Increase brand awareness for productivity app by 30% over the next month",
  "platform": "twitter",
  "priority": "high",
  "duration_days": 30,
  "target_metrics": {
    "mention_increase": 200,
    "reach_increase": 15000,
    "hashtag_usage": 300,
    "engagement_rate": 0.05,
    "brand_sentiment": 0.7
  },
  "completion_criteria": {
    "min_mentions": 200,
    "min_reach": 15000,
    "min_engagement_rate": 0.05
  },
  "strategy": {
    "content_themes": ["productivity tips", "app features", "user success stories"],
    "hashtag_strategy": ["#productivity", "#businesstools", "#efficiency"],
    "posting_frequency": "3-4 times per day",
    "engagement_tactics": ["respond to comments", "join relevant conversations", "share user content"],
    "content_mix": {
      "original_posts": 60,
      "replies": 25,
      "retweets": 15
    }
  },
  "success_indicators": [
    "Increased mentions of brand/product name",
    "Growing follower engagement rates", 
    "Positive sentiment in brand mentions",
    "Higher click-through rates on content"
  ],
  "risk_factors": [
    "Over-promotion leading to unfollows",
    "Inconsistent messaging",
    "Low engagement on posts"
  ],
  "milestones": [
    {
      "day": 7,
      "target": "50 new mentions, 3000 reach increase",
      "checkpoint": "Review content performance and adjust strategy"
    },
    {
      "day": 14,
      "target": "100 new mentions, 7500 reach increase", 
      "checkpoint": "Analyze hashtag effectiveness and optimize"
    },
    {
      "day": 21,
      "target": "150 new mentions, 11000 reach increase",
      "checkpoint": "Evaluate engagement quality and refine approach"
    },
    {
      "day": 30,
      "target": "200+ new mentions, 15000+ reach increase",
      "checkpoint": "Final assessment and goal completion"
    }
  ],
  "context": {
    "product_focus": "productivity app",
    "target_audience": "business professionals and entrepreneurs",
    "key_messages": ["save time", "increase efficiency", "streamline workflows"],
    "competitive_advantage": "AI-powered automation features"
  }
}

GOAL TYPES:
- brand_awareness: Building recognition and visibility
- conversion: Driving specific actions (sign-ups, purchases, downloads)
- engagement: Increasing interactions and community building
- damage_control: Managing negative sentiment or crisis
- thought_leadership: Establishing expertise and authority
- product_launch: Introducing new features or products
- community_building: Growing and nurturing follower base

Create a comprehensive, actionable goal plan that includes specific metrics, strategies, and milestones.
Ensure all target metrics are realistic and measurable for the specified timeframe.
"""
    
    async def _create_enhanced_goal_prompt(
        self,
        character_id: str,
        platform: str,
        goal_prompt: str,
        priority: str
    ) -> str:
        """Create enhanced prompt with character context."""
        
        # Get character context from database
        character_context = await self._get_character_context(character_id)
        
        context_info = ""
        if character_context:
            if 'personality' in character_context:
                context_info += f"\nCharacter personality traits:\n{json.dumps(character_context['personality'], indent=2)}"
            
            if 'bio' in character_context and character_context['bio'].get('interests'):
                context_info += f"\nCharacter interests:\n{json.dumps(character_context['bio']['interests'], indent=2)}"
            
            if 'core_values' in character_context:
                context_info += f"\nCharacter core values:\n{json.dumps(character_context['core_values'], indent=2)}"
        
        enhanced_prompt = f"""
Create a comprehensive goal plan for character: {character_id}
Platform: {platform}
Priority Level: {priority}
{context_info}

Goal Description: {goal_prompt}

Create a detailed and structured goal plan following the requested JSON format.
The plan should align with the character's personality and values while achieving the specified objective.
Include specific, measurable targets and a clear strategy for success on {platform}.
"""
        
        return enhanced_prompt
    
    async def _get_character_context(self, character_id: str) -> Optional[Dict[str, Any]]:
        """Get character context from database."""
        try:
            # Query by character_id first, then fallback to ObjectId if needed
            character = await self.db.characters.find_one({"character_id": character_id})
            
            if not character and len(character_id) == 24:
                try:
                    from bson import ObjectId
                    character = await self.db.characters.find_one({"_id": ObjectId(character_id)})
                except:
                    pass
            
            if not character:
                logger.warning(f"Character not found for context: {character_id}")
                return None
            
            return {
                "personality": character.get("personality", {}),
                "bio": character.get("bio", {}),
                "core_values": character.get("core_values", [])
            }
            
        except Exception as e:
            logger.error(f"Error getting character context: {e}")
            return None
    
    async def _parse_and_validate_goal_response(self, response: str, platform: str) -> Optional[Dict[str, Any]]:
        """Parse and validate LLM response for goal generation."""
        try:
            # Clean response - remove markdown formatting
            response = re.sub(r'```json', '', response)
            response = re.sub(r'```', '', response)
            response = response.strip()
            
            # Extract JSON from response
            match = re.search(r'({[\s\S]*})', response)
            if match:
                response = match.group(1)
            
            # Parse JSON
            goal_plan = json.loads(response)
            
            # Validate required fields
            required_fields = [
                'goal_type', 'goal_description', 'target_metrics', 
                'completion_criteria', 'strategy'
            ]
            
            for field in required_fields:
                if field not in goal_plan:
                    logger.error(f"Missing required field in goal plan: {field}")
                    return None
            
            # Validate goal type
            valid_goal_types = [
                'brand_awareness', 'conversion', 'engagement', 'damage_control',
                'thought_leadership', 'product_launch', 'community_building',
                'convert_to_bitfoot'  # Legacy support
            ]
            
            if goal_plan['goal_type'] not in valid_goal_types:
                logger.warning(f"Unknown goal type: {goal_plan['goal_type']}, using 'engagement'")
                goal_plan['goal_type'] = 'engagement'
            
            # Ensure platform matches
            goal_plan['platform'] = platform
            
            # Add creation timestamp
            goal_plan['created_at'] = datetime.now().isoformat()
            
            return goal_plan
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON response: {e}")
            logger.error(f"Response content: {response}")
            return None
        except Exception as e:
            logger.error(f"Error validating goal response: {e}")
            return None
    
    async def create_goal_from_llm_plan(
        self,
        character_id: str,
        platform: str,
        goal_prompt: str,
        priority: str = "medium"
    ) -> str:
        """
        Create a goal using LLM-generated plan and store it in database.
        
        Returns:
            Goal ID if successful, None if failed
        """
        try:
            # Generate goal plan with LLM
            goal_plan = await self.create_goal_plan_with_llm(
                character_id=character_id,
                platform=platform,
                goal_prompt=goal_prompt,
                priority=priority
            )
            
            if not goal_plan:
                raise ValueError("Failed to generate goal plan")
            
            # Extract data from LLM-generated plan
            goal_data = {
                "character_id": character_id,
                "goal_type": goal_plan['goal_type'],
                "goal_description": goal_plan['goal_description'],
                "platform": platform,
                "priority": priority,
                "status": GoalStatus.ACTIVE.value,
                "target_metrics": goal_plan.get('target_metrics', {}),
                "completion_criteria": goal_plan.get('completion_criteria', {}),
                "strategy": goal_plan.get('strategy', {}),
                "context": goal_plan.get('context', {}),
                "milestones": goal_plan.get('milestones', []),
                "success_indicators": goal_plan.get('success_indicators', []),
                "risk_factors": goal_plan.get('risk_factors', []),
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "started_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(days=goal_plan.get('duration_days', 30)),
                "current_metrics": {},
                "progress_score": 0.0,
                "strategic_insights": [],
                "llm_generated": True,
                "original_prompt": goal_prompt
            }
            
            # Deactivate conflicting goals
            await self._deactivate_conflicting_goals(character_id, goal_plan['goal_type'])
            
            # Insert goal
            result = await self.goals_collection.insert_one(goal_data)
            goal_id = str(result.inserted_id)
            
            logger.info(f"Created LLM-generated goal {goal_id} for character {character_id}")
            return goal_id
            
        except Exception as e:
            logger.error(f"Error creating goal from LLM plan: {e}")
            return None
    
    async def create_goal_from_plan(self, goal_plan: Dict[str, Any]) -> str:
        """
        Create a goal from a pre-generated plan.
        
        Args:
            goal_plan: Complete goal plan dictionary
            
        Returns:
            Goal ID if successful, None if failed
        """
        try:
            # Extract required fields
            character_id = goal_plan.get('character_id')
            if not character_id:
                raise ValueError("character_id is required in goal plan")
                
            # Create goal data
            goal_data = {
                "character_id": character_id,
                "goal_type": goal_plan['goal_type'],
                "goal_description": goal_plan['goal_description'],
                "platform": goal_plan.get('platform', 'twitter'),
                "priority": goal_plan.get('priority', 'medium'),
                "status": GoalStatus.ACTIVE.value,
                "target_metrics": goal_plan.get('target_metrics', {}),
                "completion_criteria": goal_plan.get('completion_criteria', {}),
                "strategy": goal_plan.get('strategy', {}),
                "context": goal_plan.get('context', {}),
                "milestones": goal_plan.get('milestones', []),
                "success_indicators": goal_plan.get('success_indicators', []),
                "risk_factors": goal_plan.get('risk_factors', []),
                "created_at": datetime.now(),
                "updated_at": datetime.now(),
                "started_at": datetime.now(),
                "expires_at": datetime.now() + timedelta(days=goal_plan.get('duration_days', 30)),
                "current_metrics": {},
                "progress_score": 0.0,
                "strategic_insights": [],
                "llm_generated": goal_plan.get('llm_generated', True)
            }
            
            # Deactivate conflicting goals (check allow_multiple from plan)
            allow_multiple = goal_plan.get('allow_multiple', True)
            await self._deactivate_conflicting_goals(character_id, goal_plan['goal_type'], allow_multiple)
            
            # Insert goal
            result = await self.goals_collection.insert_one(goal_data)
            goal_id = str(result.inserted_id)
            
            logger.info(f"Created goal {goal_id} from plan for character {character_id}")
            return goal_id
            
        except Exception as e:
            logger.error(f"Error creating goal from plan: {e}")
            return None
    
    async def change_character_goal_with_plan(
        self,
        character_id: str,
        goal_plan: Dict[str, Any]
    ) -> str:
        """
        Change character's current goal using a pre-generated plan.
        
        Args:
            character_id: Character ID
            goal_plan: Complete goal plan dictionary
            
        Returns:
            New goal ID if successful, None if failed
        """
        try:
            # First, expire all current active goals
            await self.goals_collection.update_many(
                {
                    "character_id": character_id,
                    "status": GoalStatus.ACTIVE.value
                },
                {
                    "$set": {
                        "status": GoalStatus.EXPIRED.value,
                        "ended_at": datetime.now(),
                        "updated_at": datetime.now(),
                        "end_reason": "Replaced with new goal"
                    }
                }
            )
            
            # Add character_id to the plan if not present
            goal_plan['character_id'] = character_id
            
            # Create the new goal
            new_goal_id = await self.create_goal_from_plan(goal_plan)
            
            if new_goal_id:
                logger.info(f"Successfully changed goal for character {character_id} to new goal {new_goal_id}")
                return new_goal_id
            else:
                # If failed to create new goal, reactivate the previous one
                await self.goals_collection.update_one(
                    {
                        "character_id": character_id,
                        "status": GoalStatus.EXPIRED.value,
                        "end_reason": "Replaced with new goal"
                    },
                    {
                        "$set": {
                            "status": GoalStatus.ACTIVE.value,
                            "ended_at": None,
                            "end_reason": None,
                            "updated_at": datetime.now()
                        }
                    }
                )
                return None
                
        except Exception as e:
            logger.error(f"Error changing goal with plan: {e}")
            return None
    
    async def pause_goal(self, character_id: str, goal_id: Optional[str] = None) -> bool:
        """
        Pause a specific goal or all active goals for a character.
        
        Args:
            character_id: Character ID
            goal_id: Specific goal ID to pause (optional, if None pauses all active goals)
            
        Returns:
            Boolean indicating success
        """
        try:
            if goal_id:
                # Pause specific goal
                result = await self.goals_collection.update_one(
                    {
                        "_id": ObjectId(goal_id) if len(goal_id) == 24 else goal_id,
                        "character_id": character_id,
                        "status": GoalStatus.ACTIVE.value
                    },
                    {
                        "$set": {
                            "status": GoalStatus.PAUSED.value,
                            "paused_at": datetime.now(),
                            "pause_reason": "manually_paused"
                        }
                    }
                )
                success = result.modified_count > 0
                if success:
                    logger.info(f"Paused goal {goal_id} for character {character_id}")
                else:
                    logger.warning(f"Goal {goal_id} not found or already paused")
                return success
            else:
                # Pause all active goals
                result = await self.goals_collection.update_many(
                    {
                        "character_id": character_id,
                        "status": GoalStatus.ACTIVE.value
                    },
                    {
                        "$set": {
                            "status": GoalStatus.PAUSED.value,
                            "paused_at": datetime.now(),
                            "pause_reason": "all_goals_paused"
                        }
                    }
                )
                logger.info(f"Paused {result.modified_count} goals for character {character_id}")
                return result.modified_count > 0
                
        except Exception as e:
            logger.error(f"Error pausing goal: {e}")
            return False
    
    async def resume_goal(self, character_id: str, goal_id: Optional[str] = None) -> bool:
        """
        Resume a specific paused goal or all paused goals for a character.
        
        Args:
            character_id: Character ID
            goal_id: Specific goal ID to resume (optional, if None resumes all paused goals)
            
        Returns:
            Boolean indicating success
        """
        try:
            if goal_id:
                # Resume specific goal
                result = await self.goals_collection.update_one(
                    {
                        "_id": ObjectId(goal_id) if len(goal_id) == 24 else goal_id,
                        "character_id": character_id,
                        "status": GoalStatus.PAUSED.value
                    },
                    {
                        "$set": {
                            "status": GoalStatus.ACTIVE.value,
                            "resumed_at": datetime.now()
                        },
                        "$unset": {
                            "paused_at": "",
                            "pause_reason": ""
                        }
                    }
                )
                success = result.modified_count > 0
                if success:
                    logger.info(f"Resumed goal {goal_id} for character {character_id}")
                else:
                    logger.warning(f"Goal {goal_id} not found or not paused")
                return success
            else:
                # Resume all paused goals
                result = await self.goals_collection.update_many(
                    {
                        "character_id": character_id,
                        "status": GoalStatus.PAUSED.value
                    },
                    {
                        "$set": {
                            "status": GoalStatus.ACTIVE.value,
                            "resumed_at": datetime.now()
                        },
                        "$unset": {
                            "paused_at": "",
                            "pause_reason": ""
                        }
                    }
                )
                logger.info(f"Resumed {result.modified_count} goals for character {character_id}")
                return result.modified_count > 0
                
        except Exception as e:
            logger.error(f"Error resuming goal: {e}")
            return False
    
    async def stop_goal(self, character_id: str, goal_id: Optional[str] = None, reason: str = "manually_stopped") -> bool:
        """
        Stop a specific goal or all active goals for a character permanently.
        
        Args:
            character_id: Character ID
            goal_id: Specific goal ID to stop (optional, if None stops all active goals)
            reason: Reason for stopping
            
        Returns:
            Boolean indicating success
        """
        try:
            if goal_id:
                # Stop specific goal
                result = await self.goals_collection.update_one(
                    {
                        "_id": ObjectId(goal_id) if len(goal_id) == 24 else goal_id,
                        "character_id": character_id,
                        "status": {"$in": [GoalStatus.ACTIVE.value, GoalStatus.PAUSED.value]}
                    },
                    {
                        "$set": {
                            "status": GoalStatus.STOPPED.value,
                            "stopped_at": datetime.now(),
                            "stop_reason": reason
                        }
                    }
                )
                success = result.modified_count > 0
                if success:
                    logger.info(f"Stopped goal {goal_id} for character {character_id}, reason: {reason}")
                else:
                    logger.warning(f"Goal {goal_id} not found or already stopped")
                return success
            else:
                # Stop all active/paused goals
                result = await self.goals_collection.update_many(
                    {
                        "character_id": character_id,
                        "status": {"$in": [GoalStatus.ACTIVE.value, GoalStatus.PAUSED.value]}
                    },
                    {
                        "$set": {
                            "status": GoalStatus.STOPPED.value,
                            "stopped_at": datetime.now(),
                            "stop_reason": reason
                        }
                    }
                )
                logger.info(f"Stopped {result.modified_count} goals for character {character_id}, reason: {reason}")
                return result.modified_count > 0
                
        except Exception as e:
            logger.error(f"Error stopping goal: {e}")
            return False
    
    async def get_goal_by_id(self, character_id: str, goal_id: str) -> Optional[Dict[str, Any]]:
        """
        Get a specific goal by ID.
        
        Args:
            character_id: Character ID
            goal_id: Goal ID
            
        Returns:
            Goal dictionary or None if not found
        """
        try:
            goal = await self.goals_collection.find_one({
                "_id": ObjectId(goal_id) if len(goal_id) == 24 else goal_id,
                "character_id": character_id
            })
            return goal
        except Exception as e:
            logger.error(f"Error getting goal by ID: {e}")
            return None