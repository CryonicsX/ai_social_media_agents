#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Relationship Tracking System for human-like character growth.
Manages unique relationship dynamics and social learning.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import random
from collections import defaultdict

from utils.logger import get_logger

logger = get_logger(__name__)


class RelationshipTracker:
    """
    Tracks and manages evolving relationships between characters and users.
    Each relationship develops unique patterns, inside jokes, boundaries, etc.
    """
    
    def __init__(self, db_client):
        self.db = db_client
        self.relationships_collection = db_client.character_relationships
        
    async def get_or_create_relationship(
        self,
        character_id: str,
        other_id: str,
        relationship_type: str = "user"
    ) -> Dict[str, Any]:
        """
        Get existing relationship or create new one.
        
        Args:
            character_id: Character ID
            other_id: Other party ID (user or character)
            relationship_type: Type of relationship (user/character)
            
        Returns:
            Relationship data
        """
        try:
            relationship = await self.relationships_collection.find_one({
                "character_id": character_id,
                "other_id": other_id
            })
            
            if not relationship:
                # Create new relationship
                relationship = {
                    "character_id": character_id,
                    "other_id": other_id,
                    "relationship_type": relationship_type,
                    "created_at": datetime.now(),
                    "last_interaction": datetime.now(),
                    "interaction_count": 0,
                    "trust_level": 0.5,  # Neutral starting point
                    "familiarity": 0.0,
                    "emotional_bond": 0.0,
                    "communication_style": "formal",
                    "shared_memories": [],
                    "inside_jokes": [],
                    "learned_boundaries": [],
                    "conflict_history": [],
                    "positive_moments": [],
                    "conversation_patterns": {
                        "typical_topics": [],
                        "avoided_topics": [],
                        "preferred_interaction_time": None,
                        "average_message_length": 0,
                        "emoji_usage": 0.0,
                        "formality_level": 1.0  # 0 = very casual, 1 = very formal
                    },
                    "relationship_phase": "acquaintance"  # acquaintance -> friend -> close
                }
                
                await self.relationships_collection.insert_one(relationship)
                logger.info(f"Created new relationship: {character_id} <-> {other_id}")
            
            return relationship
            
        except Exception as e:
            logger.error(f"Error getting/creating relationship: {e}")
            return None
    
    async def update_after_interaction(
        self,
        character_id: str,
        other_id: str,
        interaction_data: Dict[str, Any]
    ) -> bool:
        """
        Update relationship based on interaction.
        
        Args:
            character_id: Character ID
            other_id: Other party ID
            interaction_data: Data about the interaction
            
        Returns:
            Success status
        """
        try:
            relationship = await self.get_or_create_relationship(character_id, other_id)
            if not relationship:
                return False
            
            # Calculate relationship changes
            trust_change = self._calculate_trust_change(interaction_data)
            familiarity_increase = 0.02  # Small increase each interaction
            
            # Update basic metrics
            updates = {
                "$inc": {
                    "interaction_count": 1,
                    "trust_level": trust_change,
                    "familiarity": familiarity_increase
                },
                "$set": {
                    "last_interaction": datetime.now()
                }
            }
            
            # Track communication patterns
            if "message_length" in interaction_data:
                updates["$push"] = {
                    "conversation_patterns.message_lengths": interaction_data["message_length"]
                }
            
            # Detect and store special moments
            if interaction_data.get("laughed_together"):
                updates.setdefault("$push", {})["positive_moments"] = {
                    "type": "shared_laughter",
                    "context": interaction_data.get("context", ""),
                    "timestamp": datetime.now()
                }
            
            if interaction_data.get("learned_preference"):
                updates.setdefault("$push", {})["learned_boundaries"] = {
                    "type": "preference",
                    "detail": interaction_data["learned_preference"],
                    "timestamp": datetime.now()
                }
            
            # Update relationship phase if needed
            await self._update_relationship_phase(character_id, other_id, relationship)
            
            # Apply updates
            await self.relationships_collection.update_one(
                {
                    "character_id": character_id,
                    "other_id": other_id
                },
                updates
            )
            
            logger.debug(f"Updated relationship {character_id} <-> {other_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error updating relationship: {e}")
            return False
    
    def _calculate_trust_change(self, interaction_data: Dict[str, Any]) -> float:
        """Calculate trust level change based on interaction."""
        trust_change = 0.0
        
        # Positive trust builders
        if interaction_data.get("vulnerability_shared"):
            trust_change += 0.05
        if interaction_data.get("promise_kept"):
            trust_change += 0.03
        if interaction_data.get("supportive_response"):
            trust_change += 0.02
        
        # Negative trust impacts
        if interaction_data.get("conflict_occurred"):
            trust_change -= 0.04
        if interaction_data.get("boundary_violated"):
            trust_change -= 0.06
        if interaction_data.get("misunderstanding"):
            trust_change -= 0.02
        
        # Bound the change
        return max(-0.1, min(0.1, trust_change))
    
    async def _update_relationship_phase(
        self,
        character_id: str,
        other_id: str,
        relationship: Dict[str, Any]
    ):
        """Update relationship phase based on metrics."""
        try:
            current_phase = relationship.get("relationship_phase", "acquaintance")
            interaction_count = relationship.get("interaction_count", 0)
            trust_level = relationship.get("trust_level", 0.5)
            familiarity = relationship.get("familiarity", 0.0)
            
            new_phase = current_phase
            
            # Phase progression logic
            if current_phase == "acquaintance":
                if interaction_count > 10 and trust_level > 0.6 and familiarity > 0.3:
                    new_phase = "friend"
            elif current_phase == "friend":
                if interaction_count > 50 and trust_level > 0.8 and familiarity > 0.7:
                    new_phase = "close"
            
            # Phase regression logic (relationships can deteriorate)
            elif current_phase == "close":
                if trust_level < 0.5:
                    new_phase = "friend"
            elif current_phase == "friend":
                if trust_level < 0.3:
                    new_phase = "acquaintance"
            
            if new_phase != current_phase:
                await self.relationships_collection.update_one(
                    {
                        "character_id": character_id,
                        "other_id": other_id
                    },
                    {"$set": {"relationship_phase": new_phase}}
                )
                logger.info(f"Relationship phase changed: {character_id} <-> {other_id}: {current_phase} → {new_phase}")
                
        except Exception as e:
            logger.error(f"Error updating relationship phase: {e}")
    
    async def add_shared_memory(
        self,
        character_id: str,
        other_id: str,
        memory_type: str,
        content: str,
        emotional_significance: float = 0.5
    ):
        """
        Add a shared memory to the relationship.
        
        Args:
            character_id: Character ID
            other_id: Other party ID
            memory_type: Type of memory (joke, story, experience, etc.)
            content: Memory content
            emotional_significance: How significant this memory is (0-1)
        """
        try:
            shared_memory = {
                "type": memory_type,
                "content": content,
                "timestamp": datetime.now(),
                "emotional_significance": emotional_significance,
                "recall_count": 0
            }
            
            # Special handling for inside jokes
            if memory_type == "inside_joke":
                await self.relationships_collection.update_one(
                    {
                        "character_id": character_id,
                        "other_id": other_id
                    },
                    {"$push": {"inside_jokes": shared_memory}}
                )
            else:
                await self.relationships_collection.update_one(
                    {
                        "character_id": character_id,
                        "other_id": other_id
                    },
                    {"$push": {"shared_memories": shared_memory}}
                )
            
            logger.debug(f"Added shared memory: {memory_type} for {character_id} <-> {other_id}")
            
        except Exception as e:
            logger.error(f"Error adding shared memory: {e}")
    
    async def get_relationship_context(
        self,
        character_id: str,
        other_id: str
    ) -> Dict[str, Any]:
        """
        Get comprehensive relationship context for interaction.
        
        Returns:
            Relationship context including patterns, memories, style, etc.
        """
        try:
            relationship = await self.get_or_create_relationship(character_id, other_id)
            if not relationship:
                return {}
            
            # Calculate derived metrics
            relationship_age = (datetime.now() - relationship["created_at"]).days
            interaction_frequency = relationship["interaction_count"] / max(1, relationship_age)
            
            # Get recent shared memories
            recent_memories = sorted(
                relationship.get("shared_memories", []),
                key=lambda x: x["timestamp"],
                reverse=True
            )[:5]
            
            # Get inside jokes that might be relevant
            active_jokes = [
                joke for joke in relationship.get("inside_jokes", [])
                if joke.get("recall_count", 0) < 10  # Don't overuse jokes
            ]
            
            context = {
                "relationship_phase": relationship["relationship_phase"],
                "trust_level": relationship["trust_level"],
                "familiarity": relationship["familiarity"],
                "interaction_count": relationship["interaction_count"],
                "relationship_age_days": relationship_age,
                "interaction_frequency": interaction_frequency,
                "communication_style": relationship["communication_style"],
                "formality_level": relationship.get("conversation_patterns", {}).get("formality_level", 1.0),
                "emoji_usage": relationship.get("conversation_patterns", {}).get("emoji_usage", 0.0),
                "typical_topics": relationship.get("conversation_patterns", {}).get("typical_topics", []),
                "avoided_topics": relationship.get("conversation_patterns", {}).get("avoided_topics", []),
                "recent_memories": recent_memories,
                "inside_jokes": active_jokes,
                "learned_boundaries": relationship.get("learned_boundaries", []),
                "last_interaction": relationship.get("last_interaction"),
                "special_notes": self._generate_relationship_notes(relationship)
            }
            
            return context
            
        except Exception as e:
            logger.error(f"Error getting relationship context: {e}")
            return {}
    
    def _generate_relationship_notes(self, relationship: Dict[str, Any]) -> List[str]:
        """Generate special notes about the relationship."""
        notes = []
        
        # Trust-based notes
        trust = relationship.get("trust_level", 0.5)
        if trust > 0.8:
            notes.append("Deep trust established - can be more vulnerable")
        elif trust < 0.3:
            notes.append("Low trust - be cautious and rebuilding needed")
        
        # Frequency-based notes
        last_interaction = relationship.get("last_interaction")
        if last_interaction:
            days_since = (datetime.now() - last_interaction).days
            if days_since > 30:
                notes.append(f"Haven't talked in {days_since} days - acknowledge the gap")
            elif days_since == 0:
                notes.append("Multiple interactions today - maintain energy balance")
        
        # Pattern-based notes
        if len(relationship.get("conflict_history", [])) > 3:
            notes.append("History of conflicts - be extra thoughtful")
        
        if len(relationship.get("positive_moments", [])) > 10:
            notes.append("Many positive shared experiences to draw from")
        
        return notes
    
    async def adapt_communication_style(
        self,
        character_id: str,
        other_id: str,
        observed_style: Dict[str, Any]
    ):
        """
        Adapt communication style based on observed patterns.
        
        Args:
            character_id: Character ID
            other_id: Other party ID
            observed_style: Observed communication patterns
        """
        try:
            updates = {}
            
            # Update emoji usage pattern
            if "emoji_count" in observed_style:
                current_avg = await self._get_average_emoji_usage(character_id, other_id)
                new_avg = (current_avg * 0.8) + (observed_style["emoji_count"] * 0.2)
                updates["conversation_patterns.emoji_usage"] = new_avg
            
            # Update formality level
            if "formality_indicators" in observed_style:
                formal_score = observed_style["formality_indicators"]
                updates["conversation_patterns.formality_level"] = formal_score
                
                # Determine communication style
                if formal_score < 0.3:
                    updates["communication_style"] = "casual"
                elif formal_score < 0.7:
                    updates["communication_style"] = "friendly"
                else:
                    updates["communication_style"] = "formal"
            
            # Update typical topics
            if "discussed_topic" in observed_style:
                await self.relationships_collection.update_one(
                    {
                        "character_id": character_id,
                        "other_id": other_id
                    },
                    {
                        "$addToSet": {
                            "conversation_patterns.typical_topics": observed_style["discussed_topic"]
                        }
                    }
                )
            
            if updates:
                await self.relationships_collection.update_one(
                    {
                        "character_id": character_id,
                        "other_id": other_id
                    },
                    {"$set": updates}
                )
                
        except Exception as e:
            logger.error(f"Error adapting communication style: {e}")
    
    async def _get_average_emoji_usage(self, character_id: str, other_id: str) -> float:
        """Get average emoji usage in the relationship."""
        relationship = await self.relationships_collection.find_one({
            "character_id": character_id,
            "other_id": other_id
        })
        
        return relationship.get("conversation_patterns", {}).get("emoji_usage", 0.0) if relationship else 0.0