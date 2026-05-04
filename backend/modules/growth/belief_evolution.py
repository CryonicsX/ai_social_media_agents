#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Belief Evolution System for human-like character growth.
Manages worldview changes, core beliefs, and opinion formation over time.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import random
from enum import Enum

from utils.logger import get_logger

logger = get_logger(__name__)


class BeliefType(Enum):
    """Types of beliefs characters can hold."""
    WORLDVIEW = "worldview"  # Fundamental beliefs about the world
    VALUE = "value"  # Core values and principles
    OPINION = "opinion"  # Opinions on specific topics
    ASSUMPTION = "assumption"  # Working assumptions about things
    PREFERENCE = "preference"  # Personal preferences


class BeliefEvolutionSystem:
    """
    Tracks and evolves character beliefs based on experiences and learning.
    Enables realistic opinion changes and worldview shifts.
    """
    
    def __init__(self, db_client):
        self.db = db_client
        self.beliefs_collection = db_client.character_beliefs
        self.belief_changes_collection = db_client.belief_evolution_log
        
    async def initialize_core_beliefs(
        self,
        character_id: str,
        initial_beliefs: List[Dict[str, Any]]
    ):
        """
        Initialize character's core beliefs at creation.
        
        Args:
            character_id: Character ID
            initial_beliefs: List of initial beliefs with type, topic, stance, confidence
        """
        try:
            for belief in initial_beliefs:
                belief_entry = {
                    "character_id": character_id,
                    "belief_type": belief["type"],
                    "topic": belief["topic"],
                    "current_stance": belief["stance"],
                    "confidence": belief.get("confidence", 0.7),
                    "flexibility": belief.get("flexibility", 0.5),  # How open to change
                    "formed_at": datetime.now(),
                    "last_updated": datetime.now(),
                    "evolution_history": [{
                        "stance": belief["stance"],
                        "confidence": belief.get("confidence", 0.7),
                        "timestamp": datetime.now(),
                        "reason": "initial_belief"
                    }],
                    "supporting_experiences": [],
                    "challenging_experiences": []
                }
                
                await self.beliefs_collection.insert_one(belief_entry)
            
            logger.info(f"Initialized {len(initial_beliefs)} core beliefs for character {character_id}")
            
        except Exception as e:
            logger.error(f"Error initializing core beliefs: {e}")
    
    async def process_belief_challenge(
        self,
        character_id: str,
        topic: str,
        challenging_evidence: Dict[str, Any],
        source_credibility: float = 0.5
    ) -> Dict[str, Any]:
        """
        Process new information that challenges existing beliefs.
        
        Args:
            character_id: Character ID
            topic: Belief topic being challenged
            challenging_evidence: Evidence contradicting the belief
            source_credibility: How credible the source is (0-1)
            
        Returns:
            Result of belief processing
        """
        try:
            # Find relevant belief
            belief = await self.beliefs_collection.find_one({
                "character_id": character_id,
                "topic": topic
            })
            
            if not belief:
                # No existing belief - form new one
                return await self._form_new_belief(
                    character_id, topic, challenging_evidence, source_credibility
                )
            
            # Calculate impact based on various factors
            impact = self._calculate_challenge_impact(
                belief, challenging_evidence, source_credibility
            )
            
            # Store the challenging experience
            await self.beliefs_collection.update_one(
                {"_id": belief["_id"]},
                {
                    "$push": {
                        "challenging_experiences": {
                            "evidence": challenging_evidence,
                            "source_credibility": source_credibility,
                            "timestamp": datetime.now(),
                            "impact_score": impact
                        }
                    }
                }
            )
            
            # Determine if belief should change
            if impact > 0.7:  # Strong impact
                await self._evolve_belief(character_id, topic, belief, challenging_evidence)
                return {
                    "changed": True,
                    "impact": impact,
                    "message": "Belief significantly challenged and evolved"
                }
            elif impact > 0.4:  # Moderate impact
                await self._shake_belief_confidence(character_id, topic, belief, impact)
                return {
                    "changed": False,
                    "impact": impact,
                    "message": "Belief confidence shaken but not changed"
                }
            else:
                # Belief defended successfully - might even strengthen
                if random.random() < 0.3:  # 30% chance to strengthen when defended
                    await self._strengthen_belief(character_id, topic, belief)
                return {
                    "changed": False,
                    "impact": impact,
                    "message": "Belief defended against challenge"
                }
                
        except Exception as e:
            logger.error(f"Error processing belief challenge: {e}")
            return {"changed": False, "error": str(e)}
    
    def _calculate_challenge_impact(
        self,
        belief: Dict[str, Any],
        evidence: Dict[str, Any],
        source_credibility: float
    ) -> float:
        """Calculate how much challenging evidence impacts a belief."""
        # Base impact from source credibility
        impact = source_credibility * 0.4
        
        # Factor in belief flexibility
        flexibility = belief.get("flexibility", 0.5)
        impact += flexibility * 0.3
        
        # Factor in current confidence (lower confidence = more impact)
        current_confidence = belief.get("confidence", 0.7)
        impact += (1 - current_confidence) * 0.2
        
        # Factor in evidence strength
        evidence_strength = evidence.get("strength", 0.5)
        impact += evidence_strength * 0.3
        
        # Recent challenges make belief more vulnerable
        recent_challenges = [
            exp for exp in belief.get("challenging_experiences", [])
            if (datetime.now() - exp["timestamp"]).days < 7
        ]
        if len(recent_challenges) > 2:
            impact += 0.1
        
        # Long-held beliefs are harder to change
        belief_age = (datetime.now() - belief["formed_at"]).days
        if belief_age > 180:  # 6+ months
            impact *= 0.8
        elif belief_age > 365:  # 1+ year
            impact *= 0.6
        
        return min(1.0, max(0.0, impact))
    
    async def _evolve_belief(
        self,
        character_id: str,
        topic: str,
        belief: Dict[str, Any],
        new_evidence: Dict[str, Any]
    ):
        """Evolve a belief based on new evidence."""
        try:
            # Determine new stance
            old_stance = belief["current_stance"]
            new_stance = self._determine_new_stance(old_stance, new_evidence)
            
            # Lower confidence after change
            new_confidence = max(0.3, belief["confidence"] * 0.7)
            
            # Update belief
            evolution_entry = {
                "stance": new_stance,
                "confidence": new_confidence,
                "timestamp": datetime.now(),
                "reason": "challenged_by_evidence",
                "evidence_summary": new_evidence.get("summary", "")
            }
            
            await self.beliefs_collection.update_one(
                {"_id": belief["_id"]},
                {
                    "$set": {
                        "current_stance": new_stance,
                        "confidence": new_confidence,
                        "last_updated": datetime.now()
                    },
                    "$push": {
                        "evolution_history": evolution_entry
                    }
                }
            )
            
            # Log the change
            await self.belief_changes_collection.insert_one({
                "character_id": character_id,
                "topic": topic,
                "old_stance": old_stance,
                "new_stance": new_stance,
                "timestamp": datetime.now(),
                "trigger": "evidence_challenge"
            })
            
            logger.info(f"Belief evolved for {character_id} on {topic}: {old_stance} → {new_stance}")
            
        except Exception as e:
            logger.error(f"Error evolving belief: {e}")
    
    def _determine_new_stance(self, old_stance: str, evidence: Dict[str, Any]) -> str:
        """Determine new stance based on old stance and evidence."""
        # This is simplified - in reality would be more nuanced
        evidence_direction = evidence.get("direction", "neutral")
        
        # Map of stance transitions
        transitions = {
            "strongly_for": {
                "opposing": "moderately_for",
                "neutral": "strongly_for",
                "supporting": "strongly_for"
            },
            "moderately_for": {
                "opposing": "neutral",
                "neutral": "moderately_for",
                "supporting": "strongly_for"
            },
            "neutral": {
                "opposing": "moderately_against",
                "neutral": "neutral",
                "supporting": "moderately_for"
            },
            "moderately_against": {
                "opposing": "strongly_against",
                "neutral": "neutral",
                "supporting": "neutral"
            },
            "strongly_against": {
                "opposing": "strongly_against",
                "neutral": "strongly_against",
                "supporting": "moderately_against"
            }
        }
        
        return transitions.get(old_stance, {}).get(evidence_direction, old_stance)
    
    async def _shake_belief_confidence(
        self,
        character_id: str,
        topic: str,
        belief: Dict[str, Any],
        impact: float
    ):
        """Reduce confidence in a belief without changing stance."""
        new_confidence = max(0.2, belief["confidence"] - (impact * 0.3))
        
        await self.beliefs_collection.update_one(
            {"_id": belief["_id"]},
            {
                "$set": {
                    "confidence": new_confidence,
                    "last_updated": datetime.now()
                }
            }
        )
    
    async def _strengthen_belief(
        self,
        character_id: str,
        topic: str,
        belief: Dict[str, Any]
    ):
        """Strengthen a belief that was successfully defended."""
        new_confidence = min(1.0, belief["confidence"] + 0.05)
        
        await self.beliefs_collection.update_one(
            {"_id": belief["_id"]},
            {
                "$set": {
                    "confidence": new_confidence,
                    "last_updated": datetime.now()
                }
            }
        )
    
    async def _form_new_belief(
        self,
        character_id: str,
        topic: str,
        evidence: Dict[str, Any],
        source_credibility: float
    ) -> Dict[str, Any]:
        """Form a new belief on a topic."""
        try:
            # Determine initial stance based on evidence
            initial_stance = evidence.get("suggested_stance", "neutral")
            initial_confidence = min(0.8, source_credibility * 0.9)
            
            belief_entry = {
                "character_id": character_id,
                "belief_type": BeliefType.OPINION.value,
                "topic": topic,
                "current_stance": initial_stance,
                "confidence": initial_confidence,
                "flexibility": 0.7,  # New beliefs are more flexible
                "formed_at": datetime.now(),
                "last_updated": datetime.now(),
                "evolution_history": [{
                    "stance": initial_stance,
                    "confidence": initial_confidence,
                    "timestamp": datetime.now(),
                    "reason": "newly_formed"
                }],
                "supporting_experiences": [{
                    "evidence": evidence,
                    "source_credibility": source_credibility,
                    "timestamp": datetime.now()
                }],
                "challenging_experiences": []
            }
            
            await self.beliefs_collection.insert_one(belief_entry)
            
            return {
                "changed": True,
                "impact": 1.0,
                "message": "New belief formed"
            }
            
        except Exception as e:
            logger.error(f"Error forming new belief: {e}")
            return {"changed": False, "error": str(e)}
    
    async def get_character_beliefs(
        self,
        character_id: str,
        belief_type: Optional[str] = None,
        min_confidence: Optional[float] = None
    ) -> List[Dict[str, Any]]:
        """Get character's current beliefs."""
        try:
            query = {"character_id": character_id}
            
            if belief_type:
                query["belief_type"] = belief_type
            
            if min_confidence:
                query["confidence"] = {"$gte": min_confidence}
            
            beliefs = await self.beliefs_collection.find(query).to_list(length=100)
            
            # Format for return
            formatted_beliefs = []
            for belief in beliefs:
                formatted_beliefs.append({
                    "topic": belief["topic"],
                    "type": belief["belief_type"],
                    "stance": belief["current_stance"],
                    "confidence": belief["confidence"],
                    "flexibility": belief["flexibility"],
                    "age_days": (datetime.now() - belief["formed_at"]).days,
                    "times_evolved": len(belief["evolution_history"]) - 1,
                    "last_change": belief["evolution_history"][-1] if belief["evolution_history"] else None
                })
            
            return formatted_beliefs
            
        except Exception as e:
            logger.error(f"Error getting character beliefs: {e}")
            return []
    
    async def apply_cognitive_biases(
        self,
        character_id: str,
        new_information: Dict[str, Any],
        character_traits: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Apply cognitive biases to how information is processed.
        
        Args:
            character_id: Character ID
            new_information: New information to process
            character_traits: Character personality traits
            
        Returns:
            Biased interpretation of information
        """
        try:
            biased_info = new_information.copy()
            
            # Confirmation bias - stronger for less open characters
            openness = character_traits.get("openness", 5) / 10
            if random.random() > openness:
                # Check if info aligns with existing beliefs
                related_beliefs = await self.beliefs_collection.find({
                    "character_id": character_id,
                    "topic": {"$in": new_information.get("related_topics", [])}
                }).to_list(length=10)
                
                if related_beliefs:
                    # Bias interpretation based on existing beliefs
                    alignment = self._check_belief_alignment(new_information, related_beliefs)
                    if alignment < 0.3:  # Contradicts beliefs
                        biased_info["credibility"] = biased_info.get("credibility", 0.7) * 0.7
                        biased_info["importance"] = biased_info.get("importance", 0.5) * 0.8
                    elif alignment > 0.7:  # Confirms beliefs
                        biased_info["credibility"] = min(1.0, biased_info.get("credibility", 0.7) * 1.3)
                        biased_info["importance"] = min(1.0, biased_info.get("importance", 0.5) * 1.2)
            
            # Recency bias
            if "timestamp" in new_information:
                info_age = (datetime.now() - new_information["timestamp"]).days
                if info_age < 1:  # Very recent
                    biased_info["importance"] = min(1.0, biased_info.get("importance", 0.5) * 1.2)
            
            # Authority bias - based on conscientiousness
            conscientiousness = character_traits.get("conscientiousness", 5) / 10
            if new_information.get("source_authority", False) and random.random() < conscientiousness:
                biased_info["credibility"] = min(1.0, biased_info.get("credibility", 0.7) * 1.15)
            
            return biased_info
            
        except Exception as e:
            logger.error(f"Error applying cognitive biases: {e}")
            return new_information
    
    def _check_belief_alignment(
        self,
        information: Dict[str, Any],
        beliefs: List[Dict[str, Any]]
    ) -> float:
        """Check how well information aligns with existing beliefs."""
        # Simplified alignment check
        # In reality, this would use more sophisticated NLP/semantic analysis
        
        if not beliefs:
            return 0.5  # Neutral
        
        # For now, just return a random value weighted by belief confidence
        avg_confidence = sum(b["confidence"] for b in beliefs) / len(beliefs)
        
        # Higher confidence beliefs create stronger alignment/misalignment
        return random.uniform(0.3, 0.7) if avg_confidence < 0.7 else random.uniform(0.1, 0.9)