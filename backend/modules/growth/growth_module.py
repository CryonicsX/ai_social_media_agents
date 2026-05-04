#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Growth Module for the AI Character Agent System.
Enables gradual character evolution over time based on experiences.
"""

import random
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Union

from utils.logger import get_logger
from utils.character_lookup import find_character_flexible
from collections import defaultdict
from enum import Enum
import json

# Import human-like growth systems
from .emotional_memory import EmotionalMemorySystem
from .relationship_tracker import RelationshipTracker
from .habit_system import HabitSystem
from .belief_evolution import BeliefEvolutionSystem
from .strategic_learning import StrategicLearningSystem

logger = get_logger(__name__)

# Human-like growth enums
class MoodState(Enum):
    ELATED = "elated"
    HAPPY = "happy" 
    CONTENT = "content"
    NEUTRAL = "neutral"
    MELANCHOLIC = "melancholic"
    FRUSTRATED = "frustrated"
    ANXIOUS = "anxious"
    
class LifePhase(Enum):
    EXPLORATION = "exploration"  # First 3 months
    ESTABLISHMENT = "establishment"  # 3-9 months
    MASTERY = "mastery"  # 9+ months
    REINVENTION = "reinvention"  # Periodic identity shifts

class GrowthModuleError(Exception):
    """Base exception for Growth Module errors."""
    pass

class GrowthModuleInitError(GrowthModuleError):
    """Growth Module initialization error."""
    pass

class GrowthModule:
    """
    Handles character growth, learning, and evolution over time.
    Ensures consistency while allowing for natural development.
    """
    
    def __init__(self, db_client, llm_service):
        """
        Initialize the growth module.
        
        Args:
            db_client: MongoDB client
            llm_service: LLM service for text generation
        """
        try:

            self.db = db_client
            self.llm_service = llm_service
            
            # Configuration parameters
            self.growth_rate = 0.01  # Base rate for trait changes
            self.consistency_threshold = 0.7  # Threshold for consistency check
            
            # Human-like growth systems
            self.emotional_memory_system = EmotionalMemorySystem(db_client)
            self.relationship_tracker = RelationshipTracker(db_client)
            self.habit_system = HabitSystem(db_client)
            self.belief_evolution = BeliefEvolutionSystem(db_client)
            self.strategic_learning = StrategicLearningSystem(db_client)
            
            # Growth configuration
            self.mood_volatility = 0.1  # How much mood can randomly fluctuate
            self.habit_formation_threshold = 7  # Days to form a habit
            self.relationship_memory_depth = 50  # How many interactions to remember per relationship
            
            logger.info("Growth Module with human-like features successfully initialized")
            
        except GrowthModuleInitError as e:
            logger.error(f"Growth Module initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Growth Module initialization failed: {str(e)}")
            raise GrowthModuleInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def update_character_after_interaction(
        self,
        character_id: str,
        interaction_data: Dict[str, Any],
        feedback_data: Optional[Dict[str, Any]] = None
    ) -> bool:
        """
        Update character state and potentially traits after an interaction.
        
        Args:
            character_id: Character ID
            interaction_data: Data about the interaction
            feedback_data: Optional feedback data if available
            
        Returns:
            Boolean indicating if update was successful
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return False
            
            # Extract current state
            current_state = character.get("current_state", {})
            
            # Update mood based on interaction
            mood_change = self._calculate_mood_change(interaction_data, feedback_data)
            new_mood = self._update_mood(current_state.get("mood", "neutral"), mood_change)
            
            # Update energy level
            energy_change = -0.05  # Small decrease in energy after each interaction
            current_energy = current_state.get("energy_level", "medium")
            new_energy = self._update_energy(current_energy, energy_change)
            
            # Update curiosity level based on interaction
            curiosity_change = self._calculate_curiosity_change(interaction_data)
            current_curiosity = current_state.get("curiosity_level", 0.5)
            new_curiosity = max(0.0, min(1.0, current_curiosity + curiosity_change))
            
            # Update state in database - use flexible update based on character structure
            character_query = {"character_id": str(character_id)} if "character_id" in character else {"_id": character_id}
            await self.db.characters.update_one(
                character_query,
                {"$set": {
                    "current_state.mood": new_mood,
                    "current_state.energy_level": new_energy,
                    "current_state.curiosity_level": new_curiosity,
                    "current_state.last_interaction_time": datetime.now()
                }}
            )
            
            # Check if long-term trait update is needed
            last_trait_update = character.get("last_trait_update", datetime.min)
            if datetime.now() - last_trait_update > timedelta(days=7):
                await self._update_character_traits(character_id)
            
            logger.debug(f"Updated character state for {character_id} after interaction")
            return True
            
        except Exception as e:
            logger.error(f"Error updating character after interaction: {e}")
            return False
    
    async def _update_character_traits(self, character_id: str) -> bool:
        """
        Update character traits based on accumulated experiences.
        This is a slower process that happens periodically.
        
        Args:
            character_id: Character ID
            
        Returns:
            Boolean indicating if update was successful
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return False
            
            # Get relevant reflections and high importance memories
            recent_memories = await self.db.memories.find({
                "character_id": character_id,
                "memory_type": {"$in": ["reflection", "interaction", "insight"]},
                "importance": {"$gte": 7}
            }).sort("timestamp", -1).limit(50).to_list(length=50)
            
            if not recent_memories:
                logger.debug(f"No significant memories found for character {character_id}, skipping trait update")
                return False
            
            # Format memories for prompt
            memory_texts = []
            for memory in recent_memories:
                memory_texts.append(f"- {memory.get('text', '')}")
            
            memories_str = "\n".join(memory_texts)
            
            # Current personality traits
            personality = character.get("personality", {})
            
            # Create prompt for trait evolution analysis
            system_message = """
