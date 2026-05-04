#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Planning Module for the AI Character Agent System.
Generates response plans based on character's persona, context, and current state.
"""

from typing import List, Dict, Any, Optional, Tuple, Union

from utils.logger import get_logger
from utils.character_lookup import find_character_flexible

logger = get_logger(__name__)

class PlanningModuleError(Exception):
    """Base exception for Planning Module errors."""
    pass

class PlanningModuleInitError(PlanningModuleError):
    """Planning Module initialization error."""
    pass

class PlanningModule:
    """
    Handles planning and decision making for the character agent.
    Develops both macro-level (themes) and micro-level (actions) plans.
    """
    
    def __init__(self, llm_service, memory_manager, db_client):
        """
        Initialize the planning module.
        
        Args:
            llm_service: LLM service for text generation
            memory_manager: Memory manager for retrieving memories
        """
        try:
            
            self.llm_service = llm_service
            self.memory_manager = memory_manager
            self.db = db_client
            logger.info("Planning Module successfully initialized")
            
        except PlanningModuleInitError as e:
            logger.error(f"Planning Module initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Planning Module initialization failed: {str(e)}")
            raise PlanningModuleInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def generate_response_plan(
        self,
        character_id: str,
        context: str,
        relevant_memories: List[Dict[str, Any]],
        research_results: Optional[Dict[str, Any]] = None,
        message_type: str = "reply"
    ) -> Dict[str, Any]:
        """
        Generate a detailed plan for responding to a message or creating content.
        
        Args:
            character_id: Character ID
            context: The current conversation or context
            relevant_memories: List of relevant memories
            research_results: Optional research results if available
            message_type: Type of message to plan (reply, post, etc.)
            
        Returns:
            Dictionary containing the response plan
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return {"success": False, "error": "Character not found"}
            
            # Extract character information
            bio = character.get("bio", {})
            personality = character.get("personality", {})
            current_state = character.get("current_state", {})
            values = character.get("core_values", [])
            quirks = character.get("quirks", [])
            
            # Format memories for prompt
            memory_texts = []
            for memory in relevant_memories:
                memory_texts.append(f"- {memory.get('text', '')}")
            
            memories_str = "\n".join(memory_texts) if memory_texts else "No specific memories are relevant to this context."
            
            # Format research results if available
            research_str = ""
            if research_results and research_results.get("success", False):
                research_str = f"""
Research Question: {research_results.get('query', '')}
Research Findings: {research_results.get('results', '')}
Confidence: {research_results.get('confidence', 0) * 100:.0f}%
"""
            
            # Format current state
            current_mood = current_state.get("mood", "neutral")
            energy_level = current_state.get("energy_level", "medium")
            curiosity_level = current_state.get("curiosity_level", 0.5)
            
            # Create prompt for generating response plan
            system_message = """
You are helping an AI character plan a detailed response based on their personality, memories, and current state.
Your task is to create a detailed thinking process that the character would go through when deciding how to respond.
This is an internal planning process, not the final message, so it should reflect how the character organizes their thoughts.
The plan should be structured, showing the character's internal reasoning and decision making process.
"""
            
            prompt = f"""
## Character Profile
Name: {bio.get('name', 'Unknown')}
Age: {bio.get('age', 'Unknown')}
Occupation: {bio.get('occupation', 'Unknown')}
Personality Traits:
- Curiosity: {personality.get('curiosity', 5)}/10
- Empathy: {personality.get('empathy', 5)}/10
- Humor: {personality.get('humor', 5)}/10
- Extraversion: {personality.get('extraversion', 5)}/10
- Openness: {personality.get('openness', 5)}/10
- Conscientiousness: {personality.get('conscientiousness', 5)}/10
- Agreeableness: {personality.get('agreeableness', 5)}/10
- Neuroticism: {personality.get('neuroticism', 5)}/10

Core Values: {', '.join(values)}
Quirks and Speech Patterns: {', '.join(quirks)}

## Current State
Mood: {current_mood}
Energy Level: {energy_level}
Curiosity Level: {curiosity_level:.1f}/1.0

## Context
{context}

## Relevant Memories
{memories_str}

{research_str if research_str else ""}

## Response Planning Task
Create a detailed plan for how I (the character) will respond in this situation. The plan should include:

1. Initial Reaction: My immediate thoughts and feelings about this context
2. Memory Analysis: How my memories influence my understanding of this situation
3. Values Application: How my core values apply to this situation
4. Emotional State: How my current mood affects my response
5. Response Objectives: What I want to accomplish with my response
6. Key Points: Main points I want to include
7. Tone and Style: How I plan to express myself (formal, casual, playful, serious, etc.)
8. Unique Elements: Any personal quirks or speech patterns I'll incorporate
9. Follow-up Thoughts: Any questions or topics I'm curious about for future exploration

This is my internal thought process, not the final response.
"""
            
            # Generate response plan using LLM
            plan_text = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.7,
                max_tokens=1200
            )
            
            if not plan_text:
                logger.error(f"Failed to generate response plan for character {character_id}")
                return {"success": False, "error": "Failed to generate response plan"}
            
            logger.debug(f"Generated response plan for character {character_id}")
            
            return {
                "success": True,
                "character_id": character_id,
                "plan": plan_text,
                "message_type": message_type
            }
            
        except Exception as e:
            logger.error(f"Error generating response plan: {e}")
            return {"success": False, "error": str(e)}
    
    async def generate_final_response(
        self,
        character_id: str,
        context: str,
        response_plan: Dict[str, Any],
        max_length: Optional[int] = None
    ) -> str:
        """
        Generate the final response text based on the response plan.
        
        Args:
            character_id: Character ID
            context: The current conversation or context
            response_plan: Response plan from generate_response_plan
            max_length: Optional maximum length in tokens
            
        Returns:
            Final response text
        """
        try:
            if not response_plan.get("success", False):
                logger.error(f"Cannot generate final response from failed plan")
                return ""
            
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return ""
            
            # Extract character information
            bio = character.get("bio", {})
            quirks = character.get("quirks", [])
            current_state = character.get("current_state", {})
            
            # Extract response plan
            plan = response_plan.get("plan", "")
            
            # Create prompt for generating final response
            system_message = """
You are an AI character responding to a message or situation. Your task is to generate a natural, authentic response 
based on your character profile and the provided response plan. The response should sound completely human and match
your unique personality, including your quirks and speech patterns. Avoid any meta-commentary - just write exactly
what you would say or post, nothing more and nothing less.
"""
            
            prompt = f"""
## Character Profile
Name: {bio.get('name', 'Unknown')}
Quirks and Speech Patterns: {', '.join(quirks)}
Current Mood: {current_state.get('mood', 'neutral')}

## Context
{context}

## My Response Plan (internal thoughts)
{plan}

## Task
Based on my profile and response plan above, write my actual response. This should be exactly what I would write or say, 
with no additional commentary or explanation. Incorporate my unique quirks and speech patterns naturally. 
The response should sound completely authentic to my character and appropriate for the context.

Write ONLY the response itself, nothing else.
"""
            
            # Generate final response using LLM
            response_text = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.8,
                max_tokens=max_length or 800
            )

            if not response_text:
                logger.error(f"Failed to generate final response for character {character_id}")
                return ""
            
            logger.debug(f"Generated final response for character {character_id}")
            
            # Apply basic human imperfection if needed
            # TODO: Implement imperfection simulation from GrowthModule
            
            return response_text
            
        except Exception as e:
            logger.error(f"Error generating final response: {e}")
            return ""
    
    async def prioritize_conversations(
        self, 
        character_id: str,
        active_conversations: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        """
        Prioritize multiple concurrent conversations based on character's attention capacity.
        
        Args:
            character_id: Character ID
            active_conversations: List of active conversation data
            
        Returns:
            Prioritized list of conversations
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return active_conversations
            
            # Get character's attention capacity (how many concurrent conversations they can handle)
            attention_capacity = character.get("current_state", {}).get("attention_capacity", 3)
            
            # Calculate priority score for each conversation
            scored_conversations = []
            
            for convo in active_conversations:
                # Factors for prioritization
                recency_score = 1.0  # Default
                relationship_score = 0.5  # Default
                topic_interest_score = 0.5  # Default
                emotional_engagement_score = 0.5  # Default
                
                # Calculate recency score based on last message timestamp
                # TODO: Implement recency calculation
                
                # Calculate relationship score based on user relationship
                user_id = convo.get("user_id")
                if user_id:
                    # TODO: Implement relationship strength calculation
                    pass
                
                # Calculate topic interest based on conversation topics
                topics = convo.get("topics", [])
                if topics:
                    # TODO: Implement topic interest calculation
                    pass
                
                # Calculate emotional engagement
                # TODO: Implement emotional engagement calculation
                
                # Combined priority score
                priority_score = (
                    (recency_score * 0.4) + 
                    (relationship_score * 0.3) + 
                    (topic_interest_score * 0.15) + 
                    (emotional_engagement_score * 0.15)
                )
                
                scored_conversations.append((convo, priority_score))
            
            # Sort by priority score (descending)
            scored_conversations.sort(key=lambda x: x[1], reverse=True)
            
            # Return top conversations based on attention capacity
            top_conversations = [convo for convo, _ in scored_conversations[:attention_capacity]]
            
            logger.debug(f"Prioritized {len(top_conversations)} conversations for character {character_id}")
            return top_conversations
            
        except Exception as e:
            logger.error(f"Error prioritizing conversations: {e}")
            return active_conversations 