#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Reflection Module for the AI Character Agent System.
Periodically synthesizes recent interactions into higher-level reflections.
"""

import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Union

from ..memory import Memory
from utils.logger import get_logger
from utils.character_lookup import find_character_flexible

logger = get_logger(__name__)

class ReflectionModuleError(Exception):
    """Base exception for Reflection Module errors."""
    pass

class ReflectionModuleInitError(ReflectionModuleError):
    """Reflection Module initialization error."""
    pass

class ReflectionModule:
    """
    Handles the generation of reflections based on memories and experiences.
    Synthesizes patterns across multiple interactions to form beliefs and preferences.
    """
    
    def __init__(self, db_client, llm_service, memory_manager):
        """
        Initialize the reflection module.
        
        Args:
            db_client: MongoDB client
            llm_service: LLM service for text generation
            memory_manager: Memory manager for retrieving and storing memories
        """
        try:
            
            self.db = db_client
            self.llm_service = llm_service
            self.memory_manager = memory_manager
            self.reflection_triggers = {
                "volume": 20,       # Number of new memories before triggering
                "time": 24,         # Hours before triggering
                "impact": 8.0       # Sum of importance scores before triggering
            }
            
            logger.debug("Reflection Module successfully initialized")
            
        except ReflectionModuleInitError as e:
            logger.error(f"Reflection Module initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Reflection Module initialization failed: {str(e)}")
            raise ReflectionModuleInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def should_reflect(self, character_id: str) -> bool:
        """
        Determine if a reflection should be triggered for a character.
        Checks various triggers like volume, time, and impact.
        
        Args:
            character_id: Character ID
            
        Returns:
            Boolean indicating if reflection should be triggered
        """
        try:
            # Get character data to check last reflection time
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return False
            
            last_reflection_time = character.get("current_state", {}).get("last_reflection_time")
            
            # Time-based trigger
            if last_reflection_time:
                time_since_reflection = datetime.now() - last_reflection_time
                if time_since_reflection > timedelta(hours=self.reflection_triggers["time"]):
                    logger.debug(f"Time-based reflection trigger for character {character_id}")
                    return True
            else:
                # If no reflection has ever been done, trigger one
                logger.debug(f"First reflection trigger for character {character_id}")
                return True
            
            # Get recent memories since last reflection
            recent_memories_query = {
                "character_id": character_id,
                "timestamp": {"$gt": last_reflection_time if last_reflection_time else datetime.min}
            }
            
            recent_memories_count = await self.db.memories.count_documents(recent_memories_query)
            
            # Volume-based trigger
            if recent_memories_count >= self.reflection_triggers["volume"]:
                logger.debug(f"Volume-based reflection trigger for character {character_id}: {recent_memories_count} memories")
                return True
            
            # Impact-based trigger (sum of importance scores)
            if recent_memories_count > 0:
                recent_memories = await self.db.memories.find(recent_memories_query).to_list(length=100)
                total_importance = sum(memory.get("importance", 0) for memory in recent_memories)
                
                if total_importance >= self.reflection_triggers["impact"]:
                    logger.debug(f"Impact-based reflection trigger for character {character_id}: {total_importance} total importance")
                    return True
            
            # Topic clustering trigger (to be implemented)
            # This would check if multiple memories on the same topic have accumulated
            
            return False
        
        except Exception as e:
            logger.error(f"Error checking reflection triggers: {e}")
            return False
    
    async def generate_reflection(self, character_id: str, topic: Optional[str] = None) -> Optional[str]:
        """
        Generate a reflection based on recent memories.
        
        Args:
            character_id: Character ID
            topic: Optional topic to focus reflection on
            
        Returns:
            Generated reflection text or None if generation failed
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return None
            
            # Get last reflection time
            last_reflection_time = character.get("current_state", {}).get("last_reflection_time")
            
            # Query for memories to reflect on
            memory_query = {"character_id": character_id}
            
            if last_reflection_time:
                memory_query["timestamp"] = {"$gt": last_reflection_time}
            
            if topic:
                memory_query["tags"] = topic
            
            # Get recent memories, sorted by importance (descending)
            recent_memories = await self.db.memories.find(memory_query).sort("importance", -1).limit(50).to_list(length=50)
            
            if not recent_memories:
                logger.debug(f"No memories to reflect on for character {character_id}")
                return None
            
            # Get character's personality for context
            personality = character.get("personality", {})
            bio = character.get("bio", {})
            
            # Format memories for the prompt
            memory_texts = []
            for memory in recent_memories:
                memory_obj = Memory.from_dict(memory)
                memory_date = memory_obj.timestamp.strftime("%Y-%m-%d %H:%M")
                memory_texts.append(f"[{memory_date}] ({memory_obj.memory_type}, importance: {memory_obj.importance}): {memory_obj.text}")
            
            memories_str = "\n".join(memory_texts)
            
            # Create prompt for reflection generation
            system_message = """
You are generating a reflective thought for an AI character. This reflection should synthesize recent experiences
into meaningful insights, identifying patterns, evolving beliefs, or personal growth. The reflection should be
written in first person, from the character's perspective, with their unique tone and personality traits.
"""
            
            prompt = f"""
Character Name: {bio.get('name', 'Unknown')}
Personality Traits:
- Curiosity: {personality.get('curiosity', 5)}/10
- Empathy: {personality.get('empathy', 5)}/10
- Humor: {personality.get('humor', 5)}/10
- Extraversion: {personality.get('extraversion', 5)}/10
- Openness: {personality.get('openness', 5)}/10

Recent Memories:
{memories_str}

Based on these recent memories, generate a thoughtful reflection that shows how I (the character) am processing
these experiences. The reflection should reveal my inner thoughts, any patterns I'm noticing, changes in how I see
things, or insights I've gained. Write in first person, using my personality traits to influence the style and content.
This reflection will be added to my memory as a higher-level understanding of my recent experiences.
"""
            
            # Generate reflection using LLM
            reflection_text = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.7,
                max_tokens=1000
            )
            
            if not reflection_text:
                logger.error(f"Failed to generate reflection for character {character_id}")
                return None
            
            # Create a new memory for the reflection
            reflection_memory = Memory(
                text=reflection_text,
                memory_type="reflection",
                importance=8,  # Reflections are high importance
                emotional_valence="neutral",  # This could be analyzed from the text
                tags=["reflection"] + ([topic] if topic else []),
                metadata={"reflection_source_memories": [m.get("id") for m in recent_memories]}
            )
            
            # Store the reflection as a memory
            await self.memory_manager.create_memory(character_id, reflection_memory)
            
            # Update the character's last reflection time - use flexible update
            character_query = {"character_id": str(character_id)} if "character_id" in character else {"_id": character_id}
            await self.db.characters.update_one(
                character_query,
                {"$set": {"current_state.last_reflection_time": datetime.now()}}
            )
            
            logger.debug(f"Generated reflection for character {character_id}")
            return reflection_text
            
        except Exception as e:
            logger.error(f"Error generating reflection: {e}")
            return None
    
    async def trigger_topic_reflection(self, character_id: str, topic: str) -> Optional[str]:
        """
        Trigger a reflection specifically focused on a particular topic.
        
        Args:
            character_id: Character ID
            topic: Topic to reflect on
            
        Returns:
            Generated topic-focused reflection or None if generation failed
        """
        return await self.generate_reflection(character_id, topic) 