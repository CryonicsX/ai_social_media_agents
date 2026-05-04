#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Emotional Memory System for human-like character growth.
Tracks emotional experiences and patterns over time.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import random
from collections import defaultdict

from utils.logger import get_logger

logger = get_logger(__name__)


class EmotionalMemorySystem:
    """
    Manages emotional memories and patterns for characters.
    Enables learning from emotional experiences like humans do.
    """
    
    def __init__(self, db_client):
        self.db = db_client
        self.emotions_collection = db_client.emotional_memories
        
    async def create_emotional_memory(
        self,
        character_id: str,
        event_type: str,
        event_context: Dict[str, Any],
        emotion_felt: str,
        intensity: float,
        trigger: Optional[str] = None
    ) -> str:
        """
        Create an emotional memory from an experience.
        
        Args:
            character_id: Character ID
            event_type: Type of event (social_criticism, achievement, etc.)
            event_context: Context of the event
            emotion_felt: Primary emotion experienced
            intensity: Emotional intensity (0-1)
            trigger: What triggered this emotion
            
        Returns:
            Memory ID
        """
        try:
            emotional_memory = {
                "character_id": character_id,
                "event_type": event_type,
                "event_context": event_context,
                "emotion_felt": emotion_felt,
                "intensity": intensity,
                "trigger": trigger,
                "timestamp": datetime.now(),
                "processed": False,
                "patterns_updated": False
            }
            
            result = await self.emotions_collection.insert_one(emotional_memory)
            
            # Update emotional patterns if similar experiences exist
            await self._update_emotional_patterns(character_id, event_type, emotion_felt)
            
            logger.debug(f"Created emotional memory for character {character_id}: {emotion_felt} from {event_type}")
            return str(result.inserted_id)
            
        except Exception as e:
            logger.error(f"Error creating emotional memory: {e}")
            return None
    
    async def _update_emotional_patterns(
        self,
        character_id: str,
        event_type: str,
        emotion_felt: str
    ):
        """Update recognized emotional patterns based on repeated experiences."""
        try:
            # Find similar past experiences
            similar_experiences = await self.emotions_collection.find({
                "character_id": character_id,
                "event_type": event_type,
                "timestamp": {"$gte": datetime.now() - timedelta(days=30)}
            }).to_list(length=20)
            
            if len(similar_experiences) >= 3:
                # Pattern detected - update character's emotional patterns
                emotion_counts = defaultdict(int)
                for exp in similar_experiences:
                    emotion_counts[exp["emotion_felt"]] += 1
                
                # Find dominant emotional response
                dominant_emotion = max(emotion_counts, key=emotion_counts.get)
                pattern_strength = emotion_counts[dominant_emotion] / len(similar_experiences)
                
                if pattern_strength > 0.6:  # 60% consistency = pattern
                    await self._store_emotional_pattern(
                        character_id,
                        event_type,
                        dominant_emotion,
                        pattern_strength
                    )
                    
        except Exception as e:
            logger.error(f"Error updating emotional patterns: {e}")
    
    async def _store_emotional_pattern(
        self,
        character_id: str,
        trigger_type: str,
        typical_response: str,
        pattern_strength: float
    ):
        """Store a recognized emotional pattern."""
        pattern = {
            "character_id": character_id,
            "trigger_type": trigger_type,
            "typical_response": typical_response,
            "pattern_strength": pattern_strength,
            "discovered_at": datetime.now(),
            "last_updated": datetime.now()
        }
        
        await self.db.emotional_patterns.update_one(
            {
                "character_id": character_id,
                "trigger_type": trigger_type
            },
            {"$set": pattern},
            upsert=True
        )
        
        logger.info(f"Stored emotional pattern for {character_id}: {trigger_type} → {typical_response}")
    
    async def predict_emotional_response(
        self,
        character_id: str,
        event_type: str,
        context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Predict likely emotional response based on past patterns.
        
        Returns:
            Predicted emotion and confidence level
        """
        try:
            # Check for established patterns
            pattern = await self.db.emotional_patterns.find_one({
                "character_id": character_id,
                "trigger_type": event_type
            })
            
            if pattern and pattern["pattern_strength"] > 0.7:
                # Strong pattern exists
                return {
                    "predicted_emotion": pattern["typical_response"],
                    "confidence": pattern["pattern_strength"],
                    "based_on_pattern": True
                }
            
            # No strong pattern - check recent similar experiences
            recent_similar = await self.emotions_collection.find({
                "character_id": character_id,
                "event_type": event_type,
                "timestamp": {"$gte": datetime.now() - timedelta(days=7)}
            }).sort("timestamp", -1).limit(5).to_list(length=5)
            
            if recent_similar:
                # Use most recent similar experience
                return {
                    "predicted_emotion": recent_similar[0]["emotion_felt"],
                    "confidence": 0.5,
                    "based_on_pattern": False
                }
            
            # No data - return neutral prediction
            return {
                "predicted_emotion": "curious",
                "confidence": 0.2,
                "based_on_pattern": False
            }
            
        except Exception as e:
            logger.error(f"Error predicting emotional response: {e}")
            return {
                "predicted_emotion": "neutral",
                "confidence": 0.1,
                "based_on_pattern": False
            }
    
    async def get_emotional_triggers(
        self,
        character_id: str,
        emotion: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Get events/contexts that trigger specific emotions.
        
        Args:
            character_id: Character ID
            emotion: Optional specific emotion to filter by
            
        Returns:
            List of triggers and their patterns
        """
        try:
            query = {"character_id": character_id}
            if emotion:
                query["typical_response"] = emotion
            
            patterns = await self.db.emotional_patterns.find(query).to_list(length=50)
            
            triggers = []
            for pattern in patterns:
                triggers.append({
                    "trigger": pattern["trigger_type"],
                    "emotion": pattern["typical_response"],
                    "strength": pattern["pattern_strength"],
                    "examples_count": await self.emotions_collection.count_documents({
                        "character_id": character_id,
                        "event_type": pattern["trigger_type"],
                        "emotion_felt": pattern["typical_response"]
                    })
                })
            
            return triggers
            
        except Exception as e:
            logger.error(f"Error getting emotional triggers: {e}")
            return []
    
    async def process_emotional_regulation(
        self,
        character_id: str,
        intense_emotion: str,
        regulation_strategy: str
    ) -> bool:
        """
        Learn emotional regulation strategies over time.
        
        Args:
            character_id: Character ID
            intense_emotion: The intense emotion experienced
            regulation_strategy: Strategy used (humor, withdrawal, etc.)
            
        Returns:
            Success status
        """
        try:
            # Store regulation attempt
            regulation_memory = {
                "character_id": character_id,
                "intense_emotion": intense_emotion,
                "regulation_strategy": regulation_strategy,
                "timestamp": datetime.now(),
                "effectiveness": None  # To be evaluated later
            }
            
            await self.db.emotion_regulation.insert_one(regulation_memory)
            
            # Check if this is becoming a pattern
            similar_attempts = await self.db.emotion_regulation.count_documents({
                "character_id": character_id,
                "intense_emotion": intense_emotion,
                "regulation_strategy": regulation_strategy,
                "timestamp": {"$gte": datetime.now() - timedelta(days=30)}
            })
            
            if similar_attempts >= 3:
                # Pattern forming - character is learning this coping mechanism
                logger.info(f"Character {character_id} developing coping pattern: {regulation_strategy} for {intense_emotion}")
            
            return True
            
        except Exception as e:
            logger.error(f"Error processing emotional regulation: {e}")
            return False