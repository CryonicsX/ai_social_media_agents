#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character Behavior Manager - Controls autonomous character behaviors across platforms.

This module manages scheduled and autonomous behaviors for AI characters on social media platforms.
It handles behavior planning, execution, validation, and monitoring with improved error handling,
performance optimization, and code organization.
"""

import asyncio
import json
from datetime import datetime
from typing import Dict, List, Any, Optional
import re
import uuid
import random
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum

from modules.character.character_manager import CharacterManager
from modules.llm.llm_service import LLMService
from utils.logger import get_logger
from utils.tweet_prompt_tools import avoid_phrases, random_sampling_params

logger = get_logger(__name__)

# ==================== Configuration ====================

@dataclass
class BehaviorConfig:
    """Configuration settings for behavior management."""
    
    # Performance settings
    max_active_behaviors: int = 1000
    max_concurrent_actions: int = 3
    action_timeout: float = 120.0  # Increased to 2 minutes
    
    # Rate limiting
    min_generation_interval: float = 2.0
    
    # Retry configuration
    max_retries: int = 3
    base_delay: float = 1.0
    max_delay: float = 30.0
    
    # Database settings
    batch_size: int = 10
    batch_update_delay: float = 5.0
    
    # Processing limits
    max_tweets_to_process: int = 5
    max_search_results: int = 20
    
    # WebSocket settings
    websocket_timeout: float = 5.0
    
    # Memory management
    memory_cleanup_threshold: int = 900  # Clean up when 90% full

# ==================== Exceptions ====================

class BehaviorManagerError(Exception):
    """Base exception for Behavior Manager errors."""
    pass

class BehaviorManagerInitError(BehaviorManagerError):
    """Behavior Manager initialization error."""
    pass

class BehaviorValidationError(BehaviorManagerError):
    """Behavior plan validation error."""
    pass

class BehaviorExecutionError(BehaviorManagerError):
    """Behavior execution error."""
    pass

# ==================== Enums and Data Classes ====================

class ActionType(Enum):
    """Supported action types."""
    POST = "post"
    CHECK_TIMELINE = "check_timeline"
    CHECK_MENTIONS = "check_mentions"
    SEARCH = "search"
    RESEARCH = "research"
    LIKE = "like"
    REPLY = "reply"
    SHARE = "share"

@dataclass
class ValidationRule:
    """Validation rule for behavior parameters."""
    field: str
    required: bool = False
    data_type: type = str
    min_value: Optional[int] = None
    max_value: Optional[int] = None
    allowed_values: Optional[List[Any]] = None

@dataclass
class BehaviorState:
    """Track state of an active behavior."""
    behavior_id: str
    character_id: str
    platform: str
    status: str = "inactive"
    last_run: Dict[str, str] = field(default_factory=dict)
    error_count: Dict[str, int] = field(default_factory=dict)
    created_at: str = field(default_factory=lambda: datetime.now().isoformat())
    updated_at: str = field(default_factory=lambda: datetime.now().isoformat())

# ==================== Behavior Validator ====================

class BehaviorValidator:
    """Validates behavior plans and parameters."""
    
    PLATFORM_RULES = {
        "twitter": {
            "max_length": 280,
            "supported_actions": [
                ActionType.POST, ActionType.CHECK_TIMELINE, ActionType.CHECK_MENTIONS,
                ActionType.SEARCH, ActionType.RESEARCH, ActionType.LIKE, 
                ActionType.REPLY, ActionType.SHARE
            ]
        },
        "instagram": {
            "max_length": 2200,
            "supported_actions": [ActionType.POST, ActionType.LIKE, ActionType.REPLY]
        }
    }
    
    ACTION_VALIDATION_RULES = {
        ActionType.POST: [
            ValidationRule("content_strategy", required=False, data_type=str),
            ValidationRule("max_length", required=True, data_type=int, min_value=1, max_value=5000),
            ValidationRule("include_hashtags", required=False, data_type=bool)
        ],
        ActionType.CHECK_TIMELINE: [
            ValidationRule("count", required=False, data_type=int, min_value=1, max_value=100),
            ValidationRule("interaction_settings", required=False, data_type=dict),
            ValidationRule("max_tweets_to_process", required=False, data_type=int, min_value=1, max_value=50)
        ],
        ActionType.SEARCH: [
            ValidationRule("count", required=False, data_type=int, min_value=1, max_value=100),
            ValidationRule("product", required=False, data_type=str, allowed_values=["Top", "Latest", "Photos", "Videos"]),
            ValidationRule("search_focus", required=False, data_type=str),
            ValidationRule("generate_query", required=False, data_type=bool),
            ValidationRule("query", required=False, data_type=str)
        ],
        ActionType.RESEARCH: [
            ValidationRule("topic", required=False, data_type=str),
            ValidationRule("topics", required=False, data_type=list),
            ValidationRule("topic_focus", required=False, data_type=str),
            ValidationRule("starting_query", required=False, data_type=str)
        ]
    }
    
    @classmethod
    def validate_behavior_plan(cls, plan: Dict[str, Any], platform: str) -> Dict[str, Any]:
        """
        Validate a complete behavior plan.
        
        Args:
            plan: Behavior plan dictionary
            platform: Target platform
            
        Returns:
            Validation result with errors and warnings
        """
        errors = []
        warnings = []
        
        # Check platform support
        if platform not in cls.PLATFORM_RULES:
            errors.append(f"Unsupported platform: {platform}")
            return {"valid": False, "errors": errors, "warnings": warnings}
        
        platform_rules = cls.PLATFORM_RULES[platform]
        
        # Validate required structure
        if "actions" not in plan:
            errors.append("Missing 'actions' field in behavior plan")
        
        if "global_settings" not in plan:
            warnings.append("Missing 'global_settings' - using defaults")
        
        # Validate global settings
        global_settings = plan.get("global_settings", {})
        if "max_length" in global_settings:
            max_length = global_settings["max_length"]
            if not isinstance(max_length, int) or max_length > platform_rules["max_length"]:
                warnings.append(f"max_length {max_length} exceeds platform limit {platform_rules['max_length']}")
        
        # Validate actions
        actions = plan.get("actions", [])
        if not actions:
            errors.append("No actions defined in behavior plan")
        
        for i, action in enumerate(actions):
            action_errors = cls._validate_action(action, platform_rules, i)
            errors.extend(action_errors)
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    @classmethod
    def _validate_action(cls, action: Dict[str, Any], platform_rules: Dict[str, Any], index: int) -> List[str]:
        """Validate a single action."""
        errors = []
        
        # Check required fields
        if "type" not in action:
            errors.append(f"Action {index}: Missing 'type' field")
            return errors
        
        if "interval_minutes" not in action:
            errors.append(f"Action {index}: Missing 'interval_minutes' field")
        
        # Validate action type
        try:
            action_type = ActionType(action["type"])
        except ValueError:
            errors.append(f"Action {index}: Unknown action type '{action['type']}'")
            return errors
        
        # Check platform support
        if action_type not in platform_rules["supported_actions"]:
            errors.append(f"Action {index}: '{action_type.value}' not supported on this platform")
        
        # Validate interval
        interval = action.get("interval_minutes")
        if not isinstance(interval, int) or interval < 1:
            errors.append(f"Action {index}: interval_minutes must be a positive integer")
        
        # Validate parameters
        parameters = action.get("parameters", {})
        if action_type in cls.ACTION_VALIDATION_RULES:
            for rule in cls.ACTION_VALIDATION_RULES[action_type]:
                param_errors = cls._validate_parameter(parameters, rule, f"Action {index}")
                errors.extend(param_errors)
        
        return errors
    
    @classmethod
    def _validate_parameter(cls, parameters: Dict[str, Any], rule: ValidationRule, context: str) -> List[str]:
        """Validate a single parameter against a rule."""
        errors = []
        value = parameters.get(rule.field)
        
        # Check required
        if rule.required and value is None:
            errors.append(f"{context}: Required parameter '{rule.field}' is missing")
            return errors
        
        if value is None:
            return errors  # Optional parameter not provided
        
        # Check data type
        if not isinstance(value, rule.data_type):
            errors.append(f"{context}: Parameter '{rule.field}' must be of type {rule.data_type.__name__}")
            return errors
        
        # Check value constraints
        if rule.min_value is not None and isinstance(value, (int, float)) and value < rule.min_value:
            errors.append(f"{context}: Parameter '{rule.field}' must be >= {rule.min_value}")
        
        if rule.max_value is not None and isinstance(value, (int, float)) and value > rule.max_value:
            errors.append(f"{context}: Parameter '{rule.field}' must be <= {rule.max_value}")
        
        if rule.allowed_values is not None and value not in rule.allowed_values:
            errors.append(f"{context}: Parameter '{rule.field}' must be one of {rule.allowed_values}")
        
        return errors

# ==================== Main BehaviorManager Class ====================

class BehaviorManager:
    """
    Manages autonomous character behaviors across social media platforms.
    
    This class orchestrates the creation, execution, and monitoring of behavior plans
    that define how AI characters interact autonomously on social media.
    """
    
    def __init__(
        self,
        character_manager: CharacterManager,
        llm_service: LLMService,
        db_client=None,
        config: Optional[BehaviorConfig] = None
    ):
        """
        Initialize the BehaviorManager.
        
        Args:
            character_manager: Manager for character operations
            llm_service: Service for LLM text generation
            db_client: Database client for persistence
            config: Configuration settings
        """
        try:
            self.character_manager = character_manager
            self.llm_service = llm_service
            self.db = db_client
            self.config = config or BehaviorConfig()
            
            # Get WebSocket manager singleton
            from api.websocket import get_websocket_manager
            self.websocket_manager = get_websocket_manager()
            
            # State management
            self.active_behaviors: Dict[str, BehaviorState] = {}
            self.tasks: Dict[str, asyncio.Task] = {}
            
            # Database update batching
            self._pending_db_updates = defaultdict(dict)
            self._batch_update_lock = asyncio.Lock()
            self._batch_update_task: Optional[asyncio.Task] = None
            
            # Validation
            self.validator = BehaviorValidator()
            
            # Rate limiting
            self._action_semaphore = asyncio.Semaphore(self.config.max_concurrent_actions)
            
            logger.info("BehaviorManager successfully initialized")
            
        except Exception as e:
            logger.error(f"BehaviorManager initialization failed: {str(e)}")
            raise BehaviorManagerInitError(f"Initialization failed: {str(e)}")
    
    # ==================== Lifecycle Management ====================
    
    async def initialize(self):
        """Load active behaviors from database."""
        if self.db is None:
            logger.warning("No database configured, skipping behavior loading")
            return
        
        try:
            # Load only active behaviors with limit
            behaviors = await self.db.behaviors.find(
                {"status": "active"}
            ).limit(self.config.max_active_behaviors).to_list(length=None)
            
            for behavior_doc in behaviors:
                behavior_id = behavior_doc.get("_id")
                if not behavior_id:
                    continue
                
                # Create state object
                state = BehaviorState(
                    behavior_id=behavior_id,
                    character_id=behavior_doc.get("character_id", ""),
                    platform=behavior_doc.get("platform", ""),
                    status="active",
                    last_run=behavior_doc.get("last_run", {})
                )
                
                self.active_behaviors[behavior_id] = state
                
                # Start the behavior
                plan = behavior_doc.get("plan")
                if plan:
                    await self._start_behavior_tasks(behavior_id, plan)
            
            logger.info(f"Loaded {len(behaviors)} active behaviors from database")
            
        except Exception as e:
            logger.error(f"Error loading behaviors from database: {e}")
    
    def cleanup(self):
        """Cleanup resources and cancel all running tasks."""
        logger.info("Cleaning up BehaviorManager resources")
        
        # Cancel all running tasks
        for task_id, task in list(self.tasks.items()):
            if not task.done():
                task.cancel()
                logger.debug(f"Cancelled task: {task_id}")
        
        # Clear pending database updates
        self._pending_db_updates.clear()
        
        # Cancel batch update task if running
        if self._batch_update_task is not None and not self._batch_update_task.done():
            self._batch_update_task.cancel()
            logger.info("Cancelled batch update task")
    
    # ==================== Behavior Plan Creation ====================
    
    async def create_behavior_plan(
        self, 
        character_id: str, 
        platform: str, 
        behavior_prompt: str
    ) -> Dict[str, Any]:
        """
        Create a structured behavior plan from a user prompt using LLM.
        
        Args:
            character_id: Character ID
            platform: Social media platform
            behavior_prompt: Natural language description of desired behavior
            
        Returns:
            Result dictionary with behavior plan or error
        """
        try:
            # Get character details
            character = await self.character_manager.get_character(character_id)
            if not character:
                return {"success": False, "error": "Character not found"}
            
            # Generate behavior plan using LLM
            behavior_plan = await self._generate_behavior_plan_with_llm(
                character, platform, behavior_prompt
            )
            
            if not behavior_plan.get("success"):
                return behavior_plan
            
            # Validate the plan
            plan = behavior_plan["plan"]
            validation_result = self.validator.validate_behavior_plan(plan, platform)
            
            if not validation_result["valid"]:
                return {
                    "success": False,
                    "error": f"Validation failed: {'; '.join(validation_result['errors'])}",
                    "validation_details": validation_result
                }
            
            # Log warnings if any
            if validation_result["warnings"]:
                logger.warning(f"Behavior plan warnings: {validation_result['warnings']}")
            
            # Create behavior ID
            behavior_id = str(uuid.uuid4())
            
            # Prepare behavior document
            behavior_doc = {
                "_id": behavior_id,
                "character_id": character_id,
                "platform": platform,
                "plan": plan,
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "last_run": {},
                "status": "inactive",
                "name": f"{platform} behavior {behavior_id[:8]}",
                "owner_id": getattr(character, "owner_id", None) or character.get("owner_id")
            }
            
            # Save to database
            if self.db is not None:
                await self.db.behaviors.insert_one(behavior_doc)
                logger.info(f"Behavior plan saved to database with ID: {behavior_id}")
            
            # Create state object
            state = BehaviorState(
                behavior_id=behavior_id,
                character_id=character_id,
                platform=platform,
                status="inactive"
            )
            
            # Add to active behaviors (with memory management)
            await self._add_to_active_behaviors(behavior_id, state)
            
            # Broadcast creation event
            await self._broadcast_event(
                f"character_{character_id}",
                "behavior_created",
                {
                    "behavior_id": behavior_id,
                    "platform": platform,
                    "plan": plan,
                    "status": "inactive"
                }
            )
            
            return {
                "success": True,
                "behavior_id": behavior_id,
                "plan": plan,
                "status": "inactive"
            }
            
        except Exception as e:
            logger.error(f"Unexpected error creating behavior plan: {e}")
            return {
                "success": False,
                "error": f"Failed to create behavior plan: {str(e)}"
            }
    
    # ==================== Behavior Control ====================
    
    async def start_behavior(self, behavior_id: str) -> Dict[str, Any]:
        """
        Start executing a behavior plan.
        
        Args:
            behavior_id: Behavior ID to start
            
        Returns:
            Result dictionary with status
        """
        try:
            # Get behavior from database if not in memory
            behavior_doc = await self._get_behavior_document(behavior_id)
            if not behavior_doc:
                return {"success": False, "error": "Behavior not found"}
            
            # Check if already active
            if behavior_id in self.active_behaviors and self.active_behaviors[behavior_id].status == "active":
                return {"success": True, "behavior_id": behavior_id, "status": "already_active"}
            
            # Create or update state
            state = self.active_behaviors.get(behavior_id) or BehaviorState(
                behavior_id=behavior_id,
                character_id=behavior_doc["character_id"],
                platform=behavior_doc["platform"]
            )
            
            state.status = "active"
            state.updated_at = datetime.now().isoformat()
            
            self.active_behaviors[behavior_id] = state
            
            # Start behavior tasks
            await self._start_behavior_tasks(behavior_id, behavior_doc["plan"])
            
            # Update database
            if self.db is not None:
                await self.db.behaviors.update_one(
                    {"_id": behavior_id},
                    {"$set": {"status": "active", "updated_at": state.updated_at}}
                )
            
            # Broadcast event
            await self._broadcast_event(
                f"character_{state.character_id}",
                "behavior_started",
                {
                    "behavior_id": behavior_id,
                    "platform": state.platform,
                    "status": "active"
                }
            )
            
            return {"success": True, "behavior_id": behavior_id, "status": "active"}
            
        except Exception as e:
            logger.error(f"Error starting behavior {behavior_id}: {e}")
            return {"success": False, "error": f"Failed to start behavior: {str(e)}"}
    
    async def stop_behavior(self, behavior_id: str) -> Dict[str, Any]:
        """
        Stop a running behavior plan.
        
        Args:
            behavior_id: Behavior ID to stop
            
        Returns:
            Result dictionary with status
        """
        try:
            # Get behavior state
            if behavior_id not in self.active_behaviors:
                behavior_doc = await self._get_behavior_document(behavior_id)
                if not behavior_doc:
                    return {"success": False, "error": "Behavior not found"}
                
                # Create state from document
                state = BehaviorState(
                    behavior_id=behavior_id,
                    character_id=behavior_doc["character_id"],
                    platform=behavior_doc["platform"],
                    status=behavior_doc.get("status", "inactive")
                )
                self.active_behaviors[behavior_id] = state
            else:
                state = self.active_behaviors[behavior_id]
            
            # Cancel all related tasks
            cancelled_count = 0
            for task_id in list(self.tasks.keys()):
                if task_id.startswith(behavior_id):
                    task = self.tasks.pop(task_id)
                    if not task.done():
                        task.cancel()
                        cancelled_count += 1
            
            # Update state
            state.status = "inactive"
            state.updated_at = datetime.now().isoformat()
            
            # Update database
            if self.db is not None:
                await self.db.behaviors.update_one(
                    {"_id": behavior_id},
                    {"$set": {"status": "inactive", "updated_at": state.updated_at}}
                )
            
            # Broadcast event
            await self._broadcast_event(
                f"character_{state.character_id}",
                "behavior_stopped",
                {
                    "behavior_id": behavior_id,
                    "status": "inactive",
                    "tasks_cancelled": cancelled_count
                }
            )
            
            return {"success": True, "behavior_id": behavior_id, "status": "inactive"}
            
        except Exception as e:
            logger.error(f"Error stopping behavior {behavior_id}: {e}")
            return {"success": False, "error": f"Failed to stop behavior: {str(e)}"}
    
    async def delete_behavior(self, behavior_id: str) -> Dict[str, Any]:
        """
        Delete a behavior plan.
        
        Args:
            behavior_id: Behavior ID to delete
            
        Returns:
            Result dictionary with status
        """
        try:
            # Stop the behavior first if active
            if behavior_id in self.active_behaviors and self.active_behaviors[behavior_id].status == "active":
                await self.stop_behavior(behavior_id)
            
            # Get character ID for event broadcasting
            character_id = None
            if behavior_id in self.active_behaviors:
                character_id = self.active_behaviors[behavior_id].character_id
            else:
                behavior_doc = await self._get_behavior_document(behavior_id)
                if behavior_doc is not None:
                    character_id = behavior_doc.get("character_id")
            
            # Remove from memory
            self.active_behaviors.pop(behavior_id, None)
            
            # Delete from database
            if self.db is not None:
                result = await self.db.behaviors.delete_one({"_id": behavior_id})
                if result.deleted_count == 0:
                    return {"success": False, "error": "Behavior not found in database"}
            
            # Broadcast event
            if character_id:
                await self._broadcast_event(
                    f"character_{character_id}",
                    "behavior_deleted",
                    {"behavior_id": behavior_id}
                )
            
            return {"success": True, "behavior_id": behavior_id}
            
        except Exception as e:
            logger.error(f"Error deleting behavior {behavior_id}: {e}")
            return {"success": False, "error": f"Failed to delete behavior: {str(e)}"}
    
    # ==================== Behavior Queries ====================
    
    async def get_behavior(self, behavior_id: str) -> Dict[str, Any]:
        """Get a behavior plan by ID."""
        try:
            # Check memory first
            if behavior_id in self.active_behaviors:
                behavior_doc = await self._get_behavior_document(behavior_id)
                if behavior_doc is not None:
                    return {"success": True, "behavior": behavior_doc}
            
            # Check database
            if self.db is not None:
                behavior_doc = await self.db.behaviors.find_one({"_id": behavior_id})
                if behavior_doc is not None:
                    return {"success": True, "behavior": behavior_doc}
            
            return {"success": False, "error": "Behavior not found"}
            
        except Exception as e:
            logger.error(f"Error getting behavior {behavior_id}: {e}")
            return {"success": False, "error": f"Failed to get behavior: {str(e)}"}
    
    async def list_behaviors(self, character_id: str) -> Dict[str, Any]:
        """List all behaviors for a character."""
        try:
            behaviors = []
            
            if self.db is not None:
                cursor = self.db.behaviors.find(
                    {"character_id": character_id}
                ).sort("updated_at", -1).limit(100)
                
                async for behavior_doc in cursor:
                    behaviors.append(behavior_doc)
            
            return {"success": True, "behaviors": behaviors}
            
        except Exception as e:
            logger.error(f"Error listing behaviors for character {character_id}: {e}")
            return {"success": False, "error": f"Failed to list behaviors: {str(e)}"}
    
    async def update_behavior(self, behavior_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update a behavior plan using LLM or direct updates.
        
        Args:
            behavior_id: Behavior ID to update
            updates: Dictionary of updates to apply
            
        Returns:
            Result dictionary with updated behavior
        """
        try:
            # Get behavior document
            behavior_doc = await self._get_behavior_document(behavior_id)
            if not behavior_doc:
                return {"success": False, "error": "Behavior not found"}
            
            character_id = behavior_doc["character_id"]
            platform = behavior_doc["platform"]
            
            # Stop behavior if active
            was_active = behavior_doc.get("status") == "active"
            if was_active:
                await self.stop_behavior(behavior_id)
            
            # Handle LLM-based plan update
            if "behavior_prompt" in updates:
                character = await self.character_manager.get_character(character_id)
                if not character:
                    return {"success": False, "error": "Character not found"}
                
                # Generate new plan
                new_plan_result = await self._generate_behavior_plan_with_llm(
                    character, platform, updates["behavior_prompt"]
                )
                
                if not new_plan_result.get("success"):
                    return new_plan_result
                
                behavior_doc["plan"] = new_plan_result["plan"]
            
            # Apply direct updates
            if "name" in updates:
                behavior_doc["name"] = updates["name"]
            
            if "plan" in updates and "behavior_prompt" not in updates:
                behavior_doc["plan"] = updates["plan"]
            
            behavior_doc["updated_at"] = datetime.now().isoformat()
            
            # Update database
            if self.db is not None:
                await self.db.behaviors.update_one(
                    {"_id": behavior_id},
                    {"$set": {
                        "plan": behavior_doc["plan"],
                        "name": behavior_doc.get("name"),
                        "updated_at": behavior_doc["updated_at"]
                    }}
                )
            
            # Update state if in memory
            if behavior_id in self.active_behaviors:
                self.active_behaviors[behavior_id].updated_at = behavior_doc["updated_at"]
            
            # Restart if was active
            if was_active:
                await self.start_behavior(behavior_id)
            
            # Broadcast update event
            await self._broadcast_event(
                f"character_{character_id}",
                "behavior_updated",
                {
                    "behavior_id": behavior_id,
                    "updates": updates,
                    "new_plan": behavior_doc["plan"]
                }
            )
            
            return {
                "success": True,
                "behavior_id": behavior_id,
                "plan": behavior_doc["plan"],
                "status": behavior_doc.get("status", "inactive")
            }
            
        except Exception as e:
            logger.error(f"Error updating behavior {behavior_id}: {e}")
            return {"success": False, "error": f"Failed to update behavior: {str(e)}"}
    
    async def get_behaviors_for_user(self, user_id: str) -> List[Dict[str, Any]]:
        """
        Get all behavior plans for all characters owned by a user.
        
        Args:
            user_id: User ID
            
        Returns:
            List of behavior documents
        """
        try:
            if self.db is None:
                return []
            
            # Get all character IDs for user
            character_ids = []
            async for char in self.db.characters.find({"owner_id": user_id}, {"_id": 1}):
                character_ids.append(str(char.get("_id")))
            
            if not character_ids:
                return []
            
            # Get behaviors for all characters
            behaviors = []
            cursor = self.db.behaviors.find(
                {"character_id": {"$in": character_ids}}
            ).sort("updated_at", -1)
            
            async for behavior in cursor:
                behaviors.append(behavior)
            
            return behaviors
            
        except Exception as e:
            logger.error(f"Error getting behaviors for user {user_id}: {e}")
            return []
    
    # ==================== Private Helper Methods ====================
    
    async def _generate_behavior_plan_with_llm(
        self,
        character: Any,
        platform: str,
        behavior_prompt: str
    ) -> Dict[str, Any]:
        """Generate behavior plan using LLM."""
        system_prompt = """
You are a behavior planning system for an AI character on social media.
Create a detailed behavior plan JSON from the user's description.

IMPORTANT: Your response must contain ONLY valid JSON. No markdown, no explanations, no extra text.

The behavior plan must include:
1. platform: the social media platform
2. global_settings: overall behavior configuration
3. actions: list of scheduled actions with intervals and parameters

Example structure:
{
  "platform": "twitter",
  "global_settings": {
    "activity_level": "high",
    "tone": "friendly",
    "topic_focus": ["AI", "technology"],
    "max_length": 280,
    "auto_research": true,
    "research_probability": 0.3
  },
  "actions": [
    {
      "type": "post",
      "interval_minutes": 30,
      "parameters": {
        "content_strategy": "Share insights about AI",
        "max_length": 280
      }
    }
  ]
}
"""
        
        prompt = f"""
Character: {getattr(character, 'name', 'Unknown')}
Platform: {platform}
Behavior Description: {behavior_prompt}

Create a comprehensive behavior plan following the exact JSON structure.
"""
        
        try:
            # Generate with LLM
            response = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_prompt,
                temperature=0.2,
                max_tokens=4000
            )
            
            # Parse JSON safely
            plan = self._safe_parse_json(response)
            
            if not isinstance(plan, dict) or "actions" not in plan:
                return {
                    "success": False,
                    "error": "Invalid behavior plan format from LLM"
                }
            
            # Ensure platform is set
            if "platform" not in plan:
                plan["platform"] = platform
            
            # Apply global settings to actions
            self._apply_global_settings_to_actions(plan)
            
            return {"success": True, "plan": plan}
            
        except json.JSONDecodeError as e:
            logger.error(f"JSON parsing error: {e}")
            return {
                "success": False,
                "error": f"Failed to parse behavior plan: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Error generating behavior plan: {e}")
            return {
                "success": False,
                "error": f"Failed to generate behavior plan: {str(e)}"
            }
    
    def _safe_parse_json(self, text: str) -> Any:
        """
        Safely parse JSON from LLM response.
        
        Args:
            text: Raw text containing JSON
            
        Returns:
            Parsed JSON object
            
        Raises:
            json.JSONDecodeError: If JSON is invalid
        """
        # Remove common markdown formatting
        text = re.sub(r'```json\s*', '', text)
        text = re.sub(r'```\s*', '', text)
        
        # Find JSON boundaries
        start = text.find('{')
        end = text.rfind('}')
        
        if start == -1 or end == -1 or end <= start:
            raise json.JSONDecodeError("No valid JSON structure found", text, 0)
        
        json_str = text[start:end + 1]
        
        # Remove trailing commas (common LLM error)
        json_str = re.sub(r',(\s*[}\]])', r'\1', json_str)
        
        # Parse JSON
        return json.loads(json_str)
    
    def _apply_global_settings_to_actions(self, behavior_plan: Dict[str, Any]):
        """Apply global settings to actions where appropriate."""
        global_settings = behavior_plan.get("global_settings", {})
        if not global_settings:
            return
        
        # Settings that should cascade to actions
        cascade_settings = ["max_length", "tone", "emoji_usage", "formality_level"]
        
        for action in behavior_plan.get("actions", []):
            if "parameters" not in action:
                action["parameters"] = {}
            
            # Apply cascading settings if not already present
            for setting in cascade_settings:
                if setting in global_settings and setting not in action["parameters"]:
                    action["parameters"][setting] = global_settings[setting]
    
    async def _start_behavior_tasks(self, behavior_id: str, plan: Dict[str, Any]):
        """Start tasks for all actions in a behavior plan."""
        state = self.active_behaviors.get(behavior_id)
        if not state:
            logger.error(f"No state found for behavior {behavior_id}")
            return
        
        for action in plan.get("actions", []):
            action_type = action.get("type")
            interval_minutes = action.get("interval_minutes", 60)
            parameters = action.get("parameters", {})
            
            task_id = f"{behavior_id}_{action_type}"
            
            # Cancel existing task if any
            if task_id in self.tasks and not self.tasks[task_id].done():
                self.tasks[task_id].cancel()
            
            # Create new task
            self.tasks[task_id] = asyncio.create_task(
                self._run_periodic_action(
                    behavior_id,
                    state.character_id,
                    state.platform,
                    action_type,
                    interval_minutes,
                    parameters
                )
            )
            
            logger.info(f"Started task {task_id} with {interval_minutes} minute interval")
    
    async def _run_periodic_action(
        self,
        behavior_id: str,
        character_id: str,
        platform: str,
        action_type: str,
        interval_minutes: int,
        parameters: Dict[str, Any]
    ):
        """
        Run a periodic action with error handling and backoff.
        
        Args:
            behavior_id: Behavior ID
            character_id: Character ID
            platform: Platform name
            action_type: Type of action to execute
            interval_minutes: Interval between executions
            parameters: Action parameters
        """
        interval_seconds = interval_minutes * 60
        consecutive_errors = 0
        max_consecutive_errors = 3
        
        try:
            while True:
                try:
                    # Check if behavior is still active
                    state = self.active_behaviors.get(behavior_id)
                    if not state or state.status != "active":
                        logger.info(f"Behavior {behavior_id} is no longer active, stopping task")
                        break
                    
                    # Execute action with timeout
                    async with self._action_semaphore:
                        result = await asyncio.wait_for(
                            self._execute_action(character_id, platform, action_type, parameters),
                            timeout=self.config.action_timeout
                        )
                    
                    # Reset error counter on success
                    if result.get("success"):
                        consecutive_errors = 0
                        state.error_count[action_type] = 0
                    else:
                        consecutive_errors += 1
                        state.error_count[action_type] = state.error_count.get(action_type, 0) + 1
                    
                    # Update last run time
                    state.last_run[action_type] = datetime.now().isoformat()
                    
                    # Queue database update
                    self._queue_db_update(behavior_id, action_type, state.last_run[action_type])
                    
                    # Broadcast execution event
                    await self._broadcast_event(
                        f"character_{character_id}",
                        "action_executed",
                        {
                            "behavior_id": behavior_id,
                            "action_type": action_type,
                            "result": result,
                            "timestamp": datetime.now().isoformat()
                        }
                    )
                    
                except asyncio.TimeoutError:
                    logger.error(f"Action {action_type} timed out for behavior {behavior_id}")
                    consecutive_errors += 1
                    
                    # Update state error count
                    if behavior_id in self.active_behaviors:
                        state.error_count[action_type] = state.error_count.get(action_type, 0) + 1
                    
                    # Broadcast timeout event
                    await self._broadcast_event(
                        f"character_{character_id}",
                        "action_timeout",
                        {
                            "behavior_id": behavior_id,
                            "action_type": action_type,
                            "timeout": self.config.action_timeout,
                            "timestamp": datetime.now().isoformat()
                        }
                    )
                    
                except Exception as e:
                    logger.error(f"Error in action {action_type} for behavior {behavior_id}: {e}")
                    consecutive_errors += 1
                    
                    # Update state error count
                    if behavior_id in self.active_behaviors:
                        state.error_count[action_type] = state.error_count.get(action_type, 0) + 1
                    
                    # Broadcast error event
                    await self._broadcast_event(
                        f"character_{character_id}",
                        "action_error",
                        {
                            "behavior_id": behavior_id,
                            "action_type": action_type,
                            "error": str(e),
                            "timestamp": datetime.now().isoformat()
                        }
                    )
                
                # Check if too many errors
                if consecutive_errors >= max_consecutive_errors:
                    logger.error(
                        f"Stopping behavior {behavior_id} action {action_type} "
                        f"due to {consecutive_errors} consecutive errors"
                    )
                    break
                
                # Calculate sleep time with moderate backoff on errors
                if consecutive_errors > 0:
                    # More conservative backoff: 1.5x, 2x, 3x max
                    backoff_factor = min(1 + (consecutive_errors * 0.5), 3)
                    sleep_time = interval_seconds * backoff_factor
                    logger.info(f"Using backoff factor {backoff_factor} for {action_type} after {consecutive_errors} errors")
                else:
                    sleep_time = interval_seconds
                
                # Wait for next execution
                await asyncio.sleep(sleep_time)
                
        except asyncio.CancelledError:
            logger.info(f"Task for behavior {behavior_id}, action {action_type} was cancelled")
        except Exception as e:
            logger.error(f"Fatal error in periodic action {action_type} for behavior {behavior_id}: {e}")
    
    async def _execute_action(
        self,
        character_id: str,
        platform: str,
        action_type: str,
        parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute a specific social media action.
        
        This method prepares the context and delegates to the character manager's
        process_social_action method.
        
        Args:
            character_id: Character ID
            platform: Platform name
            action_type: Type of action
            parameters: Action parameters
            
        Returns:
            Execution result
        """
        try:
            # Get character
            character = await self.character_manager.get_character(character_id)
            if not character:
                return {"success": False, "error": "Character not found"}
            
            # Build context
            context = {
                "behavior_driven": True,
                "autonomous": True,
                "scheduled": True
            }
            
            # Add behavior settings to context
            behavior_settings = await self._get_character_behavior_settings(
                character_id, platform, action_type
            )
            if behavior_settings:
                context["behavior_settings"] = behavior_settings
            
            # Handle specific action types
            if action_type == "post":
                return await self._execute_post_action(
                    character_id, platform, parameters, context
                )
            
            elif action_type in ["check_timeline", "check_mentions", "search"]:
                return await self._execute_feed_action(
                    character_id, platform, action_type, parameters, context
                )
            
            elif action_type == "research":
                return await self._execute_research_action(
                    character_id, platform, parameters, context
                )
            
            else:
                # Default action execution
                # Filter parameters to avoid conflicts
                filtered_params = {k: v for k, v in parameters.items() if k != "context"}
                
                return await asyncio.wait_for(
                    self.character_manager.process_social_action(
                        character_id=character_id,
                        platform=platform,
                        action=action_type,
                        context=context,
                        **filtered_params
                    ),
                    timeout=60.0  # 1 minute for other actions
                )
                
        except Exception as e:
            logger.error(f"Error executing action {action_type}: {e}")
            return {"success": False, "error": f"Action execution failed: {str(e)}"}
    
    async def _execute_post_action(
        self,
        character_id: str,
        platform: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute a post action with content generation."""
        try:
            # Get recent posts for diversity
            recent_posts = await self._get_recent_posts(character_id, platform, 20)
            avoid_line = avoid_phrases(recent_posts)
            
            # Generate content
            salt = uuid.uuid4().hex[:8]
            base_prompt = parameters.get("content_strategy", "Write an engaging post.")
            
            user_prompt = f"""
SYSTEM: You are the autonomous voice of this agent. Stay on brand.

USER_PROMPT: {base_prompt}

RUN_SALT: {salt}

TASK:
1. Draft THREE stylistically different posts (≤{parameters.get('max_length', 280)} chars).
2. Vary tone, phrasing, emoji use.
3. Do NOT reuse any 4-gram from: {avoid_line}
4. Choose ONE draft at random and respond ONLY with:
{{ "content": "<chosen text>" }}
"""
            
            response = await asyncio.wait_for(
                self.llm_service.generate_text(
                    prompt=user_prompt,
                    system_message="Content generator",
                    **random_sampling_params()
                ),
                timeout=30.0  # 30 seconds for content generation
            )
            
            # Extract content
            try:
                content_data = self._safe_parse_json(response)
                content = content_data.get("content", "").strip()
            except:
                # Fallback to raw text
                content = response.strip()
                if len(content) > parameters.get("max_length", 280):
                    content = content[:parameters.get("max_length", 277)] + "..."
            
            # Post via character manager with timeout
            return await asyncio.wait_for(
                self.character_manager.process_social_action(
                    character_id=character_id,
                    platform=platform,
                    action="post",
                    content=content,
                    context=context
                ),
                timeout=60.0  # 1 minute timeout for posting
            )
            
        except Exception as e:
            logger.error(f"Post action failed: {e}")
            return {"success": False, "error": f"Post failed: {str(e)}"}
    
    async def _execute_feed_action(
        self,
        character_id: str,
        platform: str,
        action_type: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute feed-based actions (timeline, mentions, search)."""
        try:
            # Map action types to character manager methods
            action_map = {
                "check_timeline": "timeline",
                "check_mentions": "get_mentions",
                "search": "search"
            }
            
            mapped_action = action_map.get(action_type, action_type)
            
            # Filter parameters to avoid conflicts
            filtered_params = {k: v for k, v in parameters.items() if k != "context"}
            
            # Special handling for search actions - generate query if needed
            if action_type == "search":
                # Check if query needs to be generated
                should_generate_query = (
                    parameters.get("generate_query", True) and  # Default to True
                    not filtered_params.get("query")  # Only if no query already provided
                )
                
                if should_generate_query:
                    # Get behavior settings for search query generation
                    behavior_settings = await self._get_character_behavior_settings(
                        character_id, platform, action_type
                    )
                    
                    # Generate search query
                    search_query = await self._generate_search_query(
                        character_id=character_id,
                        platform=platform,
                        search_focus=parameters.get("search_focus"),
                        behavior_settings=behavior_settings
                    )
                    
                    if search_query:
                        filtered_params["query"] = search_query
                        logger.info(f"Generated search query for {character_id}: '{search_query}'")
                    else:
                        logger.warning(f"Failed to generate search query for {character_id}, using fallback")
                        filtered_params["query"] = "trending topics"
            
            logger.debug(f"Executing {action_type} with params: {filtered_params}")
            
            # Execute the action with timeout
            result = await asyncio.wait_for(
                self.character_manager.process_social_action(
                    character_id=character_id,
                    platform=platform,
                    action=mapped_action,
                    context=context,
                    analyze=True,  # Enable actionable tweet analysis
                    **filtered_params
                ),
                timeout=90.0  # 1.5 minutes for feed actions
            )
            
            # Process actionable tweets if any
            if result.get("success") and result.get("actionable_tweets"):
                auto_actions = await self._process_actionable_tweets(
                    result,
                    character_id,
                    platform,
                    context,
                    parameters
                )
                if auto_actions:
                    result["auto_actions"] = auto_actions
            
            return result
            
        except Exception as e:
            logger.error(f"Feed action {action_type} failed: {e}")
            return {"success": False, "error": f"Feed action failed: {str(e)}"}
    
    async def _execute_research_action(
        self,
        character_id: str,
        platform: str,
        parameters: Dict[str, Any],
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Execute research action with topic generation fallback."""
        try:
            # Choose topic with fallback logic
            topic = parameters.get("topic")
            
            # If no topic, try to choose from topics list
            if not topic and "topics" in parameters:
                topics_list = parameters["topics"]
                if isinstance(topics_list, list) and topics_list:
                    topic = random.choice(topics_list)
            
            # If still no topic, generate one based on character and behavior settings
            if not topic:
                # Get behavior settings for topic generation
                behavior_settings = await self._get_character_behavior_settings(
                    character_id, platform, "research"
                )
                
                # Generate topic using search query generation logic
                topic = await self._generate_research_topic(
                    character_id=character_id,
                    platform=platform,
                    topic_focus=parameters.get("topic_focus"),
                    behavior_settings=behavior_settings
                )
                
                if topic:
                    logger.info(f"Generated research topic for {character_id}: '{topic}'")
                else:
                    logger.warning(f"Failed to generate research topic for {character_id}")
                    topic = "trending technology"  # Safe fallback
            
            # Execute research through character manager with timeout
            return await asyncio.wait_for(
                self.character_manager.research_platform_topic(
                    character_id=character_id,
                    platform=platform,
                    topic=topic,
                    starting_query=parameters.get("starting_query")
                ),
                timeout=120.0  # 2 minutes for research
            )
            
        except Exception as e:
            logger.error(f"Research action failed: {e}")
            return {"success": False, "error": f"Research failed: {str(e)}"}
    
    async def _process_actionable_tweets(
        self,
        result: Dict[str, Any],
        character_id: str,
        platform: str,
        context: Dict[str, Any],
        parameters: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """Process actionable tweets with rate limiting."""
        actionable_tweets = result.get("actionable_tweets", [])
        if not actionable_tweets:
            return []
        
        interaction_settings = parameters.get("interaction_settings", {})
        max_to_process = min(
            parameters.get("max_tweets_to_process", self.config.max_tweets_to_process),
            self.config.max_tweets_to_process
        )
        
        auto_actions = []
        
        # Process tweets sequentially to avoid overwhelming the system
        for tweet in actionable_tweets[:max_to_process]:
            tweet_id = tweet.get("tweet_id")
            if not tweet_id:
                continue
            
            actions = tweet.get("actions", [])
            
            # Filter actions by interaction settings
            filtered_actions = self._filter_actions_by_settings(actions, interaction_settings)
            
            # Execute filtered actions
            for action in filtered_actions:
                try:
                    action_result = await self._execute_tweet_action(
                        tweet, action, character_id, platform, context, parameters
                    )
                    if action_result:
                        auto_actions.append(action_result)
                except Exception as e:
                    logger.error(f"Error processing {action} for tweet {tweet_id}: {e}")
        
        return auto_actions
    
    def _filter_actions_by_settings(
        self,
        actions: List[str],
        interaction_settings: Dict[str, float]
    ) -> List[str]:
        """Filter actions based on interaction probability settings."""
        if not interaction_settings:
            return actions
        
        filtered = []
        
        for action in actions:
            prob_key = f"{action}_ratio"
            probability = interaction_settings.get(prob_key, 0.5)
            
            if probability <= 0:
                continue
            
            if random.random() < min(probability, 1.0):
                filtered.append(action)
        
        return filtered
    
    async def _execute_tweet_action(
        self,
        tweet: Dict[str, Any],
        action: str,
        character_id: str,
        platform: str,
        context: Dict[str, Any],
        parameters: Dict[str, Any]
    ) -> Optional[Dict[str, Any]]:
        """Execute a single action on a tweet."""
        tweet_id = tweet.get("tweet_id")
        
        try:
            if action == "like":
                result = await self.character_manager.process_social_action(
                    character_id=character_id,
                    platform=platform,
                    action="like",
                    context=context,
                    content_id=tweet_id
                )
                return {
                    "type": "like",
                    "tweet_id": tweet_id,
                    "success": result.get("success", False)
                }
            
            elif action == "retweet":
                result = await self.character_manager.process_social_action(
                    character_id=character_id,
                    platform=platform,
                    action="share",
                    context=context,
                    content_id=tweet_id
                )
                return {
                    "type": "retweet",
                    "tweet_id": tweet_id,
                    "success": result.get("success", False)
                }
            
            elif action == "reply":
                # Check priority
                priority = tweet.get("reply_priority", "medium")
                if priority not in ["high", "medium"]:
                    return None
                
                # Build reply context
                reply_context = {
                    **context,
                    "tweet_text": tweet.get("tweet_text", ""),
                    "author": tweet.get("author", ""),
                    "reply_priority": priority
                }
                
                # Add reply parameters
                for key in ["reply_strategy", "max_length", "response_style"]:
                    if key in parameters:
                        reply_context[key] = parameters[key]
                
                result = await self.character_manager.process_social_action(
                    character_id=character_id,
                    platform=platform,
                    action="reply",
                    context=reply_context,
                    content_id=tweet_id
                )
                return {
                    "type": "reply",
                    "tweet_id": tweet_id,
                    "success": result.get("success", False)
                }
                
        except Exception as e:
            logger.error(f"Error executing {action} for tweet {tweet_id}: {e}")
            return None
    
    # ==================== Helper Methods ====================
    
    async def _get_behavior_document(self, behavior_id: str) -> Optional[Dict[str, Any]]:
        """Get behavior document from database."""
        if self.db is None:
            return None
        
        try:
            return await self.db.behaviors.find_one({"_id": behavior_id})
        except Exception as e:
            logger.error(f"Error getting behavior document: {e}")
            return None
    
    async def _get_character_behavior_settings(
        self,
        character_id: str,
        platform: str,
        action_type: Optional[str] = None
    ) -> Dict[str, Any]:
        """Get behavior settings for a character."""
        if self.db is None:
            return {}
        
        try:
            # Find active behavior for character/platform
            behavior = await self.db.behaviors.find_one({
                "character_id": character_id,
                "platform": platform,
                "status": "active"
            })
            
            if behavior is None:
                return {}
            
            settings = {
                "behavior_id": behavior.get("_id"),
                "platform": platform
            }
            
            # Add global settings
            plan = behavior.get("plan", {})
            if plan and "global_settings" in plan:
                settings.update(plan["global_settings"])
            
            # Add action-specific settings
            if action_type and plan:
                for action in plan.get("actions", []):
                    if action.get("type") == action_type:
                        settings.update(action.get("parameters", {}))
                        break
            
            return settings
            
        except Exception as e:
            logger.error(f"Error getting behavior settings: {e}")
            return {}
    
    async def _get_recent_posts(
        self,
        character_id: str,
        platform: str,
        count: int = 20
    ) -> List[str]:
        """Get recent posts for diversity checking."""
        if self.db is None:
            return []
        
        try:
            posts = await self.db.social_posts.find({
                "character_id": character_id,
                "platform": platform,
                "status": "published"
            }).sort("published_at", -1).limit(count).to_list(length=None)
            
            return [post.get("content", "") for post in posts if post.get("content")]
            
        except Exception as e:
            logger.warning(f"Error getting recent posts: {e}")
            return []
    
    async def _generate_search_query(
        self,
        character_id: str,
        platform: str,
        search_focus: Optional[str] = None,
        behavior_settings: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate a search query based on character and behavior settings.
        
        Args:
            character_id: Character ID
            platform: Platform name
            search_focus: Specific search focus
            behavior_settings: Behavior settings containing topic focus and other parameters
            
        Returns:
            Generated search query string
        """
        try:
            # Get character
            character = await self.character_manager.get_character(character_id)
            if not character:
                logger.warning(f"Character not found for search query generation: {character_id}")
                return ""
            
            # Build query generation prompt
            character_name = getattr(character, 'name', 'Unknown')
            character_interests = getattr(character, 'interests', [])
            character_bio = getattr(character, 'bio', {})
            
            # Extract behavior-specific topics
            topic_focus = []
            if behavior_settings:
                topic_focus = behavior_settings.get("topic_focus", [])
                if isinstance(topic_focus, str):
                    topic_focus = [topic_focus]
            
            # Combine search context
            search_context = []
            
            if search_focus:
                search_context.append(f"Search focus: {search_focus}")
            
            if topic_focus:
                search_context.append(f"Behavior topics: {', '.join(topic_focus)}")
            
            if character_interests:
                search_context.append(f"Character interests: {', '.join(character_interests)}")
            
            # Use character bio occupation/location if available
            if character_bio.get("occupation"):
                search_context.append(f"Occupation: {character_bio['occupation']}")
            
            # Build LLM prompt for query generation
            system_prompt = """You are a search query generator for social media research.
Generate a specific, engaging search query based on the character and context provided.

Rules:
1. Create ONE specific search query (2-6 words)
2. Focus on current, trending topics related to the character's interests
3. Avoid overly broad terms
4. Use relevant hashtags or keywords that would yield engaging content
5. Consider what would be interesting for this character to discover and potentially interact with

Respond with ONLY the search query text, no quotes or explanations."""
            
            context_text = "\n".join(search_context) if search_context else "General topics relevant to the character"
            
            prompt = f"""
Character: {character_name}
Platform: {platform}
Context: {context_text}

Generate a specific search query that would help this character discover relevant, engaging content to interact with.
"""
            
            # Generate query with LLM
            response = await asyncio.wait_for(
                self.llm_service.generate_text(
                    prompt=prompt,
                    system_message=system_prompt,
                    temperature=0.7,
                    max_tokens=50
                ),
                timeout=30.0
            )
            
            # Clean up the response
            query = response.strip().strip('"').strip("'")
            
            # Fallback to default query if generation failed
            if not query or len(query.split()) > 10:
                # Create fallback based on available context
                if topic_focus:
                    query = topic_focus[0]
                elif search_focus:
                    query = search_focus
                elif character_interests:
                    query = character_interests[0]
                else:
                    query = "trending technology"  # Default fallback
            
            logger.info(f"Generated search query for {character_id}: '{query}'")
            return query
            
        except Exception as e:
            logger.error(f"Error generating search query for {character_id}: {e}")
            # Return safe fallback
            return search_focus or "trending topics"
    
    async def _generate_research_topic(
        self,
        character_id: str,
        platform: str,
        topic_focus: Optional[str] = None,
        behavior_settings: Optional[Dict[str, Any]] = None
    ) -> str:
        """
        Generate a research topic based on character and behavior settings.
        
        Args:
            character_id: Character ID
            platform: Platform name
            topic_focus: Specific topic focus
            behavior_settings: Behavior settings containing topic focus and other parameters
            
        Returns:
            Generated research topic string
        """
        try:
            # Get character
            character = await self.character_manager.get_character(character_id)
            if not character:
                logger.warning(f"Character not found for research topic generation: {character_id}")
                return ""
            
            # Build topic generation prompt
            character_name = getattr(character, 'name', 'Unknown')
            character_interests = getattr(character, 'interests', [])
            character_bio = getattr(character, 'bio', {})
            
            # Extract behavior-specific topics
            behavior_topics = []
            if behavior_settings:
                behavior_topics = behavior_settings.get("topic_focus", [])
                if isinstance(behavior_topics, str):
                    behavior_topics = [behavior_topics]
            
            # Combine topic context
            topic_context = []
            
            if topic_focus:
                topic_context.append(f"Research focus: {topic_focus}")
            
            if behavior_topics:
                topic_context.append(f"Behavior topics: {', '.join(behavior_topics)}")
            
            if character_interests:
                topic_context.append(f"Character interests: {', '.join(character_interests)}")
            
            # Use character bio occupation/location if available
            if character_bio.get("occupation"):
                topic_context.append(f"Occupation: {character_bio['occupation']}")
            
            # Build LLM prompt for topic generation
            system_prompt = """You are a research topic generator for social media content analysis.
Generate a specific, engaging research topic based on the character and context provided.

Rules:
1. Create ONE specific research topic (2-8 words)
2. Focus on current, trending subjects related to the character's interests
3. Choose topics that would yield valuable insights for social media engagement
4. Consider what would be intellectually stimulating for this character to research
5. Make it specific enough to be actionable but broad enough to find content

Respond with ONLY the research topic text, no quotes or explanations."""
            
            context_text = "\n".join(topic_context) if topic_context else "General topics relevant to the character"
            
            prompt = f"""
Character: {character_name}
Platform: {platform}
Context: {context_text}

Generate a specific research topic that would be valuable for this character to investigate and analyze on social media.
"""
            
            # Generate topic with LLM
            response = await asyncio.wait_for(
                self.llm_service.generate_text(
                    prompt=prompt,
                    system_message=system_prompt,
                    temperature=0.8,  # Slightly higher creativity for research topics
                    max_tokens=50
                ),
                timeout=30.0
            )
            
            # Clean up the response
            topic = response.strip().strip('"').strip("'")
            
            # Fallback to default topic if generation failed
            if not topic or len(topic.split()) > 12:
                # Create fallback based on available context
                if behavior_topics:
                    topic = behavior_topics[0]
                elif topic_focus:
                    topic = topic_focus
                elif character_interests:
                    topic = character_interests[0]
                else:
                    topic = "artificial intelligence trends"  # Default fallback
            
            logger.info(f"Generated research topic for {character_id}: '{topic}'")
            return topic
            
        except Exception as e:
            logger.error(f"Error generating research topic for {character_id}: {e}")
            # Return safe fallback
            return topic_focus or "technology trends"
    
    async def _add_to_active_behaviors(self, behavior_id: str, state: BehaviorState):
        """Add behavior to active behaviors with memory management."""
        # Check memory limit
        if len(self.active_behaviors) >= self.config.memory_cleanup_threshold:
            # Remove oldest inactive behaviors
            inactive = [
                (bid, s) for bid, s in self.active_behaviors.items()
                if s.status != "active"
            ]
            
            if inactive:
                # Sort by updated_at and remove oldest
                inactive.sort(key=lambda x: x[1].updated_at)
                to_remove = min(100, len(inactive))
                
                for i in range(to_remove):
                    old_id = inactive[i][0]
                    self.active_behaviors.pop(old_id)
                    logger.debug(f"Removed inactive behavior {old_id} from memory")
        
        self.active_behaviors[behavior_id] = state
    
    def _queue_db_update(self, behavior_id: str, action_type: str, timestamp: str):
        """Queue database update for batching."""
        self._pending_db_updates[behavior_id][f"last_run.{action_type}"] = timestamp
        
        # Schedule batch update if not already scheduled
        if self._batch_update_task is None or self._batch_update_task.done():
            self._batch_update_task = asyncio.create_task(self._batch_update_db())
    
    async def _batch_update_db(self):
        """Perform batched database updates."""
        await asyncio.sleep(self.config.batch_update_delay)
        
        async with self._batch_update_lock:
            if not self._pending_db_updates or self.db is None:
                return
            
            updates = dict(self._pending_db_updates)
            self._pending_db_updates.clear()
            
            try:
                # Use bulk write for efficiency with Motor format
                from pymongo import UpdateOne
                
                operations = []
                for behavior_id, update_fields in updates.items():
                    operations.append(
                        UpdateOne(
                            {"_id": behavior_id},
                            {"$set": update_fields}
                        )
                    )
                
                if operations:
                    await self.db.behaviors.bulk_write(operations)
                    logger.debug(f"Batched {len(operations)} database updates")
                    
            except Exception as e:
                logger.error(f"Error in batch database update: {e}")
    
    async def _broadcast_event(self, room: str, event_type: str, data: Dict[str, Any]):
        """Broadcast event via WebSocket with timeout."""
        try:
            await asyncio.wait_for(
                self.websocket_manager.broadcast_to_room(room, {
                    "type": event_type,
                    "data": data
                }),
                timeout=self.config.websocket_timeout
            )
        except asyncio.TimeoutError:
            logger.warning(f"WebSocket broadcast timeout for event {event_type}")
        except Exception as e:
            logger.warning(f"WebSocket broadcast error: {e}")