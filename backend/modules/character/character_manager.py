#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character Manager for the AI Character Agent System.
Handles character creation, retrieval, and orchestration of character behavior.
"""

import uuid
from datetime import datetime
from bson import ObjectId
from typing import List, Dict, Any, Optional, Tuple, Union
import asyncio
from contextlib import asynccontextmanager

from .character import Character
from ..memory import Memory
from ..goals import GoalManager
from utils.logger import get_logger

logger = get_logger(__name__)

class CharacterManagerError(Exception):
    """Base exception for Character Manager errors."""
    pass

class CharacterManagerInitError(CharacterManagerError):
    """Character Manager initialization error."""
    pass

class CharacterManager:
    """
    Manages character operations and integrates the behavioral modules.
    Acts as an orchestrator for the character's behavior.
    """
    
    def __init__(
        self,
        db_client,
        llm_service,
        memory_manager,
        integrations_manager,
        reflection_module,
        planning_module,
        research_module,
        growth_module
    ) -> None:
        """
        Initialize the character manager.
        
        Args:
            db_client: MongoDB client
            llm_service: LLM service for text generation
            memory_manager: Memory management module
            integrations_manager: Platform integrations manager module
            reflection_module: Reflection generation module
            planning_module: Response planning module
            research_module: Research and curiosity module
            growth_module: Character growth and learning module
        """
        try:
            self.db = db_client
            self.llm_service = llm_service
            self.memory_manager = memory_manager
            self.integrations_manager = integrations_manager
            self.reflection_module = reflection_module
            self.planning_module = planning_module
            self.research_module = research_module
            self.growth_module = growth_module
            self.goal_manager = GoalManager(db_client, llm_service)
            
            # Rate limiting for content generation
            self._content_generation_semaphore = asyncio.Semaphore(5)  # Max 5 concurrent generations
            self._rate_limiter = {}  # character_id -> last_generation_time
            self._min_generation_interval = 2.0  # Minimum 2 seconds between generations per character
            
            # WebSocket manager'ı import et
            from api.websocket import get_websocket_manager
            self.websocket_manager = get_websocket_manager()
            
            logger.info("Character Manager successfully initialized")
            
        except CharacterManagerInitError as e:
            logger.error(f"Character Manager initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Character Manager initialization failed: {str(e)}")
            raise CharacterManagerInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def _get_dynamic_goal_context(self, character_id: str, execution_result: Dict[str, Any], content: str) -> Dict[str, Any]:
        """Get current goal context dynamically from goal manager."""
        try:
            goal_context = await self.goal_manager.get_goal_context_for_interaction(character_id)
            
            # Add outcome metrics if available
            outcome_metrics = {}
            if execution_result and execution_result.get("success"):
                outcome_metrics = {
                    "success": True,
                    "likes": execution_result.get("likes", 0),
                    "replies": execution_result.get("replies", 0),
                    "shares": execution_result.get("shares", 0),
                    "engagement_rate": execution_result.get("engagement_rate", 0),
                    "clicks": execution_result.get("clicks", 0)
                }
            
            return {
                **goal_context,
                "outcome_metrics": outcome_metrics,
                "content": content
            }
        except Exception as e:
            logger.error(f"Error getting dynamic goal context: {e}")
            # Fallback to default
            return {
                "goal_type": "increase_engagement",
                "goal_description": "General social media engagement",
                "priority": "medium",
                "outcome_metrics": {},
                "content": content
            }
    
    async def _broadcast_event(self, character_id: str, event_type: str, event_data: Dict[str, Any]):
        """Helper method to broadcast events via WebSocket"""
        try:
            await self.websocket_manager.broadcast_to_room(
                f"character_{character_id}",
                {
                    "type": event_type,
                    "data": {
                        **event_data,
                        "timestamp": datetime.now().isoformat(),
                        "character_id": character_id
                    }
                }
            )
        except Exception as e:
            logger.warning(f"WebSocket broadcast failed: {e}")

    async def create_character(
        self,
        owner_id: str,
        name: str,
        description: str,
        is_public: bool = False
    ) -> Optional[Character]:
        """
        Create a new character from a high-level description.
        
        Args:
            owner_id: ID of the character's owner
            name: Character name
            description: High-level description of the character
            is_public: Whether the character is public
            
        Returns:
            Newly created Character object or None if creation failed
        """
        try:
            # Generate character details from description using LLM
            character_details = await self._generate_character_details(name, description)
            
            if not character_details.get("success", False):
                logger.error(f"Failed to generate character details: {character_details.get('error', 'Unknown error')}")
                return None
            
            # Create character object
            character_id = str(uuid.uuid4())
            
            await self._broadcast_event(character_id, "character_object_created", {
                "character_id": character_id,
                "owner_id": owner_id,
                "bio": character_details.get("bio", {}),
                "personality": character_details.get("personality", {}),
                "core_values": character_details.get("core_values", [])
            })
            
            character = Character(
                character_id=character_id,
                owner_id=owner_id,
                bio=character_details.get("bio", {}),
                personality=character_details.get("personality", {}),
                core_values=character_details.get("core_values", []),
                backstory=character_details.get("backstory", ""),
                quirks=character_details.get("quirks", []),
                daily_rhythms=character_details.get("daily_rhythms", {}),
                growth_parameters=character_details.get("growth_parameters", {}),
                is_public=is_public,
                social_accounts={}
            )
            
            # Store in database
            await self.db.characters.insert_one(character.to_dict())
            
            # Create seed memories
            await self._create_seed_memories(character_id, character_details.get("seed_memories", []))
                        
            logger.info(f"Created character: {character_id} for owner: {owner_id}")
            return character
            
        except Exception as e:
            logger.error(f"Error creating character: {e}")
            return None
    
    async def get_character(self, character_id: str) -> Optional[Character]:
        """
        Retrieve a character by character_id or _id (MongoDB ObjectId).
        Improved with better error handling and query optimization.
        
        Args:
            character_id: Character ID (UUID string) or MongoDB _id (ObjectId string)
            
        Returns:
            Character object or None if not found
        """
        try:
            # Build query with compound conditions for better performance
            query_conditions = []
            
            # Always try character_id first (most common case)
            query_conditions.append({"character_id": character_id})
            
            # If it looks like a MongoDB ObjectId, also try _id
            if len(character_id) == 24:
                try:
                    object_id = ObjectId(character_id)
                    query_conditions.append({"_id": object_id})
                except Exception:
                    # Invalid ObjectId format, skip
                    pass
            
            # Use $or to try multiple conditions efficiently
            if len(query_conditions) > 1:
                query = {"$or": query_conditions}
            else:
                query = query_conditions[0]
            
            # Add hint for index usage (assuming we have indexes on character_id and _id)
            character_data = await self.db.characters.find_one(
                query,
                hint=[("character_id", 1)]  # Prefer character_id index
            )
            
            if not character_data:
                logger.debug(f"Character not found: {character_id}")
                return None
            
            return Character.from_dict(character_data)
            
        except Exception as e:
            logger.error(f"Error retrieving character {character_id}: {e}")
            return None
    
    async def update_character(self, character: Character) -> bool:
        """
        Update a character in the database.
        
        Args:
            character: Character object to update
            
        Returns:
            Boolean indicating if update was successful
        """
        try:
            character.updated_at = datetime.now()
            
            result = await self.db.characters.update_one(
                {"_id": character.id},
                {"$set": character.to_dict()}
            )
            
            success = result.modified_count > 0
            
            if success:
                await self._broadcast_event(character.id, "character_updated", {
                    "character_id": character.id,
                    "updated_fields": ["general_update"],
                    "updated_at": character.updated_at.isoformat()
                })
            else:
                await self._broadcast_event(character.id, "character_update_failed", {
                    "character_id": character.id,
                    "reason": "No changes detected"
                })
            
            return success
            
        except Exception as e:
            await self._broadcast_event(character.id, "character_update_error", {
                "character_id": character.id,
                "error": str(e)
            })
            return False
    
    @asynccontextmanager
    async def _transaction_context(self):
        """Context manager for database transactions."""
        session = None
        try:
            # Start a transaction if supported
            if hasattr(self.db.client, 'start_session'):
                try:
                    session = await self.db.client.start_session()
                    session.start_transaction()
                except Exception as e:
                    logger.warning(f"Could not start transaction session: {e}")
                    session = None
            
            yield session
            
            # Commit transaction
            if session and session.in_transaction:
                await session.commit_transaction()
                
        except Exception as e:
            # Rollback transaction on error
            if session and session.in_transaction:
                await session.abort_transaction()
            raise
        finally:
            if session:
                await session.end_session()

    async def delete_character(self, character_id: str) -> bool:
        """
        Delete a character and all associated data with improved transaction handling.
        
        Args:
            character_id: Character ID
            
        Returns:
            Boolean indicating if deletion was successful
        """
        try:
            # First verify character exists and get its data
            character_data = await self.get_character(character_id)
            if not character_data:
                await self._broadcast_event(character_id, "character_deletion_failed", {
                    "character_id": character_id,
                    "reason": "Character not found"
                })
                return False
            
            # Use transaction for atomic deletion
            async with self._transaction_context() as session:
                deletion_stats = {}
                
                # Define collections to clean up in order
                cleanup_operations = [
                    ("memories", {"character_id": character_id}),
                    ("conversations", {"character_id": character_id}),
                    ("social_posts", {"character_id": character_id}),
                    ("research_insights", {"character_id": character_id}),
                    ("social_actions", {"character_id": character_id}),
                    ("behaviors", {"character_id": character_id})
                ]
                
                # Execute cleanup operations in parallel batches
                for collection_name, query in cleanup_operations:
                    try:
                        collection = getattr(self.db, collection_name)
                        if session:
                            result = await collection.delete_many(query, session=session)
                        else:
                            result = await collection.delete_many(query)
                        deletion_stats[collection_name] = result.deleted_count
                        logger.debug(f"Deleted {result.deleted_count} records from {collection_name}")
                    except Exception as e:
                        logger.warning(f"Error deleting from {collection_name}: {e}")
                        deletion_stats[collection_name] = 0
                
                # Finally delete the character itself
                character_query = {"character_id": character_id}
                if session:
                    character_result = await self.db.characters.delete_one(character_query, session=session)
                else:
                    character_result = await self.db.characters.delete_one(character_query)
                
                if character_result.deleted_count == 0:
                    raise Exception("Character deletion failed - character not found during deletion")
            
            await self._broadcast_event(character_id, "character_deleted", {
                "character_id": character_id,
                "deleted_data": deletion_stats
            })
            
            logger.info(f"Successfully deleted character {character_id} and {sum(deletion_stats.values())} associated records")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting character {character_id}: {e}")
            await self._broadcast_event(character_id, "character_deletion_error", {
                "character_id": character_id,
                "error": str(e)
            })
            return False
    
    async def get_owner_characters(self, owner_id: str) -> List[Character]:
        """
        Get all characters owned by a specific user.
        
        Args:
            owner_id: Owner ID
            
        Returns:
            List of Character objects
        """
        try:
            character_data = await self.db.characters.find({"owner_id": owner_id}).to_list(length=100)
            return [Character.from_dict(data) for data in character_data]
            
        except Exception as e:
            logger.error(f"Error retrieving owner characters: {e}")
            return []
    
    async def process_message(
        self,
        character_id: str,
        user_id: str,
        message: str,
        conversation_id: Optional[str] = None,
        mcp_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Process a user message and generate a character response.
        This is the main orchestration method that coordinates all behavioral components.
        
        Args:
            character_id: Character ID
            user_id: User ID
            message: User message
            conversation_id: Optional conversation ID (will create new if not provided)
            
        Returns:
            Response data including the character's message
        """
        try:
            # Get character
            character = await self.get_character(character_id)
            if not character:
                await self._broadcast_event(character_id, "message_processing_failed", {
                    "error": "Character not found",
                    "user_id": user_id,
                    "message": message[:100]
                })
                return {"success": False, "error": "Character not found"}
            
            # Broadcast message received event
            await self._broadcast_event(character_id, "message_received", {
                "user_id": user_id,
                "message": message,
                "conversation_id": conversation_id
            })
            
            # Get or create conversation
            conversation = await self._get_or_create_conversation(character_id, user_id, conversation_id)
            if not conversation:
                await self._broadcast_event(character_id, "conversation_failed", {
                    "user_id": user_id,
                    "conversation_id": conversation_id
                })
                return {"success": False, "error": "Failed to get or create conversation"}
            
            conversation_id = str(conversation["_id"])
            
            # Get conversation context (recent messages)
            context = await self._build_conversation_context(conversation)

            
            # Create memory of user's message
            user_message_memory = Memory(
                text=f"User said: {message}",
                memory_type="interaction",
                importance=5,
                associated_users=[user_id]
            )
            
            await self.memory_manager.create_memory(character_id, user_message_memory)
            
            # Broadcast memory creation
            await self._broadcast_event(character_id, "memory_created", {
                "memory_type": "user_interaction",
                "content": message[:100],
                "user_id": user_id
            })
            
            # Retrieve relevant memories
            memory_query = f"User: {user_id}. Context: {message}"
            relevant_memories = await self.memory_manager.retrieve_memories_by_relevance(
                character_id,
                memory_query,
                limit=15
            )
            
            await self._broadcast_event(character_id, "memories_retrieved", {
                "memory_count": len(relevant_memories),
                "query": memory_query[:100]
            })
            
            # Check if research should be triggered
            research_results = None
            should_research = await self.research_module.should_research(
                character_id,
                message,
                character.current_state.get("curiosity_level", 0.5)
            )
            
            if should_research:
                await self._broadcast_event(character_id, "research_triggered", {
                    "query": message[:100],
                    "curiosity_level": character.current_state.get("curiosity_level", 0.5)
                })
                
                research_queries = await self.research_module.generate_research_queries(character_id, message)
                
                if research_queries:
                    research_results = await self.research_module.perform_research(character_id, research_queries[0])
                    
                    if research_results.get("success", False):
                        await self.research_module.integrate_research_to_memory(character_id, research_results)
                        await self._broadcast_event(character_id, "research_completed", {
                            "query": research_queries[0],
                            "success": True,
                            "findings_count": len(research_results.get("research_results", []))
                        })
                    else:
                        await self._broadcast_event(character_id, "research_failed", {
                            "query": research_queries[0],
                            "error": research_results.get("error", "Unknown research error")
                        })
            else:
                await self._broadcast_event(character_id, "research_skipped", {
                    "reason": "Low curiosity or irrelevant topic"
                })
            
            # 🧠 Enhance context with MCP insights if available
            enhanced_context = context + f"\nLatest message: {message}"
            if mcp_context:
                mcp_info = ""
                if mcp_context.get("current_state"):
                    state = mcp_context["current_state"]
                    mcp_info += f"\nCurrent character state: mood={state.get('mood', 'neutral')}, energy={state.get('energy_level', 'moderate')}"
                
                if mcp_context.get("performance"):
                    perf = mcp_context["performance"]
                    mcp_info += f"\nRecent performance: {perf.get('recent_conversations', 0)} conversations, engagement trending {perf.get('engagement_trend', 'stable')}"
                
                if mcp_context.get("reflection"):
                    reflection = mcp_context["reflection"]
                    if reflection.get("success") and reflection.get("insights"):
                        insights = reflection["insights"]
                        if insights.get("positive_patterns"):
                            mcp_info += f"\nRecent positive patterns: {', '.join(insights['positive_patterns'][:2])}"
                
                if mcp_context.get("behaviors"):
                    behaviors = mcp_context["behaviors"]
                    if behaviors.get("success") and behaviors.get("behaviors"):
                        behavior_list = behaviors["behaviors"]
                        if behavior_list:
                            mcp_info += f"\n\nActive Behavior Plans:"
                            for behavior in behavior_list[:3]:  # Show first 3 behaviors
                                mcp_info += f"\n- {behavior.get('name', 'Unknown')}: {behavior.get('platform', 'all')} platform"
                                actions = behavior.get('actions', [])
                                if actions:
                                    mcp_info += f" ({len(actions)} actions configured)"
                
                if mcp_info:
                    enhanced_context += f"\n🧠 MCP Character Insights:{mcp_info}"
                    logger.debug(f"Enhanced context with MCP insights for character {character_id}")
            
            # Generate response plan with enhanced context
            response_plan = await self.planning_module.generate_response_plan(
                character_id,
                enhanced_context,
                [memory.to_dict() for memory in relevant_memories],
                research_results
            )
            
            await self._broadcast_event(character_id, "response_plan_created", {
                "plan": response_plan.get("plan", "")[:200],
                "strategy": response_plan.get("strategy", "")
            })
            
            # Generate final response with enhanced context
            response_text = await self.planning_module.generate_final_response(
                character_id,
                enhanced_context,
                response_plan
            )
            
            # Apply human imperfections if enabled
            if character.current_state.get("simulate_imperfections", True):
                response_text = await self.growth_module.simulate_human_imperfection(character_id, response_text)
                
                await self._broadcast_event(character_id, "imperfection_applied", {
                    "final_response": response_text[:100]
                })
            
            # Store character's response as a memory
            response_memory = Memory(
                text=response_text,
                memory_type="interaction",
                importance=5,
                associated_users=[user_id],
                metadata={
                    "research_triggered": should_research,
                    "plan": response_plan.get("plan", "")
                }
            )
            
            await self.memory_manager.create_memory(character_id, response_memory)
            
            # Add message to conversation
            timestamp = datetime.now()
            
            # Add user message
            await self.db.conversations.update_one(
                {"_id": conversation_id},
                {"$push": {"messages": {
                    "id": str(uuid.uuid4()),
                    "sender_type": "user",
                    "sender_id": user_id,
                    "content": message,
                    "timestamp": timestamp
                }}},
                upsert=True
            )
            
            # Simulate typing delay
            delay_ms = min(2000, 500 + len(response_text) * 10)
            
            # Add character message
            await self.db.conversations.update_one(
                {"_id": conversation_id},
                {"$push": {"messages": {
                    "id": str(uuid.uuid4()),
                    "sender_type": "character",
                    "sender_id": character_id,
                    "content": response_text,
                    "timestamp": datetime.now(),
                    "delay_ms": delay_ms,
                    "metadata": {
                        "research_triggered": should_research,
                        "curiosity_level": character.current_state.get("curiosity_level", 0.5),
                        "mood": character.current_state.get("mood", "neutral")
                    }
                }},
                "$set": {"updated_at": datetime.now()}}
            )
            
            await self._broadcast_event(character_id, "conversation_updated", {
                "conversation_id": conversation_id,
                "messages_added": 2
            })
            
            # Check if reflection should be triggered
            should_reflect = await self.reflection_module.should_reflect(character_id)
            if should_reflect:
                await self.reflection_module.generate_reflection(character_id)
                await self._broadcast_event(character_id, "reflection_triggered", {
                    "message_context": message[:100]
                })
            else:
                await self._broadcast_event(character_id, "reflection_skipped", {
                    "reason": "Conditions not met for reflection"
                })
            
            # Update character state based on interaction
            interaction_data = {
                "message": message,
                "response": response_text,
                "new_topics": False,
                "unanswered_questions": 0
            }
            
            # Process comprehensive human-like growth
            growth_results = await self.growth_module.process_comprehensive_growth(
                character_id=character_id,
                interaction_type="message",
                interaction_data={
                    **interaction_data,
                    "emotion_context": {
                        "event_type": "conversation",
                        "primary_emotion": "engaged" if "?" in message else "neutral",
                        "intensity": 0.6,
                        "trigger": "user_message"
                    },
                    "other_party_id": user_id if 'user_id' in locals() else "user",
                    "memorable_moment": response_text if len(response_text) > 100 else None
                }
            )
            
            # Fallback to old method if new one fails
            if growth_results.get("error"):
                await self.growth_module.update_character_after_interaction(character_id, interaction_data)
            
            await self._broadcast_event(character_id, "character_growth_completed", {
                "interaction_processed": True
            })
            
            # Update character metrics
            character.metrics["total_messages"] += 2  # User message + character response
            await self.update_character(character)
            
            # Broadcast response generated event
            await self._broadcast_event(character_id, "response_generated", {
                "conversation_id": conversation_id,
                "response": response_text,
                "delay_ms": delay_ms,
                "research_triggered": should_research,
                "reflection_triggered": should_reflect,
                "user_id": user_id,
                "processing_complete": True
            })
            
            logger.debug(f"Generated response for character {character_id} in conversation {conversation_id}")
            
            return {
                "success": True,
                "character_id": character_id,
                "conversation_id": conversation_id,
                "message": response_text,
                "delay_ms": delay_ms,
                "research_triggered": should_research,
                "reflection_triggered": should_reflect
            }
            
        except Exception as e:
            await self._broadcast_event(character_id, "message_processing_error", {
                "error": str(e),
                "user_id": user_id,
                "message": message[:100]
            })
            return {"success": False, "error": str(e)}
    
    async def _generate_character_details(self, name: str, description: str) -> Dict[str, Any]:
        """
        Generate detailed character information from a high-level description.
        
        Args:
            name: Character name
            description: High-level description
            
        Returns:
            Dictionary containing generated character details
        """
        try:
            system_message = """
You are a character creation assistant. Your task is to generate detailed character information from a high-level description.
The character will be used as an AI agent that simulates a realistic human persona. Create a rich, nuanced, and coherent character.
Your output should be a well-structured JSON object with all the required fields.
"""
            
            prompt = f"""
Create a detailed character profile for an AI agent named "{name}" based on this description:

"{description}"

Generate a complete and coherent character with realistic traits, values, and history.
For any details not specified in the description, infer appropriate information that creates a consistent persona.

Return the character details as a JSON object with the following structure:

{{
  "success": true,
  "bio": {{
    "name": "{name}",
    "age": age (int),
    "occupation": occupation,
    "education": education level and field,
    "location": current location,
    "interests": [list of 3-5 interests/hobbies]
  }},
  "personality": {{
    "curiosity": value (0-10),
    "empathy": value (0-10),
    "humor": value (0-10),
    "wit": value (0-10),
    "openness": value (0-10),
    "conscientiousness": value (0-10),
    "extraversion": value (0-10),
    "agreeableness": value (0-10),
    "neuroticism": value (0-10)
  }},
  "core_values": [list of 3-5 core values/beliefs],
  "backstory": "A 2-3 paragraph backstory that explains the character's formative experiences",
  "quirks": [list of 3-5 speech patterns, habits, or unique traits],
  "daily_rhythms": {{
    "activity_peaks": [times of day when character is most active],
    "weekend_patterns": [how weekends differ from weekdays],
    "special_routines": [any specific routines the character follows]
  }},
  "growth_parameters": {{
    "emerging_interests": [topics character is becoming more interested in],
    "evolving_views": [beliefs that are in flux or changing],
    "skill_development": [skills the character is working to improve]
  }},
  "seed_memories": [
    "5-7 specific memories in first-person format that define key moments in the character's life"
  ]
}}

YOUR RESPONSE MUST CONTAIN ONLY THE JSON OBJECT AND NOTHING ELSE. NO EXPLANATIONS, NO BACKTICKS, NO ADDITIONAL TEXT.
"""
            
            # Generate character details
            result_text = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.8,
                max_tokens=2000
            )
            
            if not result_text:
                logger.error("Empty result from LLM service")
                return {"success": False, "error": "Failed to generate character details"}
            
            # Clean and extract JSON from the response
            cleaned_text = self._extract_json_from_llm_response(result_text)
            logger.info(f"Cleaned JSON: {cleaned_text[:100]}...")  # Log first 100 chars
            
            # Parse JSON result
            import json
            try:
                character_details = json.loads(cleaned_text)
                if not character_details.get("success", False):
                    character_details["success"] = True
                return character_details
            except json.JSONDecodeError as e:
                logger.error(f"Error parsing character details JSON: {e}")
                return {"success": False, "error": "Invalid JSON format in character details"}
            
        except Exception as e:
            await self._broadcast_event("system", "character_generation_error", {
                "error": str(e),
                "name": name
            })
            logger.error(f"Error generating character details: {e}")
            return {"success": False, "error": str(e)}
    
    def _extract_json_from_llm_response(self, text: str) -> str:
        """
        Extract and clean JSON from LLM response.
        Handles common issues like markdown formatting and extra text.
        
        Args:
            text: Raw text from LLM
            
        Returns:
            Cleaned JSON string
        """
        import re
        
        # Remove markdown code blocks if present
        text = re.sub(r'```json', '', text)
        text = re.sub(r'```', '', text)
        
        # Try to extract JSON if surrounded by other text
        json_pattern = r'({[\s\S]*})'
        json_match = re.search(json_pattern, text)
        if json_match:
            return json_match.group(1)
        
        # If no clear JSON object found, just clean and return
        return text.strip()
    
    async def _create_seed_memories(self, character_id: str, seed_memories: List[str]) -> None:
        """
        Create initial seed memories for a new character.
        
        Args:
            character_id: Character ID
            seed_memories: List of seed memory texts
        """
        try:
            for i, memory_text in enumerate(seed_memories):
                # Create memory with high importance (these are formative memories)
                memory = Memory(
                    text=memory_text,
                    memory_type="seed",
                    importance=8,
                    emotional_valence="mixed",
                    tags=["seed", "formative"],
                    metadata={
                        "source": "autogenerated"
                    }
                )
                
                await self.memory_manager.create_memory(character_id, memory)
                
                await self._broadcast_event(character_id, "seed_memory_created", {
                    "memory_index": i + 1,
                    "total_memories": len(seed_memories),
                    "character_id": character_id
                })
            
            await self._broadcast_event(character_id, "seed_memories_completed", {
                "character_id": character_id,
                "memories_created": len(seed_memories)
            })
            
            logger.info(f"Created {len(seed_memories)} seed memories for character {character_id}")
            
        except Exception as e:
            await self._broadcast_event(character_id, "seed_memories_error", {
                "character_id": character_id,
                "error": str(e)
            })
            logger.error(f"Error creating seed memories: {e}")
    
    async def _get_or_create_conversation(
        self,
        character_id: str,
        user_id: str,
        conversation_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Get existing conversation or create a new one.
        
        Args:
            character_id: Character ID
            user_id: User ID
            conversation_id: Optional conversation ID
            
        Returns:
            Conversation data or None if failed
        """
        try:
            if conversation_id:
                # Get existing conversation
                conversation = await self.db.conversations.find_one({
                    "_id": conversation_id,
                    "character_id": character_id,
                    "user_id": user_id
                })
                
                if conversation:
                    # Update active status
                    await self.db.conversations.update_one(
                        {"_id": conversation_id},
                        {"$set": {"is_active": True, "updated_at": datetime.now()}}
                    )
                    
                    await self._broadcast_event(character_id, "conversation_activated", {
                        "conversation_id": conversation_id
                    })
                    
                    return conversation
            
            # Create new conversation
            new_conversation = {
                "_id": str(uuid.uuid4()) if not conversation_id else conversation_id,
                "character_id": character_id,
                "user_id": user_id,
                "platform": "web",
                "started_at": datetime.now(),
                "updated_at": datetime.now(),
                "is_active": True,
                "messages": [],
                "summary": "",
                "topics": [],
                "metrics": {
                    "user_messages": 0,
                    "character_messages": 0,
                    "average_response_time": 0,
                    "sentiment_score": 0,
                    "engagement_score": 0
                }
            }
            
            await self.db.conversations.insert_one(new_conversation)
            
            # Update character's active conversation count
            await self.db.characters.update_one(
                {"_id": character_id},
                {"$inc": {"current_state.active_conversation_count": 1}}
            )
            
            await self._broadcast_event(character_id, "new_conversation_created", {
                "conversation_id": new_conversation["_id"],
                "character_id": character_id,
                "user_id": user_id
            })
            
            logger.debug(f"Created new conversation between character {character_id} and user {user_id}")
            return new_conversation
            
        except Exception as e:
            await self._broadcast_event(character_id, "conversation_creation_error", {
                "character_id": character_id,
                "user_id": user_id,
                "error": str(e)
            })
            logger.error(f"Error getting or creating conversation: {e}")
            return None
    
    async def _build_conversation_context(self, conversation: Dict[str, Any]) -> str:
        """
        Build conversation context from recent messages.
        
        Args:
            conversation: Conversation data
            
        Returns:
            Context string
        """
        try:
            messages = conversation.get("messages", [])
            
            # Get last 10 messages (or all if fewer than 10)
            recent_messages = messages[-10:] if len(messages) > 10 else messages
            
            context_parts = []
            
            for msg in recent_messages:
                sender_type = msg.get("sender_type", "unknown")
                content = msg.get("content", "")
                
                if sender_type == "user":
                    context_parts.append(f"User: {content}")
                elif sender_type == "character":
                    context_parts.append(f"Character: {content}")
            
            return "\n".join(context_parts)
            
        except Exception as e:
            logger.error(f"Error building conversation context: {e}")
            return ""
    
    async def process_social_action(
        self,
        character_id: str,
        platform: str,
        action: str,
        content: str = None,
        media_paths: List[str] = None,
        scheduled_time: datetime = None,
        context: Dict[str, Any] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Process a social media action for a character using full cognitive system.
        
        Args:
            character_id: Character ID
            platform: Social platform (twitter, instagram, etc.)
            action: Action type (post, reply, like, share, search, etc.)
            content: Optional post content (if None, will generate based on character)
            media_paths: Optional media file paths
            scheduled_time: Optional scheduled time for post
            context: Optional contextual information for content generation
            **kwargs: Additional platform-specific parameters
            
        Returns:
            Action result with success status
        """
        try:
            character = await self.get_character(character_id)
            
            if not character:
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            # 1. CREATE MEMORY OF INTENT (only if no research will be done)
            # Research activities will create their own, more detailed memories
            # so we skip intent memory for research-heavy actions
            
            # 2. RETRIEVE RELEVANT MEMORIES
            memory_query = f"Platform: {platform}. Action: {action}"
            if context and context.get('topic'):
                memory_query += f". Topic: {context.get('topic')}"
                
            relevant_memories = await self.memory_manager.retrieve_memories_by_relevance(
                character_id,
                memory_query,
                limit=15
            )
            
            await self._broadcast_event(character_id, "social_memories_retrieved", {
                "memory_count": len(relevant_memories),
                "query": memory_query[:100],
                "platform": platform
            })
            
            # 3. RESEARCH IF NEEDED
            research_results = None
            should_research = False
            
            if action in ["post", "reply", "comment", "search"]:
                # Create a natural research query without placeholder language
                if context and context.get('topic'):
                    topic = context.get('topic')
                    if action == "reply":
                        research_query = f"Understanding {topic} to provide a thoughtful response"
                    elif action == "post":
                        research_query = f"Current trends and insights about {topic}"
                    else:
                        research_query = f"Information about {topic}"
                else:
                    # Generic research based on action type
                    if action == "reply":
                        research_query = "Understanding the conversation context"
                    elif action == "post":
                        research_query = "Current trending topics and engagement patterns"
                    else:
                        research_query = f"Platform insights for {platform}"
                    
                should_research = await self.research_module.should_research(
                    character_id,
                    research_query,
                    character.current_state.get("curiosity_level", 0.5)
                )
                
                if should_research:
                    await self._broadcast_event(character_id, "social_research_triggered", {
                        "platform": platform,
                        "action": action,
                        "curiosity_level": character.current_state.get("curiosity_level", 0.5)
                    })
                    
                    research_query = f"What should I know before {action}ing on {platform}"
                    if context and context.get('topic'):
                        research_query += f" about {context.get('topic')}"
                    
                    research_queries = await self.research_module.generate_research_queries(
                        character_id, research_query
                    )
                    
                    if research_queries and len(research_queries) > 0:
                        research_results = await self.research_module.perform_research(
                            character_id, research_queries[0]
                        )
                        
                        if research_results and research_results.get("success", False):
                            await self.research_module.integrate_research_to_memory(
                                character_id, research_results
                            )
                            await self._broadcast_event(character_id, "social_research_completed", {
                                "query": research_queries[0][:100],
                                "findings_count": len(research_results.get("research_results", [])),
                                "platform": platform
                            })
                        else:
                            await self._broadcast_event(character_id, "social_research_failed", {
                                "query": research_queries[0][:100],
                                "error": research_results.get("error", "Unknown error") if research_results else "No results"
                            })
                else:
                    await self._broadcast_event(character_id, "social_research_skipped", {
                        "reason": "Low curiosity or not applicable",
                        "action": action
                    })
            
            # 4. GENERATE CONTENT IF NEEDED
            if not content and action in ["post", "reply", "comment"]:
                # Pass relevant memories and research results to content generation
                enhanced_context = context or {}
                enhanced_context["relevant_memories"] = [m.to_dict() for m in relevant_memories]
                enhanced_context["research_results"] = research_results
                
                content_result = await self._generate_social_content(
                    character,
                    platform,
                    action,
                    enhanced_context
                )
                
                if not content_result["success"]:
                    await self._broadcast_event(character_id, "social_content_generation_failed", {
                        "error": content_result.get("error", "Unknown error"),
                        "platform": platform,
                        "action": action
                    })
                    return content_result
                
                content = content_result["content"]
            
            # 5. EXECUTE THE PLATFORM ACTION - Keep existing action handlers
            execution_result = None
            
            if action == "post":
                # Handle media uploads if provided
                media_ids = []
                if media_paths and len(media_paths) > 0:
                    for media_path in media_paths:
                        media_result = await self.integrations_manager.upload_media(
                            character_id,
                            platform,
                            source=media_path,
                            **kwargs.get("media_options", {})
                        )
                        
                        if media_result["success"]:
                            media_ids.append(media_result["media_id"])
                        else:
                            return media_result
                
                # Create post
                execution_result = await self.integrations_manager.create_post(
                    character_id,
                    platform,
                    content=content,
                    media_ids=media_ids,
                    scheduled_time=scheduled_time,
                    **kwargs
                )
            
            elif action == "search":
                # Search for content
                actual_kwargs = kwargs.get("kwargs", {}) if isinstance(kwargs.get("kwargs"), dict) else kwargs
                execution_result = await self.integrations_manager.search_content(
                    character_id,
                    platform,
                    query=actual_kwargs.get("query", ""),
                    count=actual_kwargs.get("count", 20),
                    cursor=actual_kwargs.get("cursor"),
                    product=actual_kwargs.get("product", "Top"),
                )
            
            elif action == "get_feed" or action == "timeline" or action == "check_timeline":
                # Get platform feed
                actual_kwargs = kwargs.get("kwargs", {}) if isinstance(kwargs.get("kwargs"), dict) else kwargs
                execution_result = await self.integrations_manager.get_feed(
                    character_id,
                    platform,
                    count=actual_kwargs.get("count", 20)
                )
            
            elif action == "like" or action == "favorite":
                # Like content
                content_id = kwargs.get("content_id", None) or kwargs.get("tweet_id", None)

                execution_result = await self.integrations_manager.like_content(
                    character_id,
                    platform,
                    content_id=content_id,
                )
            
            elif action == "share" or action == "retweet":
                # Share/repost content
                content_id = kwargs.get("content_id", None) or kwargs.get("tweet_id", None)
                execution_result = await self.integrations_manager.share_content(
                    character_id,
                    platform,
                    content_id=content_id,
                )
            
            elif action == "comment" or action == "reply":
                content_id = kwargs.pop("content_id", None) or kwargs.pop("tweet_id", None)
                
                if not content_id:
                    return {"success": False, "error": "Missing content_id for reply action"}
                
                # Handle media for replies
                media_ids = []
                if media_paths and len(media_paths) > 0:
                    for media_path in media_paths:
                        media_result = await self.integrations_manager.upload_media(
                            character_id, 
                            platform,
                            source=media_path,
                            **kwargs.get("media_options", {})
                        )
                        
                        if media_result["success"]:
                            media_ids.append(media_result["media_id"])
                        else:
                            return media_result
                
                # Generate content if not provided
                if not content:
                    enhanced_context = context or {}
                    
                    # If we have tweet details (e.g. from check_mentions)
                    if "tweet_text" not in enhanced_context and platform == "twitter":
                        try:
                            # Get tweet details to include in reply
                            tweet_details = await self.integrations_manager.platform_adapters["twitter"].get_tweet(
                                character_id, content_id
                            )
                            
                            if tweet_details.get("success"):
                                tweet_data = tweet_details.get("tweet", {})
                                enhanced_context["tweet_text"] = tweet_data.get("text", "")
                                enhanced_context["author"] = tweet_data.get("user", {}).get("screen_name", "")
                        except Exception as e:
                            logger.warning(f"Error getting tweet details for reply: {e}")
                    
                    # Generate reply content
                    content_result = await self._generate_social_content(
                        character,
                        platform,
                        action,
                        enhanced_context
                    )
                    
                    if not content_result["success"]:
                        return content_result
                    
                    content = content_result["content"]
                
                # Clean up any reply_to in kwargs to avoid duplicate
                if "reply_to" in kwargs:
                    kwargs.pop("reply_to")
                
                # Create reply
                execution_result = await self.integrations_manager.create_post(
                    character_id,
                    platform,
                    content=content,
                    media_ids=media_ids,
                    reply_to=content_id
                )
            
            elif action == "delete":
                # Delete content
                execution_result = await self.integrations_manager.delete_content(
                    character_id,
                    platform,
                    content_id=kwargs.get("content_id") or kwargs.get("tweet_id"),
                    **kwargs
                )
            
            elif action == "get_mentions":
                # Get mentions
                actual_kwargs = kwargs.get("kwargs", {}) if isinstance(kwargs.get("kwargs"), dict) else kwargs
                execution_result = await self.integrations_manager.get_mentions(
                    character_id,
                    platform,
                    count=actual_kwargs.get("count", 20)
                )
            
            elif action == "get_recent_posts":
                # Get recent posts from existing social_posts collection
                try:
                    count = context.get("count", 20) if context else kwargs.get("count", 20)
                    
                    # Query database for recent posts by this character from social_posts collection
                    posts_collection = self.db.social_posts
                    recent_posts = await posts_collection.find({
                        "character_id": character_id,
                        "platform": platform,
                        "status": "published"  # Only get published posts
                    }).sort("published_at", -1).limit(count).to_list(length=count)
                    
                    # Format posts for response
                    formatted_posts = []
                    for post in recent_posts:
                        formatted_posts.append({
                            "content": post.get("content", ""),
                            "created_at": post.get("published_at") or post.get("created_at"),
                            "post_id": post.get("platform_post_id") or str(post.get("_id", "")),
                            "platform": post.get("platform", platform),
                            "character_id": post.get("character_id", character_id),
                            "url": post.get("url", ""),
                            "metrics": post.get("platform_metrics", {})
                        })
                    
                    execution_result = {
                        "success": True,
                        "posts": formatted_posts,
                        "count": len(formatted_posts),
                        "character_id": character_id,
                        "platform": platform
                    }
                    
                except Exception as e:
                    logger.error(f"Error getting recent posts: {e}")
                    execution_result = {
                        "success": False,
                        "error": f"Failed to get recent posts: {str(e)}",
                        "posts": []
                    }
            
            else:
                return {
                    "success": False,
                    "error": f"Unsupported action: {action}"
                }
            
            # 6. STORE ACTION RESULT IN MEMORY

            
            # Create context-aware result description
            if action == "reply" and context and context.get('tweet_text') and content:
                result_description = f"I replied on {platform} to @{context.get('author', 'user')}: {content}"
                result_description += f"\n(Replying to: {context.get('tweet_text', '')[:100]})"
            elif action in ["post", "comment"] and content:
                if context and context.get('topic'):
                    result_description = f"I {action}ed on {platform} about {context.get('topic')}: {content}"
                else:
                    result_description = f"I {action}ed on {platform}: {content}"
            elif execution_result and execution_result.get("success"):
                # Provide meaningful context for non-content actions
                if action == "search" and context and context.get('query'):
                    result_description = f"Search results for '{context.get('query')}' on {platform}"
                elif action == "check_timeline":
                    result_description = f"Reviewed timeline on {platform}"
                elif action == "check_mentions":
                    result_description = f"Checked mentions on {platform}"
                else:
                    result_description = f"Completed {action} on {platform}"
            else:
                result_description = f"I {action}ed on {platform} but encountered an issue: {execution_result.get('error', 'unknown error')}"
            
            action_memory = Memory(
                text=result_description,
                memory_type="social_action",
                importance=7,
                emotional_valence=character.current_state.get("mood", "neutral"),
                tags=[platform, action, context.get('topic', '') if context else '', "completion"] + ([context.get('author', '')] if action == "reply" and context else []),
                metadata={
                    "platform": platform,
                    "action": action,
                    "success": execution_result.get("success", False) if execution_result else False,
                    "research_triggered": should_research,
                    "autonomous": context.get("autonomous", False) if context else False
                }
            )
            await self.memory_manager.create_memory(character_id, action_memory)
            
            # Note: Posts are already stored in social_posts collection by the integrations manager
            
            await self._broadcast_event(character_id, "action_result_memory_created", {
                "result_description": result_description[:100],
                "platform": platform,
                "action": action
            })
            
            # 7. TRIGGER REFLECTION IF NEEDED
            should_reflect = False
            if execution_result and execution_result.get("success"):
                should_reflect = await self.reflection_module.should_reflect(character_id)
                if should_reflect:
                    await self.reflection_module.generate_reflection(character_id)
            
            # 8. UPDATE CHARACTER GROWTH
            interaction_data = {
                "message": f"I {action}ed on {platform}" + (f" about {context.get('topic')}" if context and context.get('topic') else ""),
                "response": result_description,
                "new_topics": bool(context and context.get('topic')),
                "platform_interaction": True,
                "platform": platform
            }
            
            # Process comprehensive human-like growth for social platform interaction
            growth_results = await self.growth_module.process_comprehensive_growth(
                character_id=character_id,
                interaction_type="social_platform",
                interaction_data={
                    **interaction_data,
                    "emotion_context": {
                        "event_type": "social_interaction",
                        "primary_emotion": "proud" if execution_result and execution_result.get("success") else "frustrated",
                        "intensity": 0.7,
                        "trigger": f"{platform}_{action}"
                    },
                    "other_party_id": f"{platform}_audience",
                    "memorable_moment": content if action in ["post", "reply"] and len(content or "") > 50 else None,
                    "habits_count_before": len(await self.growth_module.habit_system.get_active_habits(character_id)),
                    "goal_context": await self._get_dynamic_goal_context(character_id, execution_result, content),
                    "communication_style": {
                        "formality_level": context.get("formality_level", 0.5),
                        "emoji_usage": context.get("emoji_usage", 0.3),
                        "emotional_intensity": 0.6 if action == "post" else 0.4
                    }
                }
            )
            
            # Fallback to old method if new one fails
            if growth_results.get("error"):
                await self.growth_module.update_character_after_interaction(
                    character_id, interaction_data
                )
            
            # 9. UPDATE CHARACTER METRICS
            character.metrics[f"total_{platform}_actions"] = character.metrics.get(f"total_{platform}_actions", 0) + 1
            character.metrics[f"total_{action}_actions"] = character.metrics.get(f"total_{action}_actions", 0) + 1
            await self.update_character(character)
            
            # Return the execution result plus additional cognitive info
            if execution_result:
                execution_result["research_triggered"] = should_research
                execution_result["reflection_triggered"] = should_reflect

                if "actionable_tweets" in execution_result:
                    pass
                if "research_info" in execution_result:
                    pass
                return execution_result
            else:
                return {
                    "success": False,
                    "error": "Action execution failed",
                    "research_triggered": should_research,
                    "reflection_triggered": should_reflect
                }
                
        except Exception as e:
            await self._broadcast_event(character_id, "social_action_error", {
                "platform": platform,
                "action": action,
                "error": str(e)
            })
            logger.error(f"Error processing social action: {e}")
            return {
                "success": False,
                "error": f"Error processing social action: {str(e)}"
            }
    

    async def research_platform_topic(
        self,
        character_id: str,
        platform: str,
        topic: str,
        starting_query: str = None
    ) -> Dict[str, Any]:
        """
        Research a topic on a social platform for a character.
        Combines platform-specific research with deep analysis using Research Module.
        
        Args:
            character_id: Character ID
            platform: Platform name (twitter, instagram, etc.)
            topic: Topic to research
            starting_query: Optional starting query
            
        Returns:
            Combined research results with platform findings and deep insights
        """
        try:
            # Get character
            character = await self.get_character(character_id)
            if not character:
                return {"success": False, "error": "Character not found"}
            
            # 1. Perform platform-specific research through integrations manager
            platform_result = await self.integrations_manager.research_topic(
                character_id,
                platform,
                topic,
                starting_query
            )
            
            await self._broadcast_event(character_id, "platform_research_completed", {
                "success": platform_result.get("success", False),
                "platform": platform,
                "topic": topic,
                "findings_count": len(platform_result.get("findings", [])) if platform_result.get("success") else 0
            })
            
            if not platform_result.get("success"):
                return platform_result
            
            # 2. Use Research Module for deep analysis of platform findings
            # Prepare platform data as context
            research_context = {
                "platform": platform,
                "topic": topic,
                "platform_findings": platform_result.get("findings", []),
                "sources": platform_result.get("sources", []),
                "summary": platform_result.get("summary", ""),
                "raw_tweets": [source.get("key_info", "") for source in platform_result.get("sources", [])]
            }
            
            # Generate research queries based on platform findings
            research_query = f"Based on {platform} findings about {topic}, analyze: {platform_result.get('summary', '')}. Key points: {', '.join(platform_result.get('findings', [])[:3])}"
            
            await self._broadcast_event(character_id, "deep_research_starting", {
                "query": research_query[:200],
                "platform_findings_count": len(platform_result.get("findings", []))
            })
            
            queries = await self.research_module.generate_research_queries(
                character_id, research_query
            )
            
            # Perform deep research
            deep_results = None
            if queries and len(queries) > 0:
                # Pass platform context to research module
                deep_results = await self.research_module.perform_research(
                    character_id, 
                    queries[0],
                    context=research_context
                )
                
                if deep_results and deep_results.get("success"):
                    # Integrate deep research to memory
                    await self.research_module.integrate_research_to_memory(
                        character_id, deep_results
                    )
                    
                    await self._broadcast_event(character_id, "deep_research_completed", {
                        "success": True,
                        "insights_count": len(deep_results.get("research_results", []))
                    })
            
            # 3. Combine platform and deep research results
            combined_result = {
                "success": True,
                "topic": topic,
                "platform": platform,
                "findings": platform_result.get("findings", []),  # Keep original format
                "summary": platform_result.get("summary", ""),     # Keep original format
                "sources": platform_result.get("sources", []),     # Keep original format
                "deep_insights": deep_results.get("research_results", []) if deep_results else [],
                "enhanced_summary": self._create_enhanced_summary(platform_result, deep_results),
                "metadata": {
                    "platform_research": platform_result,
                    "deep_research": deep_results,
                    "research_depth": "enhanced" if deep_results else "platform_only",
                    "timestamp": datetime.now().isoformat()
                }
            }
            
            # Create comprehensive memory
            memory_text = f"I conducted comprehensive research about '{topic}' on {platform}. "
            
            # Add platform findings
            if platform_result.get("findings"):
                memory_text += f"Platform findings: {', '.join(platform_result.get('findings', [])[:2])}. "
            
            # Add deep insights
            if deep_results and deep_results.get("research_results"):
                insights = [r.get("insight", "") for r in deep_results.get("research_results", [])[:2] if r.get("insight")]
                if insights:
                    memory_text += f"Deep analysis revealed: {'. '.join(insights)}. "
            
            memory_text += f"Summary: {combined_result['enhanced_summary']}"
            
            memory = Memory(
                text=memory_text,
                memory_type="research",
                importance=8,  # Higher importance for comprehensive research
                tags=[platform, "research", topic, "deep_analysis", "comprehensive"],
                metadata=combined_result
            )
            
            await self.memory_manager.create_memory(character_id, memory)
            
            await self._broadcast_event(character_id, "research_completed", {
                "success": True,
                "platform": platform,
                "topic": topic,
                "total_findings": len(platform_result.get("findings", [])),
                "deep_insights": len(deep_results.get("research_results", [])) if deep_results else 0,
                "research_type": "comprehensive"
            })
            
            return combined_result
            
        except Exception as e:
            await self._broadcast_event(character_id, "research_error", {
                "platform": platform,
                "topic": topic,
                "error": str(e)
            })
            logger.error(f"Error in enhanced platform research: {e}")
            return {"success": False, "error": f"Research error: {str(e)}"}

    def _create_enhanced_summary(self, platform_result: Dict[str, Any], deep_results: Dict[str, Any] = None) -> str:
        """Create an enhanced summary combining platform and deep research results."""
        try:
            summary_parts = []
            
            # Start with platform summary
            platform_summary = platform_result.get("summary", "")
            if platform_summary:
                summary_parts.append(platform_summary)
            
            # Add deep insights if available
            if deep_results and deep_results.get("research_results"):
                insights = [r.get("insight", "") for r in deep_results.get("research_results", []) if r.get("insight")]
                if insights:
                    deep_summary = f"Deep analysis reveals: {'. '.join(insights[:3])}"
                    summary_parts.append(deep_summary)
            
            return ". ".join(summary_parts) if summary_parts else "Research completed with platform findings."
            
        except Exception as e:
            logger.warning(f"Error creating enhanced summary: {e}")
            return platform_result.get("summary", "Research completed.")

    async def connect_social_platform(
        self,
        character_id: str,
        platform: str,
        credentials: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Connect a character to a social media platform.
        
        Args:
            character_id: Character ID
            platform: Platform name (twitter, instagram, etc.)
            credentials: Platform credentials
            
        Returns:
            Connection result with success status
        """
        try:
            # Validate character exists
            logger.info(f"connect_social_platform: looking for character_id={character_id}")
            character = await self.get_character(character_id)
            logger.info(f"connect_social_platform: character found = {character is not None}")
            
            if not character:
                logger.error(f"connect_social_platform: Character not found for ID {character_id}")
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            # Connect through integrations manager
            connection_result = await self.integrations_manager.connect_platform(
                character_id,
                platform,
                credentials
            )
        
            if connection_result.get("success", False):
                await self._broadcast_event(character_id, "platform_connected", {
                    "platform": platform,
                    "character_id": character_id,
                    "connection_details": {
                        "account_info": connection_result.get("username", {}),
                    }
                })

            return connection_result
            
        except Exception as e:
            await self._broadcast_event(character_id, "platform_connection_error", {
                "character_id": character_id,
                "platform": platform,
                "error": str(e)
            })
            logger.error(f"Error connecting character to platform: {e}")
            return {
                "success": False,
                "error": f"Error connecting to platform: {str(e)}"
            }
    
    async def disconnect_social_platform(
        self,
        character_id: str,
        platform: str
    ) -> Dict[str, Any]:
        """
        Disconnect a character from a social media platform.
        
        Args:
            character_id: Character ID
            platform: Platform name (twitter, instagram, etc.)
            
        Returns:
            Disconnection result with success status
        """
        try:
            # Validate character exists
            character = await self.get_character(character_id)
            
            if not character:
                return {
                    "success": False,
                    "error": "Character not found"
                }
            
            # Disconnect through integrations manager
            return await self.integrations_manager.disconnect_platform(
                character_id,
                platform
            )
            
        except Exception as e:
            logger.error(f"Error disconnecting character from platform: {e}")
            return {
                "success": False,
                "error": f"Error disconnecting from platform: {str(e)}"
            }
    
    async def get_social_posts(
        self,
        character_id: str = None,
        platform: str = None,
        status: str = None,
        limit: int = 20,
        offset: int = 0,
        user_id: str = None,
        sort_by: str = "created_at",
        sort_order: str = "desc"
    ) -> Dict[str, Any]:
        try:
            # Build query
            query = {}
            logger.debug(f"get_social_posts called with character_id={character_id}, user_id={user_id}")
            
            if character_id:
                # Specific character posts
                query["character_id"] = character_id
            elif user_id:
                # All posts for user's characters
                user_characters = await self.db.characters.find(
                    {"owner_id": user_id}
                ).to_list(length=None)
                # Use character_id field instead of _id for social posts matching
                character_ids = [char.get("character_id", str(char["_id"])) for char in user_characters]
                logger.debug(f"User {user_id} has characters: {character_ids}")
                
                if character_ids:
                    query["character_id"] = {"$in": character_ids}
                else:
                    # User has no characters, return empty result
                    logger.debug(f"User {user_id} has no characters")
                    return {
                        "success": True,
                        "posts": [],
                        "total": 0,
                        "limit": limit,
                        "offset": offset
                    }
            else:
                # If neither character_id nor user_id provided, return empty for safety
                logger.debug("No character_id or user_id provided")
                return {
                    "success": True,
                    "posts": [],
                    "total": 0,
                    "limit": limit,
                    "offset": offset
                }
            
            if platform:
                query["platform"] = platform
            
            if status:
                query["status"] = status
            
            logger.debug(f"Social posts query: {query}")
            
            # Determine sort direction
            sort_direction = -1 if sort_order.lower() == "desc" else 1
            
            # Get posts from database
            posts = await self.db.social_posts.find(query).sort(
                sort_by, sort_direction
            ).skip(offset).limit(limit).to_list(length=limit)
            
            # Convert MongoDB objects to JSON-serializable format
            serialized_posts = []
            for post in posts:
                # Derin kopya oluştur (orijinal nesneyi değiştirmemek için)
                serialized_post = {}
                
                # Her alanı işle
                for key, value in post.items():
                    # ObjectId'yi string'e dönüştür
                    if key == "_id" or isinstance(value, ObjectId):
                        serialized_post[key] = str(value)
                    # Datetime nesnelerini ISO string'e dönüştür
                    elif isinstance(value, datetime):
                        serialized_post[key] = value.isoformat()
                    # Diğer değerleri olduğu gibi kopyala
                    else:
                        serialized_post[key] = value
                        
                serialized_posts.append(serialized_post)
            # Count total posts matching query
            total_count = await self.db.social_posts.count_documents(query)
            
            return {
                "success": True,
                "posts": serialized_posts,
                "total": total_count,
                "limit": limit,
                "offset": offset
            }
            
        except Exception as e:
            logger.error(f"Error getting social posts: {e}")
            return {
                "success": False,
                "error": f"Error retrieving posts: {str(e)}"
            }

    async def _check_rate_limit(self, character_id: str) -> bool:
        """Check if character can generate content based on rate limiting."""
        import time
        
        current_time = time.time()
        last_generation = self._rate_limiter.get(character_id, 0)
        
        if current_time - last_generation < self._min_generation_interval:
            return False
        
        self._rate_limiter[character_id] = current_time
        return True

    async def _validate_platform_constraints(self, platform: str, content: str, action: str) -> Dict[str, Any]:
        """Validate content against platform-specific constraints."""
        constraints = {
            "twitter": {"max_length": 280, "allow_hashtags": True, "allow_mentions": True},
            "instagram": {"max_length": 2200, "allow_hashtags": True, "allow_mentions": True},
            "facebook": {"max_length": 5000, "allow_hashtags": False, "allow_mentions": True}
        }
        
        platform_rules = constraints.get(platform, {"max_length": 500, "allow_hashtags": True, "allow_mentions": True})
        
        errors = []
        warnings = []
        
        # Check length
        if len(content) > platform_rules["max_length"]:
            errors.append(f"Content exceeds {platform} limit of {platform_rules['max_length']} characters")
        
        # Check hashtags
        if not platform_rules["allow_hashtags"] and "#" in content:
            warnings.append(f"Hashtags may not be supported on {platform}")
        
        # Check mentions
        if not platform_rules["allow_mentions"] and "@" in content:
            warnings.append(f"Mentions may not be supported on {platform}")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings,
            "platform_rules": platform_rules
        }

    async def _generate_social_content(
        self,
        character: Character,
        platform: str,
        action: str,
        context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """
        Generate social media content based on character personality using full character algorithm.
        
        Args:
            character: Character object
            platform: Social platform (twitter, instagram, etc.)
            action: Action type (post, reply, etc.)
            context: Optional contextual information
            
        Returns:
            Generated content
        """
        try:
            context = context or {}
            character_id = character.id
            
            # Rate limiting check
            if not await self._check_rate_limit(character_id):
                return {
                    "success": False,
                    "error": "Rate limit exceeded - please wait before generating more content"
                }
            
            # Use semaphore for concurrency control
            async with self._content_generation_semaphore:
                # İlk başta custom_link değişkenini tanımla
                custom_link = None
                
                # 1. Get complete behavior settings from active behavior plan
                behavior_settings = {}
                global_settings = {}
                action_settings = {}
                
                try:
                    # Find active behaviors for this character and platform
                    active_behaviors = await self.db.behaviors.find({
                        "character_id": character_id,
                        "platform": platform,
                        "status": "active"
                    }).sort("created_at", -1).limit(1).to_list(length=1)
                    
                    if active_behaviors:
                        behavior = active_behaviors[0]
                        behavior_plan = behavior.get("plan", {})
                        
                        # Get global settings first
                        if "global_settings" in behavior_plan:
                            global_settings = behavior_plan["global_settings"]
                            behavior_settings.update(global_settings)
                        
                        # Then look for action-specific settings
                        for action_item in behavior_plan.get("actions", []):
                            if action_item.get("type") == action or (action == "reply" and action_item.get("type") in ["check_timeline", "check_mentions"]):
                                action_settings = action_item.get("parameters", {})
                                behavior_settings.update(action_settings)
                        
                        logger.info(f"Found behavior settings for {character_id} on {platform}: {list(behavior_settings.keys())}")
                    else:
                        logger.info(f"No active behavior found for {character_id} on {platform}")
                except Exception as e:
                    logger.warning(f"Error getting behavior settings: {e}")
            
            # 2. Skip intent memory creation - it's not useful
            # We'll create the actual content memory after generation
            
            # 3. Retrieve relevant memories
            memory_query = f"Platform: {platform}. Action: {action}"
            if action == "reply" and context.get('tweet_text'):
                memory_query += f". Replying to: {context['tweet_text'][:100]}"
            elif context.get('topic'):
                memory_query += f". Topic: {context['topic']}"
                
            relevant_memories = await self.memory_manager.retrieve_memories_by_relevance(
                character_id,
                memory_query,
                limit=15
            )
            
            await self._broadcast_event(character_id, "content_relevant_memories_retrieved", {
                "memory_count": len(relevant_memories),
                "query": memory_query[:100],
                "platform": platform
            })
            
            # 4. Check if research should be triggered
            research_results = None
            should_research = await self.research_module.should_research(
                character_id,
                f"Creating {platform} content about {context.get('topic', 'current events')}",
                character.current_state.get("curiosity_level", 0.5)
            )
            
            if should_research:
                topic = context.get('topic', 'current events')
                if action == "reply" and context.get('tweet_text'):
                    topic = f"Replying to: {context['tweet_text'][:100]}"
                    
                research_queries = await self.research_module.generate_research_queries(
                    character_id, 
                    f"What should I {action} about {topic} on {platform}?"
                )
                
                if research_queries and len(research_queries) > 0:
                    research_results = await self.research_module.perform_research(character_id, research_queries[0])
                    
                    if research_results and research_results.get("success", False):
                        await self.research_module.integrate_research_to_memory(character_id, research_results)
                        await self._broadcast_event(character_id, "content_research_completed", {
                            "query": research_queries[0][:100],
                            "findings_count": len(research_results.get("research_results", [])),
                            "platform": platform
                        })
                    else:
                        await self._broadcast_event(character_id, "content_research_failed", {
                            "query": research_queries[0][:100],
                            "error": research_results.get("error", "Unknown error") if research_results else "No results"
                        })
            else:
                await self._broadcast_event(character_id, "content_research_skipped", {
                    "reason": "Low curiosity or not applicable",
                    "platform": platform
                })
            
            # 5. Build context from platform specifics and behavior settings
            platform_specifics = {
                "twitter": {
                    "max_length": 280,
                    "features": "hashtags, mentions, emojis"
                },
                "instagram": {
                    "max_length": 2200,
                    "features": "hashtags, emojis, descriptive"
                },
                "facebook": {
                    "max_length": 5000,
                    "features": "links, tags, events"
                }
            }
            
            # Get default platform info
            platform_info = platform_specifics.get(platform, {
                "max_length": 500,
                "features": "basic formatting"
            })
            
            # Apply behavior settings
            if "max_length" in behavior_settings:
                platform_info["max_length"] = behavior_settings["max_length"]
            
            # Create context for response planning
            content_context = f"Platform: {platform}, Action: {action}\n"
            
            if action == "reply" and context.get('tweet_text'):
                content_context += f"Replying to: @{context.get('author', 'user')}: {context.get('tweet_text', '')}\n"
            
            content_context += f"Topic: {context.get('topic', 'general')}\n"
            
            # Add behavior settings to context
            if behavior_settings:
                content_context += f"\nBEHAVIOR INSTRUCTIONS:\n"
                
                # Prompt summary'yi vurgulayalım
                if "prompt_summary" in global_settings:
                    content_context += f"MAIN OBJECTIVE: {global_settings['prompt_summary']}\n\n"
                
                # Temel davranış ayarlarını ekleyelim
                content_context += f"STYLE SETTINGS:\n"
                if "tone" in behavior_settings:
                    content_context += f"- Tone: {behavior_settings['tone']}\n"
                if "emoji_usage" in behavior_settings:
                    content_context += f"- Emoji usage level: {behavior_settings['emoji_usage']}\n"
                    if behavior_settings.get("emoji_usage") not in ["none", "off", "disabled"] and "suggested_emojis" in behavior_settings:
                        # Önerilen emojileri ekle
                        suggested_emojis = behavior_settings.get("suggested_emojis", [])
                        if isinstance(suggested_emojis, list) and len(suggested_emojis) > 0:
                            content_context += f"- Suggested emojis: {' '.join(suggested_emojis)}\n"
                        elif isinstance(suggested_emojis, str):
                            content_context += f"- Suggested emojis: {suggested_emojis}\n"
                if "formality_level" in behavior_settings:
                    content_context += f"- Formality: {behavior_settings['formality_level']}\n"
                if "voice_characteristics" in behavior_settings:
                    content_context += f"- Voice: {behavior_settings['voice_characteristics']}\n"
                
                # Platform özel ayarları ekleyelim
                content_context += f"\nPLATFORM SPECIFICS:\n"
                content_context += f"- Maximum length: {platform_info['max_length']} characters\n"
                if "include_hashtags" in behavior_settings:
                    content_context += f"- Use hashtags: {behavior_settings['include_hashtags']}\n"
                    if behavior_settings.get("include_hashtags") and "topic_focus" in behavior_settings:
                        # Topic focus'dan hashtag önerileri
                        topics = behavior_settings["topic_focus"]
                        if isinstance(topics, list):
                            suggested_hashtags = [f"#{topic.replace(' ', '')}" for topic in topics[:3]]
                            content_context += f"- Suggested hashtags: {', '.join(suggested_hashtags)}\n"
                
                # Action özel ayarları ekleyelim
                if action == "reply" and "reply_strategy" in behavior_settings:
                    content_context += f"\nREPLY STRATEGY:\n{behavior_settings['reply_strategy']}\n"
                
                # Topic focus ve content preferences ekleyelim
                if "topic_focus" in behavior_settings:
                    topics = behavior_settings["topic_focus"]
                    if isinstance(topics, list):
                        content_context += f"\nFOCUS TOPICS: {', '.join(topics)}\n"
                    else:
                        content_context += f"\nFOCUS TOPIC: {topics}\n"
                
                # Content preferences ve özel talimatları ekleyelim
                if "content_preferences" in behavior_settings:
                    prefs = behavior_settings["content_preferences"]
                    content_context += f"\nCONTENT PREFERENCES:\n"
                    for key, value in prefs.items():
                        content_context += f"- {key}: {value}\n"
                
                # User-specific custom instructions (global_settings içinde olabilir)
                if "custom_instructions" in global_settings:
                    content_context += f"\nSPECIAL INSTRUCTIONS:\n{global_settings['custom_instructions']}\n"
            
            # 6. Generate response plan using planning module 
            # (similar to process_message but adapted for social content)
            response_plan = await self.planning_module.generate_response_plan(
                character_id,
                content_context,
                [memory.to_dict() for memory in relevant_memories],
                research_results,
                message_type="social_post" 
            )
            
            # 7. Generate final response using the planning module
            content = await self.planning_module.generate_final_response(
                character_id,
                content_context,
                response_plan
            )
            
            # 8. Apply human imperfections if enabled
            if character.current_state.get("simulate_imperfections", True):
                content = await self.growth_module.simulate_human_imperfection(character_id, content)
            
            # 9. Clean content
            content = content.strip().strip('"\'')
            

            # 12. Store as memory with context
            memory_text = f"I {action}ed on {platform}: {content}"
            if context and context.get('topic'):
                memory_text = f"I {action}ed on {platform} about {context.get('topic')}: {content}"
            elif action == "reply" and context and context.get('tweet_text'):
                memory_text = f"I replied on {platform} to '@{context.get('author', 'user')}': {content}"
                # Preserve more context from original tweet (up to 300 chars instead of 100)
                original_text = context.get('tweet_text', '')
                if len(original_text) > 300:
                    original_text = original_text[:297] + "..."
                memory_text += f"\n(Original: {original_text})"
            
            post_memory = Memory(
                text=memory_text,
                memory_type="action",
                importance=6,
                tags=[tag for tag in [platform, action, context.get('topic'), context.get('author') if action == "reply" else None] if tag],
                metadata={
                    "research_triggered": should_research,
                    "plan": response_plan.get("plan", ""),
                    "behavior_settings": behavior_settings,
                    "original_context": context
                }
            )
            
            await self.memory_manager.create_memory(character_id, post_memory)
            
            # 13. Check if reflection should be triggered
            should_reflect = await self.reflection_module.should_reflect(character_id)
            if should_reflect:
                # Trigger reflection in background
                await self.reflection_module.generate_reflection(character_id)
            
            # 14. Update character state based on this action
            interaction_data = {
                "message": f"Creating {platform} content",
                "response": content,
                "new_topics": False,
                "unanswered_questions": 0
            }
            
            # Extract research summary for growth processing
            platform_research_summary = None
            if research_results and research_results.get("success", False):
                research_items = research_results.get("research_results", [])
                if research_items:
                    # Create summary from research insights
                    insights = [item.get("insight", "") for item in research_items[:3] if item.get("insight")]
                    platform_research_summary = ". ".join(insights) if insights else None
            
            # Process comprehensive human-like growth for research platform interaction
            growth_results = await self.growth_module.process_comprehensive_growth(
                character_id=character_id,
                interaction_type="content_generation",
                interaction_data={
                    **interaction_data,
                    "emotion_context": {
                        "event_type": "content_creation" if not should_research else "research_based_creation",
                        "primary_emotion": "curious" if should_research else "creative",
                        "intensity": 0.8,
                        "trigger": "content_completion"
                    },
                    "belief_challenge": {
                        "topic": context.get('topic', 'general'),
                        "evidence": platform_research_summary,
                        "credibility": 0.7
                    } if platform_research_summary else None,
                    "memorable_moment": f"Created {action} content on {platform}" + (f" about {context.get('topic', '')}" if context.get('topic') else "")
                }
            )
            
            # Fallback to old method if new one fails
            if growth_results.get("error"):
                await self.growth_module.update_character_after_interaction(character_id, interaction_data)
            
            # 15. Add custom link if provided
            if custom_link:
                content = content.rstrip() + "\n" + custom_link
                # Check length constraint again with link included
                max_length = platform_info["max_length"]
                if len(content) > max_length:
                    content = content[:max_length]
            
            # 16. Final platform validation
            
            validation_result = await self._validate_platform_constraints(platform, content, action)
            if not validation_result["valid"]:
                logger.warning(f"Content validation failed: {validation_result['errors']}")
                # Try to auto-fix length issues
                """
                if any("exceeds" in error for error in validation_result["errors"]):
                    max_allowed = validation_result["platform_rules"]["max_length"]
                    content = content[:max_allowed-3] + "..." if len(content) > max_allowed else content
                    logger.info(f"Auto-truncated content to {len(content)} characters")
                """
            # 17. Update metrics
            character.metrics["total_social_posts"] = character.metrics.get("total_social_posts", 0) + 1
            await self.update_character(character)
            
            await self._broadcast_event(character_id, "social_content_generation_completed", {
                "success": True,
                "content_preview": content[:100],
                "content_length": len(content),
                "platform": platform,
                "action": action,
                "research_triggered": should_research,
                "reflection_triggered": should_reflect,
                "validation_warnings": validation_result.get("warnings", [])
            })
            
            return {
                "success": True,
                "content": content,
                "research_triggered": should_research,
                "reflection_triggered": should_reflect,
                "validation_result": validation_result
            }
            
        except Exception as e:
            await self._broadcast_event(character_id, "social_content_generation_error", {
                "platform": platform,
                "action": action,
                "error": str(e)
            })
            logger.error(f"Error generating social content: {e}")
            return {
                "success": False,
                "error": f"Error generating content: {str(e)}"
            }
        

    async def add_knowledge(
        self,
        character_id: str,
        content: str,
        source: str = "user_provided",
        importance: int = 8,
        tags: List[str] = None
    ) -> Dict[str, Any]:
        """
        Add external knowledge to a character's memory.
        
        Args:
            character_id: Character ID
            content: Knowledge content
            source: Source of the knowledge
            importance: Importance level (1-10)
            tags: Optional tags for categorizing the knowledge
            
        Returns:
            Result dictionary
        """
        try:
            # Character'ı kontrol et
            character = await self.get_character(character_id)
            if not character:
                await self._broadcast_event(character_id, "knowledge_addition_failed", {
                    "error": "Character not found",
                    "character_id": character_id
                })
                return {"success": False, "error": "Character not found"}
            
            await self._broadcast_event(character_id, "character_validated", {
                "character_id": character_id,
                "character_name": character.bio.get("name", "Unknown")
            })
            
            # Knowledge memory oluştur
            memory = Memory(
                text=content,
                memory_type="knowledge",
                importance=importance,
                emotional_valence="neutral",
                tags=tags or ["knowledge", "external_data", source],
                confidence=0.95,
                metadata={
                    "source": source,
                    "added_at": datetime.now().isoformat(),
                    "manually_added": True
                }
            )
            
            # Memory olarak kaydet
            memory_id = await self.memory_manager.create_memory(character_id, memory)
            
            await self._broadcast_event(character_id, "knowledge_memory_created", {
                "memory_id": memory_id,
                "character_id": character_id
            })
            
            """
            # Refleksiyon oluştur
            reflection_text = f"I learned new information: {content}"
            
            reflection = Memory(
                text=reflection_text,
                memory_type="reflection",
                importance=7,
                emotional_valence="positive",
                tags=["learning", "knowledge_integration"],
                metadata={
                    "source": source,
                    "knowledge_memory_id": memory_id,
                    "added_at": datetime.now().isoformat()
                }
            )
            
            await self.memory_manager.create_memory(character_id, reflection)

            await self._broadcast_event(character_id, "knowledge_added", {
                "memory_id": memory_id,
                "character_id": character_id,
                "content": content,
                "source": source,
                "reflection_created": True
            })
            """
            return {
                "success": True,
                "memory_id": memory_id,
                "message": "Knowledge successfully added to character memory"
            }
            
        except Exception as e:
            await self._broadcast_event(character_id, "knowledge_addition_error", {
                "character_id": character_id,
                "error": str(e)
            })
            logger.error(f"Error adding knowledge to character: {e}")
            return {"success": False, "error": f"Failed to add knowledge: {str(e)}"}

    async def list_knowledge(
        self,
        character_id: str,
        query: Optional[str] = None,
        tags: Optional[List[str]] = None,
        limit: int = 20,
        offset: int = 0
    ) -> Dict[str, Any]:
        """
        List knowledge items from a character's memory.
        
        Args:
            character_id: Character ID
            query: Optional search query to filter knowledge
            tags: Optional tags to filter by
            limit: Number of items to retrieve
            offset: Offset for pagination
            
        Returns:
            Dictionary with knowledge items
        """
        try:
            # Character'ı kontrol et
            character = await self.get_character(character_id)
            if not character:
                return {"success": False, "error": "Character not found"}
            
            # Filtreleme koşullarını oluştur
            filter_conditions = {
                "character_id": character_id,
                "memory_type": "knowledge"
            }
            
            # Eğer tags filtrelemesi varsa
            if tags and len(tags) > 0:
                filter_conditions["tags"] = {"$in": tags}
            
            # Eğer text araması varsa
            if query:
                # Basit metin araması
                filter_conditions["text"] = {"$regex": query, "$options": "i"}
            
            # Knowledge memories'i getir
            memories = await self.db.memories.find(filter_conditions).sort(
                "created_at", -1
            ).skip(offset).limit(limit).to_list(length=limit)
            
            # Total count hesapla
            total_count = await self.db.memories.count_documents(filter_conditions)
            
            # Memory'leri serialize et
            serialized_memories = []
            for memory in memories:
                memory_item = {
                    "memory_id": memory["_id"],
                    "content": memory["text"],
                    "importance": memory["importance"],
                    "tags": memory["tags"],
                    "created_at": memory["created_at"].isoformat() if isinstance(memory["created_at"], datetime) else memory["created_at"],
                    "source": memory.get("metadata", {}).get("source", "unknown"),
                    "manually_added": memory.get("metadata", {}).get("manually_added", False)
                }
                serialized_memories.append(memory_item)
            
            return {
                "success": True,
                "items": serialized_memories,
                "total": total_count,
                "limit": limit,
                "offset": offset
            }
            
        except Exception as e:
            logger.error(f"Error listing knowledge for character: {e}")
            return {"success": False, "error": f"Failed to list knowledge: {str(e)}"}

    async def get_knowledge_item(
        self,
        character_id: str,
        memory_id: str
    ) -> Dict[str, Any]:
        """
        Get a specific knowledge item from a character's memory.
        
        Args:
            character_id: Character ID
            memory_id: Memory ID of the knowledge item
            
        Returns:
            Knowledge item details
        """
        try:
            # Character'ı kontrol et
            character = await self.get_character(character_id)
            if not character:
                return {"success": False, "error": "Character not found"}
            
            # Memory'i getir
            memory = await self.db.memories.find_one({
                "_id": memory_id,
                "character_id": character_id,
                "memory_type": "knowledge"
            })
            
            if not memory:
                return {"success": False, "error": "Knowledge item not found"}
            
            # Memory'i serialize et
            memory_item = {
                "memory_id": memory["_id"],
                "content": memory["text"],
                "importance": memory["importance"],
                "tags": memory["tags"],
                "created_at": memory["created_at"].isoformat() if isinstance(memory["created_at"], datetime) else memory["created_at"],
                "source": memory.get("metadata", {}).get("source", "unknown"),
                "manually_added": memory.get("metadata", {}).get("manually_added", False)
            }
            
            return {
                "success": True,
                "memory_id": memory_id,
                "content": memory["text"],
                "item": memory_item
            }
            
        except Exception as e:
            logger.error(f"Error getting knowledge item: {e}")
            return {"success": False, "error": f"Failed to get knowledge item: {str(e)}"}

    async def delete_knowledge_item(
        self,
        character_id: str,
        memory_id: str
    ) -> Dict[str, Any]:
        """
        Delete a specific knowledge item from a character's memory.
        
        Args:
            character_id: Character ID
            memory_id: Memory ID of the knowledge item to delete
            
        Returns:
            Deletion result
        """
        try:
            # Character'ı kontrol et
            character = await self.get_character(character_id)
            if not character:
                await self._broadcast_event(character_id, "knowledge_deletion_failed", {
                    "error": "Character not found",
                    "character_id": character_id
                })
                return {"success": False, "error": "Character not found"}
            
            # Memory'i kontrol et
            memory = await self.db.memories.find_one({
                "_id": memory_id,
                "character_id": character_id,
                "memory_type": "knowledge"
            })
            
            if not memory:
                return {"success": False, "error": "Knowledge item not found"}
            
            # Memory'i sil
            result = await self.db.memories.delete_one({
                "_id": memory_id,
                "character_id": character_id
            })
            
            if result.deleted_count == 0:
                return {"success": False, "error": "Failed to delete knowledge item"}
            
            # İlişkili refleksiyonları da sil
            await self.db.memories.delete_many({
                "character_id": character_id,
                "metadata.knowledge_memory_id": memory_id
            })
            
            return {
                "success": True,
                "message": "Knowledge item successfully deleted"
            }
            
        except Exception as e:
            await self._broadcast_event(character_id, "knowledge_deletion_error", {
                "character_id": character_id,
                "memory_id": memory_id,
                "error": str(e)
            })
            logger.error(f"Error deleting knowledge item: {e}")
            return {"success": False, "error": f"Failed to delete knowledge item: {str(e)}"}
        
    async def _get_character_behavior_settings(
        self, 
        character_id: str,
        platform: str,
        action_type: str = None
    ) -> Dict[str, Any]:
        """
        Get behavior settings for a character on a platform.
        
        Args:
            character_id: Character ID
            platform: Platform name
            action_type: Optional specific action type to get settings for
            
        Returns:
            Dictionary of behavior settings
        """
        try:
            # Get active behaviors
            active_behaviors = await self.db.behaviors.find({
                "character_id": character_id,
                "status": "active",
                "platform": platform
            }).sort("created_at", -1).limit(1).to_list(length=1)
            
            if not active_behaviors:
                return {}
            
            behavior = active_behaviors[0]
            
            # Collect all settings
            settings = {}
            
            # Global settings
            if "global_settings" in behavior.get("plan", {}):
                settings.update(behavior["plan"]["global_settings"])
            
            # Action specific settings
            if action_type:
                for action in behavior.get("plan", {}).get("actions", []):
                    if action.get("type") == action_type:
                        settings.update(action.get("parameters", {}))
                        break
            else:
                # Collect settings from all actions if no specific action requested
                for action in behavior.get("plan", {}).get("actions", []):
                    if "parameters" in action:
                        # Avoid overwriting existing settings
                        for key, value in action["parameters"].items():
                            if key not in settings:
                                settings[key] = value
            
            return settings
            
        except Exception as e:
            logger.error(f"Error getting behavior settings: {e}")
            return {}

    async def get_character_count(self):
        """Get total character count for health check."""
        try:
            return await self.db.characters.count_documents({})
        except Exception as e:
            raise Exception(f"Character count failed: {e}")

    async def get_character_count_for_user(self, user_id: str) -> int:
        """
        Get character count for a specific user.
        
        Args:
            user_id: User ID to count characters for
            
        Returns:
            Number of characters owned by the user
        """
        try:
            count = await self.db.characters.count_documents({"owner_id": user_id})
            return count
        except Exception as e:
            logger.error(f"Error getting character count for user {user_id}: {e}")
            return 0
        
    async def search_knowledge(self, character_id: str, query: str, limit: int = None, offset: int = 0, tags: str = None) -> List[Dict[str, Any]]:
        """
        Search for knowledge items in a character's memory.
        
        Args:
            character_id: Character ID
            query: Search query
            limit: Maximum number of results to return (None for all results)
            
        Returns:
            List of matching knowledge items
        """
        try:
            db = self.db
            memories_collection = db.memories
            

            db_query = {"character_id": character_id}
            

            if query:
                db_query["text"] = {"$regex": query, "$options": "i"}
            
            if tags:
                tag_list = [tag.strip() for tag in tags.split(",")]
                db_query["tags"] = {"$in": tag_list}
            
            total = await memories_collection.count_documents(db_query)
            
            # Handle limit being None (return all results)
            if limit is None:
                items = await memories_collection.find(db_query).sort("timestamp", -1).skip(offset).to_list(length=None)
            else:
                items = await memories_collection.find(db_query).sort("timestamp", -1).skip(offset).limit(limit).to_list(length=limit)
            
            def format_datetime(dt):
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
            
            formatted_items = []
            for item in items:
                # Handle metadata properly - it might be a dict or not exist
                metadata = item.get("metadata", {})
                if isinstance(metadata, dict):
                    source = metadata.get("source", "unknown")
                else:
                    source = "unknown"
                
                formatted_items.append({
                    "memory_id": str(item.get("id", "")),
                    "content": item.get("text", ""),
                    "source": source,
                    "importance": item.get("importance", 5),
                    "tags": item.get("tags", []),
                    "timestamp": format_datetime(item.get("timestamp")),
                    "character_id": item.get("character_id", "")
                })
            
            return {
                "success": True,
                "items": formatted_items,
                "total": total,
                "limit": limit if limit is not None else total,
                "offset": offset,
                "error": None
                }
        except Exception as e:
            logger.error(f"Error searching knowledge: {e}")
            return {
                "success": False,
                "error": str(e)
            }