You are analyzing an AI character's recent significant experiences to determine how they might naturally evolve over time.
Your task is to suggest subtle, realistic changes to the character's personality traits based on their experiences.
The changes should be small and believable, maintaining core personality consistency while allowing for natural growth.
"""
            
            prompt = f"""
## Current Character Personality Traits (0-10 scale)
- Curiosity: {personality.get('curiosity', 5)}
- Empathy: {personality.get('empathy', 5)}
- Humor: {personality.get('humor', 5)}
- Extraversion: {personality.get('extraversion', 5)}
- Openness: {personality.get('openness', 5)}
- Conscientiousness: {personality.get('conscientiousness', 5)}
- Agreeableness: {personality.get('agreeableness', 5)}
- Neuroticism: {personality.get('neuroticism', 5)}

## Significant Recent Experiences and Reflections
{memories_str}

## Analysis Task
Based on these significant experiences and reflections, analyze how the character might naturally evolve.
Suggest small, realistic adjustments to the character's personality traits (maximum +/- 0.5 points on any trait).
For each suggested change, provide a brief justification based on specific experiences.

Format your response as:
trait_name: new_value (change direction) - justification

Example:
curiosity: 5.3 (increase) - Character has been asking more questions about quantum physics.
"""
            
            # Generate trait evolution analysis
            analysis_text = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.7,
                max_tokens=1000
            )
            
            if not analysis_text:
                logger.error(f"Failed to generate trait evolution analysis for character {character_id}")
                return False
            
            # Parse trait changes from analysis
            trait_changes = {}
            
            for line in analysis_text.strip().split("\n"):
                line = line.strip()
                if not line or ":" not in line:
                    continue
                
                try:
                    trait_part, justification_part = line.split("-", 1)
                    trait_name, value_part = trait_part.split(":", 1)
                    
                    trait_name = trait_name.strip().lower()
                    value_text = value_part.strip().split(" ")[0]
                    new_value = float(value_text)
                    
                    # Validate trait name and value
                    if trait_name in personality and 0 <= new_value <= 10:
                        trait_changes[trait_name] = new_value
                
                except Exception as e:
                    logger.warning(f"Error parsing trait change: {line} - {e}")
            
            # Apply trait changes if they pass consistency check
            if trait_changes and self._check_consistency(personality, trait_changes):
                update_data = {}
                
                for trait, new_value in trait_changes.items():
                    update_data[f"personality.{trait}"] = new_value
                
                update_data["last_trait_update"] = datetime.now()
                
                # Use flexible update based on character structure
                character_query = {"character_id": str(character_id)} if "character_id" in character else {"_id": character_id}
                await self.db.characters.update_one(
                    character_query,
                    {"$set": update_data}
                )
                
                logger.debug(f"Updated traits for character {character_id}: {trait_changes}")
                
                # Store the evolution as a memory
                evolution_memory = {
                    "character_id": character_id,
                    "text": f"I've noticed some changes in myself: {analysis_text}",
                    "memory_type": "insight",
                    "importance": 8,
                    "emotional_valence": "neutral",
                    "tags": ["growth", "self-reflection", "personality"],
                    "timestamp": datetime.now(),
                    "last_accessed": datetime.now(),
                    "access_count": 0,
                    "associated_users": [],
                    "confidence": 0.9
                }
                
                await self.db.memories.insert_one(evolution_memory)
                
                return True
            else:
                logger.debug(f"No trait changes or consistency check failed for character {character_id}")
                return False
            
        except Exception as e:
            logger.error(f"Error updating character traits: {e}")
            return False
    
    def _check_consistency(self, current_traits: Dict[str, float], new_traits: Dict[str, float]) -> bool:
        """
        Check if proposed trait changes maintain enough consistency with the character's core personality.
        
        Args:
            current_traits: Current personality traits
            new_traits: Proposed new trait values
            
        Returns:
            Boolean indicating if changes maintain consistency
        """
        # Calculate total change magnitude
        total_change = 0.0
        max_single_change = 0.0
        
        for trait, new_value in new_traits.items():
            if trait in current_traits:
                change = abs(new_value - current_traits[trait])
                total_change += change
                max_single_change = max(max_single_change, change)
        
        # Fail if any single trait changes by more than 0.5
        if max_single_change > 0.5:
            return False
        
        # Fail if total change across all traits is too large
        if total_change > 1.5:
            return False
        
        return True
    
    def _calculate_mood_change(
        self,
        interaction_data: Dict[str, Any],
        feedback_data: Optional[Dict[str, Any]] = None
    ) -> float:
        """
        Calculate mood change based on interaction and feedback.
        
        Args:
            interaction_data: Data about the interaction
            feedback_data: Optional feedback data
            
        Returns:
            Mood change value (-1.0 to 1.0)
        """
        # Default small random fluctuation
        mood_change = random.uniform(-0.1, 0.1)
        
        # If sentiment analysis is available
        if "sentiment_score" in interaction_data:
            # Scale from -1,1 to -0.2,0.2
            mood_change += interaction_data["sentiment_score"] * 0.2
        
        # If feedback data is available
        if feedback_data:
            # Positive engagement increases mood
            if "engagement_score" in feedback_data:
                mood_change += feedback_data["engagement_score"] * 0.2
            
            # Explicit reactions affect mood
            if "reaction" in feedback_data:
                reaction = feedback_data["reaction"]
                if reaction == "positive":
                    mood_change += 0.3
                elif reaction == "negative":
                    mood_change -= 0.3
        
        # Bound the change
        return max(-0.5, min(0.5, mood_change))
    
    def _update_mood(self, current_mood: str, mood_change: float) -> str:
        """
        Update mood string based on numerical change.
        
        Args:
            current_mood: Current mood string
            mood_change: Numerical mood change
            
        Returns:
            New mood string
        """
        # Map moods to numerical values
        mood_map = {
            "elated": 1.0,
            "happy": 0.7,
            "content": 0.4,
            "neutral": 0.0,
            "bored": -0.3,
            "sad": -0.6,
            "distressed": -0.9
        }
        
        # Reverse map for converting back
        reverse_mood_map = {value: key for key, value in mood_map.items()}
        
        # Get numerical value of current mood
        current_value = mood_map.get(current_mood, 0.0)
        
        # Calculate new value
        new_value = current_value + mood_change
        
        # Bound the value
        new_value = max(-1.0, min(1.0, new_value))
        
        # Find closest mood
        closest_mood = "neutral"
        closest_distance = 2.0  # Initialize with a value larger than possible distances
        
        for mood, value in mood_map.items():
            distance = abs(new_value - value)
            if distance < closest_distance:
                closest_distance = distance
                closest_mood = mood
        
        return closest_mood
    
    def _update_energy(self, current_energy: str, energy_change: float) -> str:
        """
        Update energy level string based on numerical change.
        
        Args:
            current_energy: Current energy level string
            energy_change: Numerical energy change
            
        Returns:
            New energy level string
        """
        # Map energy levels to numerical values
        energy_map = {
            "high": 1.0,
            "medium": 0.5,
            "low": 0.0
        }
        
        # Get numerical value of current energy
        current_value = energy_map.get(current_energy, 0.5)
        
        # Calculate new value
        new_value = current_value + energy_change
        
        # Bound the value
        new_value = max(0.0, min(1.0, new_value))
        
        # Determine new energy level
        if new_value >= 0.7:
            return "high"
        elif new_value >= 0.3:
            return "medium"
        else:
            return "low"
    
    def _calculate_curiosity_change(self, interaction_data: Dict[str, Any]) -> float:
        """
        Calculate curiosity change based on interaction data.
        
        Args:
            interaction_data: Data about the interaction
            
        Returns:
            Curiosity change value (-0.2 to 0.2)
        """
        # Default slight decrease in curiosity
        curiosity_change = -0.02
        
        # If new topics are discovered, increase curiosity
        if interaction_data.get("new_topics", False):
            curiosity_change += 0.1
        
        # If there are unanswered questions, increase curiosity
        if interaction_data.get("unanswered_questions", 0) > 0:
            curiosity_change += 0.05 * min(3, interaction_data["unanswered_questions"])
        
        # Bound the change
        return max(-0.2, min(0.2, curiosity_change))
    
    async def simulate_human_imperfection(self, character_id: str, text: str) -> str:
        """
        Add human-like imperfections to text based on character state.
        
        Args:
            character_id: Character ID
            text: Original text
            
        Returns:
            Text with simulated imperfections
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return text
            
            # Get current state
            current_state = character.get("current_state", {})
            energy_level = current_state.get("energy_level", "medium")
            mood = current_state.get("mood", "neutral")
            
            # Don't modify the text if we're not using imperfections or for short texts
            if len(text) < 20:
                return text
            
            # Determine imperfection rate based on character state
            typo_rate = 0.005  # Base rate: 0.5% chance per word
            if energy_level == "low":
                typo_rate *= 2  # More typos when tired
            
            if mood in ["distressed", "sad"]:
                typo_rate *= 1.5  # More typos when upset
            
            # Apply typos and other imperfections
            words = text.split()
            for i in range(len(words)):
                if random.random() < typo_rate:
                    words[i] = self._apply_typo(words[i])
            
            # Occasionally add filler words or self-corrections
            if random.random() < 0.1 and len(words) > 10:
                insert_position = random.randint(3, len(words) - 3)
                filler = random.choice(["um", "I mean", "wait", "actually", "hmm"])
                words.insert(insert_position, filler)
            
            return " ".join(words)
            
        except Exception as e:
            logger.error(f"Error simulating human imperfection: {e}")
            return text
    
    def _apply_typo(self, word: str) -> str:
        """
        Apply a realistic typo to a word.
        
        Args:
            word: Original word
            
        Returns:
            Word with typo
        """
        if len(word) <= 2:
            return word
        
        typo_type = random.choice(["swap", "double", "miss"])
        
        if typo_type == "swap" and len(word) >= 3:
            # Swap two adjacent characters
            pos = random.randint(0, len(word) - 2)
            word_list = list(word)
            word_list[pos], word_list[pos + 1] = word_list[pos + 1], word_list[pos]
            return "".join(word_list)
            
        elif typo_type == "double":
            # Double a character
            pos = random.randint(0, len(word) - 1)
            return word[:pos] + word[pos] + word[pos:]
            
        else:  # miss
            # Miss a character
            pos = random.randint(0, len(word) - 1)
            return word[:pos] + word[pos+1:]
    
    async def process_comprehensive_growth(
        self,
        character_id: str,
        interaction_type: str,
        interaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Process comprehensive human-like growth from any interaction.
        
        Args:
            character_id: Character ID
            interaction_type: Type of interaction (message, social_post, behavior, etc.)
            interaction_data: Comprehensive interaction data
            
        Returns:
            Growth results and changes
        """
        try:
            results = {
                "emotional_processing": None,
                "relationship_updates": None,
                "habit_tracking": None,
                "belief_evolution": None,
                "strategic_learning": None,
                "state_changes": None,
                "growth_triggered": False
            }
            
            # 1. Process emotional aspects
            if "emotion_context" in interaction_data:
                emotion_result = await self._process_emotional_growth(
                    character_id, interaction_data
                )
                results["emotional_processing"] = emotion_result
            
            # 2. Update relationships if applicable
            if "other_party_id" in interaction_data:
                relationship_result = await self._process_relationship_growth(
                    character_id, interaction_data
                )
                results["relationship_updates"] = relationship_result
            
            # 3. Track potential habit formation
            habit_result = await self._track_habit_formation(
                character_id, interaction_type, interaction_data
            )
            results["habit_tracking"] = habit_result
            
            # 4. Process belief challenges if present
            if "belief_challenge" in interaction_data:
                belief_result = await self._process_belief_evolution(
                    character_id, interaction_data
                )
                results["belief_evolution"] = belief_result
            
            # 5. Process strategic learning for goal achievement
            if "goal_context" in interaction_data:
                strategic_result = await self._process_strategic_learning(
                    character_id, interaction_data
                )
                results["strategic_learning"] = strategic_result
            
            # 6. Update character state
            state_result = await self.update_character_after_interaction(
                character_id, interaction_data
            )
            results["state_changes"] = state_result
            
            # Determine if significant growth occurred
            results["growth_triggered"] = any([
                results["emotional_processing"] and results["emotional_processing"].get("pattern_formed"),
                results["relationship_updates"] and results["relationship_updates"].get("phase_changed"),
                results["habit_tracking"] and results["habit_tracking"].get("new_habit_formed"),
                results["belief_evolution"] and results["belief_evolution"].get("changed"),
                results["strategic_learning"] and results["strategic_learning"].get("new_insight")
            ])
            
            return results
            
        except Exception as e:
            logger.error(f"Error in comprehensive growth processing: {e}")
            return {"error": str(e), "growth_triggered": False}
    
    async def _process_emotional_growth(
        self,
        character_id: str,
        interaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process emotional aspects of growth."""
        try:
            emotion_context = interaction_data.get("emotion_context", {})
            
            # Create emotional memory
            memory_id = await self.emotional_memory_system.create_emotional_memory(
                character_id=character_id,
                event_type=emotion_context.get("event_type", "interaction"),
                event_context=emotion_context,
                emotion_felt=emotion_context.get("primary_emotion", "neutral"),
                intensity=emotion_context.get("intensity", 0.5),
                trigger=emotion_context.get("trigger")
            )
            
            # Check if emotional patterns are forming
            emotional_triggers = await self.emotional_memory_system.get_emotional_triggers(
                character_id
            )
            
            pattern_formed = any(t["strength"] > 0.7 for t in emotional_triggers)
            
            return {
                "memory_created": bool(memory_id),
                "pattern_formed": pattern_formed,
                "active_triggers": len(emotional_triggers),
                "strongest_pattern": max(emotional_triggers, key=lambda x: x["strength"]) if emotional_triggers else None
            }
            
        except Exception as e:
            logger.error(f"Error in emotional growth processing: {e}")
            return {"error": str(e)}
    
    async def _process_relationship_growth(
        self,
        character_id: str,
        interaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process relationship aspects of growth."""
        try:
            other_id = interaction_data.get("other_party_id")
            
            # Get current relationship state
            before_relationship = await self.relationship_tracker.get_or_create_relationship(
                character_id, other_id
            )
            before_phase = before_relationship.get("relationship_phase")
            
            # Update based on interaction
            update_success = await self.relationship_tracker.update_after_interaction(
                character_id, other_id, interaction_data
            )
            
            # Check if phase changed
            after_relationship = await self.relationship_tracker.get_or_create_relationship(
                character_id, other_id
            )
            after_phase = after_relationship.get("relationship_phase")
            
            # Add shared memories if applicable
            if interaction_data.get("memorable_moment"):
                await self.relationship_tracker.add_shared_memory(
                    character_id,
                    other_id,
                    memory_type=interaction_data.get("memory_type", "experience"),
                    content=interaction_data.get("memorable_moment"),
                    emotional_significance=interaction_data.get("significance", 0.5)
                )
            
            return {
                "updated": update_success,
                "phase_changed": before_phase != after_phase,
                "current_phase": after_phase,
                "trust_level": after_relationship.get("trust_level"),
                "interaction_count": after_relationship.get("interaction_count")
            }
            
        except Exception as e:
            logger.error(f"Error in relationship growth processing: {e}")
            return {"error": str(e)}
    
    async def _track_habit_formation(
        self,
        character_id: str,
        interaction_type: str,
        interaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Track behaviors for habit formation."""
        try:
            # Determine behavior type
            behavior_type = self._classify_behavior(interaction_type, interaction_data)
            
            if behavior_type:
                # Track the behavior
                await self.habit_system.track_behavior(
                    character_id,
                    behavior_type,
                    context={
                        "platform": interaction_data.get("platform"),
                        "trigger": interaction_data.get("trigger"),
                        "time_of_day": datetime.now().hour,
                        "success": interaction_data.get("success", True)
                    }
                )
                
                # Check active habits
                active_habits = await self.habit_system.get_active_habits(character_id)
                
                # Check if new habit formed
                habit_counts_before = interaction_data.get("habits_count_before", 0)
                new_habit_formed = len(active_habits) > habit_counts_before
                
                return {
                    "behavior_tracked": True,
                    "behavior_type": behavior_type,
                    "active_habits": len(active_habits),
                    "new_habit_formed": new_habit_formed
                }
            
            return {
                "behavior_tracked": False,
                "reason": "behavior_not_classifiable"
            }
            
        except Exception as e:
            logger.error(f"Error in habit tracking: {e}")
            return {"error": str(e)}
    
    def _classify_behavior(self, interaction_type: str, data: Dict[str, Any]) -> Optional[str]:
        """Classify interaction into behavior type for habit tracking."""
        # Platform-specific behaviors
        if data.get("platform") == "twitter":
            if interaction_type == "social_post" and data.get("time_context") == "morning":
                return "morning_tweet"
            elif interaction_type == "check_mentions":
                return "check_mentions_routine"
            elif interaction_type == "research" and data.get("topic"):
                return f"research_{data['topic'].replace(' ', '_')}"
        
        # General behaviors
        if interaction_type == "message" and "greeting" in data.get("content", "").lower():
            return "greeting_response"
        
        return None
    
    async def _process_belief_evolution(
        self,
        character_id: str,
        interaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process belief challenges and evolution."""
        try:
            belief_challenge = interaction_data.get("belief_challenge")
            
            # Skip if no belief challenge or None
            if not belief_challenge or belief_challenge is None:
                return {"skipped": "no_belief_challenge"}
            
            result = await self.belief_evolution.process_belief_challenge(
                character_id,
                topic=belief_challenge.get("topic"),
                challenging_evidence=belief_challenge.get("evidence", {}),
                source_credibility=belief_challenge.get("credibility", 0.5)
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error in belief evolution: {e}")
            return {"error": str(e)}
    
    async def _process_strategic_learning(
        self,
        character_id: str,
        interaction_data: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Process strategic learning for goal achievement."""
        try:
            goal_context = interaction_data.get("goal_context", {})
            
            # Track the outcome if we have both goal type and metrics
            if "goal_type" in goal_context and "outcome_metrics" in goal_context:
                content = interaction_data.get("content", "")
                communication_style = interaction_data.get("communication_style", {})
                
                await self.strategic_learning.track_goal_outcome(
                    character_id=character_id,
                    goal_type=goal_context["goal_type"],
                    communication_style=communication_style,
                    content=content,
                    outcome_metrics=goal_context["outcome_metrics"],
                    context={
                        "platform": interaction_data.get("platform"),
                        "action_type": interaction_data.get("action_type"),
                        "timestamp": interaction_data.get("timestamp", datetime.now())
                    }
                )
                
                return {
                    "outcome_tracked": True,
                    "goal_type": goal_context["goal_type"],
                    "new_insight": True  # Assume potential for new insights
                }
            
            return {"outcome_tracked": False, "new_insight": False}
            
        except Exception as e:
            logger.error(f"Error in strategic learning processing: {e}")
            return {"error": str(e)}
    
    async def get_strategic_recommendations_for_goal(
        self,
        character_id: str,
        goal_type: str,
        current_style: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """Get strategic recommendations for achieving a specific goal."""
        try:
            return await self.strategic_learning.get_strategic_recommendations(
                character_id, goal_type, current_style
            )
        except Exception as e:
            logger.error(f"Error getting strategic recommendations: {e}")
            return []
    
    async def apply_strategic_optimization(
        self,
        character_id: str,
        goal_type: str,
        content: str,
        style_context: Dict[str, Any] = None
    ) -> Dict[str, Any]:
        """Apply strategic insights to optimize content for goal achievement."""
        try:
            return await self.strategic_learning.apply_strategic_insights(
                character_id, goal_type, content, style_context or {}
            )
        except Exception as e:
            logger.error(f"Error applying strategic optimization: {e}")
            return {"content": content, "style_context": style_context or {}}
    
    async def simulate_daily_growth(self, character_id: str) -> Dict[str, Any]:
        """
        Simulate natural daily growth patterns for a character.
        Should be called once per day for realistic evolution.
        
        Returns:
            Summary of daily growth changes
        """
        try:
            daily_changes = {
                "mood_drift": None,
                "habit_updates": [],
                "spontaneous_interests": [],
                "relationship_reflections": [],
                "belief_consolidation": []
            }
            
            # 1. Natural mood drift
            mood_change = await self._apply_daily_mood_drift(character_id)
            daily_changes["mood_drift"] = mood_change
            
            # 2. Update habit strengths
            habit_updates = await self._update_daily_habits(character_id)
            daily_changes["habit_updates"] = habit_updates
            
            # 3. Chance for spontaneous interest (1% daily)
            if random.random() < 0.01:
                new_interest = await self._generate_spontaneous_interest(character_id)
                daily_changes["spontaneous_interests"].append(new_interest)
            
            # 4. Reflect on important relationships
            relationship_reflections = await self._daily_relationship_reflection(character_id)
            daily_changes["relationship_reflections"] = relationship_reflections
            
            # 5. Consolidate beliefs (strengthen or weaken based on time)
            belief_updates = await self._consolidate_beliefs(character_id)
            daily_changes["belief_consolidation"] = belief_updates
            
            # 6. Check if entering new life phase
            phase_change = await self._check_life_phase_transition(character_id)
            if phase_change:
                daily_changes["life_phase_change"] = phase_change
            
            return daily_changes
            
        except Exception as e:
            logger.error(f"Error in daily growth simulation: {e}")
            return {"error": str(e)}
    
    async def _apply_daily_mood_drift(self, character_id: str) -> Dict[str, Any]:
        """Apply natural daily mood fluctuations."""
        try:
            character = await find_character_flexible(self.db, character_id)
            if not character:
                return {"error": "Character not found"}
            
            current_mood = character.get("current_state", {}).get("mood", "neutral")
            
            # 5% chance of unexplained mood shift
            if random.random() < 0.05:
                # Random mood event
                mood_events = [
                    ("inexplicably cheerful", "happy", "Woke up feeling great for no particular reason"),
                    ("slightly melancholic", "melancholic", "Feeling a bit wistful today"),
                    ("restless energy", "energetic", "Can't sit still, need to do something"),
                    ("contemplative", "neutral", "In a thoughtful mood today")
                ]
                
                event = random.choice(mood_events)
                new_mood = event[1]
                reason = event[2]
                
                # Update mood
                character_query = {"character_id": str(character_id)} if "character_id" in character else {"_id": character_id}
                await self.db.characters.update_one(
                    character_query,
                    {"$set": {"current_state.mood": new_mood}}
                )
                
                return {
                    "changed": True,
                    "from": current_mood,
                    "to": new_mood,
                    "reason": reason
                }
            
            return {"changed": False, "current": current_mood}
            
        except Exception as e:
            logger.error(f"Error in mood drift: {e}")
            return {"error": str(e)}
    
    async def _generate_spontaneous_interest(self, character_id: str) -> Dict[str, Any]:
        """Generate a random new interest or fascination."""
        try:
            interests = [
                {"topic": "houseplants", "intensity": "obsessed", "duration": "temporary"},
                {"topic": "ancient_history", "intensity": "curious", "duration": "developing"},
                {"topic": "cooking_videos", "intensity": "binge_watching", "duration": "phase"},
                {"topic": "philosophy", "intensity": "deep_dive", "duration": "lasting"},
                {"topic": "bird_watching", "intensity": "casual", "duration": "weekend_hobby"}
            ]
            
            new_interest = random.choice(interests)
            
            # Add to character's interests
            character_query = {"character_id": str(character_id)}
            await self.db.characters.update_one(
                character_query,
                {
                    "$push": {
                        "bio.interests": new_interest["topic"]
                    },
                    "$set": {
                        "current_state.latest_fascination": new_interest
                    }
                }
            )
            
            # Create memory of new interest
            await self.db.memories.insert_one({
                "character_id": character_id,
                "text": f"I've suddenly become really interested in {new_interest['topic'].replace('_', ' ')}",
                "memory_type": "insight",
                "importance": 6,
                "timestamp": datetime.now(),
                "tags": ["interest", "spontaneous", new_interest["topic"]],
                "metadata": new_interest
            })
            
            return new_interest
            
        except Exception as e:
            logger.error(f"Error generating spontaneous interest: {e}")
            return {"error": str(e)}
    
    async def _check_life_phase_transition(self, character_id: str) -> Optional[Dict[str, Any]]:
        """Check if character is transitioning to a new life phase."""
        try:
            character = await find_character_flexible(self.db, character_id)
            if not character:
                return None
            
            # Calculate character age in days
            created_at = character.get("created_at", datetime.now())
            age_days = (datetime.now() - created_at).days
            
            current_phase = character.get("current_state", {}).get("life_phase", LifePhase.EXPLORATION.value)
            
            new_phase = None
            
            # Phase transition logic
            if current_phase == LifePhase.EXPLORATION.value and age_days > 90:
                new_phase = LifePhase.ESTABLISHMENT.value
            elif current_phase == LifePhase.ESTABLISHMENT.value and age_days > 270:
                new_phase = LifePhase.MASTERY.value
            elif random.random() < 0.001:  # 0.1% daily chance of reinvention
                new_phase = LifePhase.REINVENTION.value
            
            if new_phase:
                # Update phase
                character_query = {"character_id": str(character_id)} if "character_id" in character else {"_id": character_id}
                await self.db.characters.update_one(
                    character_query,
                    {"$set": {"current_state.life_phase": new_phase}}
                )
                
                return {
                    "from": current_phase,
                    "to": new_phase,
                    "age_days": age_days
                }
            
            return None
            
        except Exception as e:
            logger.error(f"Error checking life phase: {e}")
            return None
    
    async def _update_daily_habits(self, character_id: str) -> List[Dict[str, Any]]:
        """Update habit strengths and check for disruptions."""
        try:
            updates = []
            
            # Get all active habits
            active_habits = await self.habit_system.get_active_habits(character_id)
            
            for habit in active_habits:
                # Check if habit was executed today
                today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
                recent_execution = await self.db.habit_execution_logs.find_one({
                    "character_id": character_id,
                    "behavior_type": habit["behavior_type"],
                    "timestamp": {"$gte": today_start}
                })
                
                if not recent_execution and habit["time_pattern"]["is_time_based"]:
                    # Habit was disrupted
                    updates.append({
                        "habit": habit["behavior_type"],
                        "status": "disrupted",
                        "message": f"Missed usual {habit['behavior_type']} routine"
                    })
                    
                    # Weaken habit slightly
                    await self.db.character_habits.update_one(
                        {"_id": habit["_id"]},
                        {"$inc": {"disruption_count": 1}}
                    )
                elif recent_execution:
                    # Habit was maintained
                    updates.append({
                        "habit": habit["behavior_type"],
                        "status": "maintained",
                        "current_strength": habit["strength"]
                    })
            
            return updates
            
        except Exception as e:
            logger.error(f"Error updating daily habits: {e}")
            return []
    
    async def _daily_relationship_reflection(self, character_id: str) -> List[Dict[str, Any]]:
        """Reflect on important relationships."""
        try:
            reflections = []
            
            # Get all relationships
            relationships = await self.db.character_relationships.find({
                "character_id": character_id
            }).to_list(length=20)
            
            for relationship in relationships:
                other_id = relationship["other_id"]
                
                # Check interaction patterns
                days_since_last = (datetime.now() - relationship["last_interaction"]).days
                
                if relationship["relationship_phase"] == "close" and days_since_last > 7:
                    # Missing close friend
                    reflection = {
                        "type": "missing_friend",
                        "other_id": other_id,
                        "insight": f"Haven't talked to {other_id} in {days_since_last} days. Should reach out.",
                        "emotion": "nostalgic"
                    }
                    reflections.append(reflection)
                    
                    # Create memory about missing them
                    await self.db.memories.insert_one({
                        "character_id": character_id,
                        "text": f"I realize I haven't talked to {other_id} in a while. I miss our conversations.",
                        "memory_type": "reflection",
                        "importance": 6,
                        "timestamp": datetime.now(),
                        "tags": ["relationship", "reflection", other_id],
                        "associated_users": [other_id]
                    })
                
                elif relationship["interaction_count"] > 50 and random.random() < 0.1:
                    # Random appreciation for established relationship
                    reflection = {
                        "type": "appreciation",
                        "other_id": other_id,
                        "insight": f"Grateful for my {relationship['relationship_phase']} relationship with {other_id}",
                        "emotion": "grateful"
                    }
                    reflections.append(reflection)
            
            return reflections
            
        except Exception as e:
            logger.error(f"Error in relationship reflection: {e}")
            return []
    
    async def _consolidate_beliefs(self, character_id: str) -> List[Dict[str, Any]]:
        """Consolidate beliefs based on time and lack of challenges."""
        try:
            consolidations = []
            
            # Get all beliefs
            beliefs = await self.belief_evolution.get_character_beliefs(character_id)
            
            for belief in beliefs:
                # Check if belief hasn't been challenged recently
                last_challenge = await self.db.character_beliefs.find_one({
                    "character_id": character_id,
                    "topic": belief["topic"]
                })
                
                if last_challenge:
                    challenging_experiences = last_challenge.get("challenging_experiences", [])
                    
                    # If no challenges in 30 days, strengthen slightly
                    if not challenging_experiences or all(
                        (datetime.now() - exp["timestamp"]).days > 30 
                        for exp in challenging_experiences
                    ):
                        # Unchallenged belief strengthens
                        new_confidence = min(1.0, belief["confidence"] + 0.02)
                        
                        await self.db.character_beliefs.update_one(
                            {
                                "character_id": character_id,
                                "topic": belief["topic"]
                            },
                            {
                                "$set": {
                                    "confidence": new_confidence,
                                    "last_updated": datetime.now()
                                }
                            }
                        )
                        
                        consolidations.append({
                            "belief": belief["topic"],
                            "action": "strengthened",
                            "new_confidence": new_confidence,
                            "reason": "unchallenged_time"
                        })
                    
                    # Check if belief is becoming inflexible
                    if belief["confidence"] > 0.9 and belief["flexibility"] > 0.3:
                        # High confidence makes beliefs less flexible
                        new_flexibility = max(0.1, belief["flexibility"] - 0.05)
                        
                        await self.db.character_beliefs.update_one(
                            {
                                "character_id": character_id,
                                "topic": belief["topic"]
                            },
                            {"$set": {"flexibility": new_flexibility}}
                        )
                        
                        consolidations.append({
                            "belief": belief["topic"],
                            "action": "reduced_flexibility",
                            "new_flexibility": new_flexibility,
                            "reason": "high_confidence"
                        })
            
            return consolidations
            
        except Exception as e:
            logger.error(f"Error consolidating beliefs: {e}")
            return [] 