#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Strategic Learning System for goal-oriented character adaptation.
Tracks what communication strategies work best for achieving specific goals.
"""

from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional
import re
from collections import defaultdict

from utils.logger import get_logger

logger = get_logger(__name__)


class StrategicLearningSystem:
    """
    Tracks and learns which strategies work best for achieving specific goals.
    Enables characters to adapt their approach based on goal effectiveness.
    """
    
    def __init__(self, db_client):
        self.db = db_client
        self.strategic_insights_collection = db_client.strategic_insights
        self.strategy_experiments_collection = db_client.strategy_experiments
        self.goal_outcomes_collection = db_client.goal_outcomes
        
    async def track_goal_outcome(
        self,
        character_id: str,
        goal_type: str,
        communication_style: Dict[str, Any],
        content: str,
        outcome_metrics: Dict[str, Any],
        context: Dict[str, Any] = None
    ):
        """
        Track the outcome of a goal-oriented interaction.
        
        Args:
            character_id: Character ID
            goal_type: Type of goal (e.g., "convert_to_bitfoot", "increase_engagement")
            communication_style: Style used (caps, punctuation, emojis, etc.)
            content: The actual content posted
            outcome_metrics: Success metrics (likes, replies, conversions, etc.)
            context: Additional context (platform, time, etc.)
        """
        try:
            # Extract communication patterns
            patterns = self._extract_communication_patterns(content, communication_style)
            
            # Calculate effectiveness score
            effectiveness_score = self._calculate_effectiveness(outcome_metrics, goal_type)
            
            # Store the outcome
            outcome_record = {
                "character_id": character_id,
                "goal_type": goal_type,
                "communication_patterns": patterns,
                "content_sample": content[:200],  # Store sample for analysis
                "outcome_metrics": outcome_metrics,
                "effectiveness_score": effectiveness_score,
                "context": context or {},
                "timestamp": datetime.now()
            }
            
            await self.goal_outcomes_collection.insert_one(outcome_record)
            
            # Analyze if this reveals a new strategic insight
            await self._analyze_for_strategic_insights(character_id, goal_type, patterns, effectiveness_score)
            
            logger.debug(f"Tracked goal outcome for {character_id}: {goal_type} with effectiveness {effectiveness_score}")
            
        except Exception as e:
            logger.error(f"Error tracking goal outcome: {e}")
    
    def _extract_communication_patterns(self, content: str, style_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract communication patterns from content and style data."""
        patterns = {}
        
        # Text analysis patterns
        patterns["all_caps_ratio"] = len(re.findall(r'[A-Z]{2,}', content)) / max(1, len(content.split()))
        patterns["punctuation_density"] = len(re.findall(r'[.!?]', content)) / max(1, len(content.split()))
        patterns["emoji_count"] = len(re.findall(r'[😀-🙏🌀-🗿🚀-🛿]', content))
        patterns["hashtag_count"] = len(re.findall(r'#\w+', content))
        patterns["exclamation_count"] = content.count('!')
        patterns["question_count"] = content.count('?')
        patterns["word_count"] = len(content.split())
        patterns["character_count"] = len(content)
        
        # Style-based patterns
        patterns["formality_level"] = style_data.get("formality_level", 0.5)
        patterns["emotional_intensity"] = style_data.get("emotional_intensity", 0.5)
        patterns["directness"] = style_data.get("directness", 0.5)
        
        # Advanced patterns
        patterns["uses_numbers"] = bool(re.search(r'\d+', content))
        patterns["uses_mentions"] = bool(re.search(r'@\w+', content))
        patterns["uses_links"] = bool(re.search(r'http[s]?://', content))
        patterns["personal_pronouns"] = len(re.findall(r'\b(I|me|my|mine|we|us|our|ours)\b', content, re.IGNORECASE))
        
        return patterns
    
    def _calculate_effectiveness(self, metrics: Dict[str, Any], goal_type: str) -> float:
        """Calculate effectiveness score based on goal type and metrics."""
        effectiveness = 0.0
        
        if goal_type == "convert_to_bitfoot":
            # Conversion-focused metrics
            effectiveness += metrics.get("clicks", 0) * 0.4
            effectiveness += metrics.get("sign_ups", 0) * 1.0
            effectiveness += metrics.get("replies", 0) * 0.2
            effectiveness += metrics.get("shares", 0) * 0.3
            effectiveness += metrics.get("engagement_rate", 0) * 0.5
            
        elif goal_type == "increase_engagement":
            # Engagement-focused metrics
            effectiveness += metrics.get("likes", 0) * 0.1
            effectiveness += metrics.get("replies", 0) * 0.4
            effectiveness += metrics.get("shares", 0) * 0.3
            effectiveness += metrics.get("saves", 0) * 0.2
            effectiveness += metrics.get("engagement_rate", 0) * 0.8
            
        elif goal_type == "build_authority":
            # Authority-building metrics
            effectiveness += metrics.get("expert_replies", 0) * 0.5
            effectiveness += metrics.get("quality_mentions", 0) * 0.4
            effectiveness += metrics.get("follows", 0) * 0.3
            effectiveness += metrics.get("thought_leadership_score", 0) * 0.6
            
        else:
            # General effectiveness
            effectiveness += metrics.get("likes", 0) * 0.2
            effectiveness += metrics.get("replies", 0) * 0.3
            effectiveness += metrics.get("shares", 0) * 0.3
            effectiveness += metrics.get("engagement_rate", 0) * 0.5
        
        return min(effectiveness, 10.0)  # Cap at 10
    
    async def _analyze_for_strategic_insights(
        self,
        character_id: str,
        goal_type: str,
        patterns: Dict[str, Any],
        effectiveness_score: float
    ):
        """Analyze if this outcome reveals strategic insights."""
        try:
            # Get recent outcomes for comparison
            recent_outcomes = await self.goal_outcomes_collection.find({
                "character_id": character_id,
                "goal_type": goal_type,
                "timestamp": {"$gte": datetime.now() - timedelta(days=7)}
            }).to_list(length=50)
            
            if len(recent_outcomes) < 5:
                return  # Need more data
            
            # Analyze pattern effectiveness
            pattern_performance = defaultdict(list)
            
            for outcome in recent_outcomes:
                outcome_patterns = outcome["communication_patterns"]
                outcome_effectiveness = outcome["effectiveness_score"]
                
                for pattern_name, pattern_value in outcome_patterns.items():
                    pattern_performance[pattern_name].append({
                        "value": pattern_value,
                        "effectiveness": outcome_effectiveness
                    })
            
            # Find significant patterns
            insights = []
            for pattern_name, performance_data in pattern_performance.items():
                insight = self._find_pattern_insight(pattern_name, performance_data, goal_type)
                if insight:
                    insights.append(insight)
            
            # Store significant insights
            for insight in insights:
                await self._store_strategic_insight(character_id, goal_type, insight)
                
        except Exception as e:
            logger.error(f"Error analyzing strategic insights: {e}")
    
    def _find_pattern_insight(self, pattern_name: str, performance_data: List[Dict], goal_type: str) -> Optional[Dict]:
        """Find insights from pattern performance data."""
        if len(performance_data) < 3:
            return None
        
        # Separate high and low values - ensure numeric comparison
        try:
            # Filter out non-numeric values and convert to float
            numeric_data = []
            for item in performance_data:
                try:
                    numeric_value = float(item["value"]) if item["value"] is not None else 0.0
                    numeric_data.append({
                        "value": numeric_value,
                        "effectiveness": float(item["effectiveness"]) if item["effectiveness"] is not None else 0.0
                    })
                except (ValueError, TypeError):
                    # Skip non-numeric values
                    continue
            
            if len(numeric_data) < 3:
                return None
                
            sorted_data = sorted(numeric_data, key=lambda x: x["value"])
        except Exception as e:
            logger.warning(f"Error processing pattern data for {pattern_name}: {e}")
            return None
        
        # Compare top 30% vs bottom 30%
        top_30_percent = sorted_data[-len(sorted_data)//3:]
        bottom_30_percent = sorted_data[:len(sorted_data)//3]
        
        if not top_30_percent or not bottom_30_percent:
            return None
        
        # Calculate average effectiveness
        top_avg = sum(d["effectiveness"] for d in top_30_percent) / len(top_30_percent)
        bottom_avg = sum(d["effectiveness"] for d in bottom_30_percent) / len(bottom_30_percent)
        
        # Check for significant difference (>20% improvement)
        if top_avg > bottom_avg * 1.2:
            return {
                "pattern": pattern_name,
                "recommendation": "increase",
                "effectiveness_boost": (top_avg - bottom_avg) / bottom_avg,
                "confidence": min(len(performance_data) / 10, 1.0),
                "sample_size": len(performance_data)
            }
        elif bottom_avg > top_avg * 1.2:
            return {
                "pattern": pattern_name,
                "recommendation": "decrease", 
                "effectiveness_boost": (bottom_avg - top_avg) / top_avg,
                "confidence": min(len(performance_data) / 10, 1.0),
                "sample_size": len(performance_data)
            }
        
        return None
    
    async def _store_strategic_insight(self, character_id: str, goal_type: str, insight: Dict[str, Any]):
        """Store a strategic insight if it's new or significantly different."""
        try:
            # Check if similar insight already exists
            existing = await self.strategic_insights_collection.find_one({
                "character_id": character_id,
                "goal_type": goal_type,
                "pattern": insight["pattern"]
            })
            
            if existing:
                # Update if confidence is higher
                if insight["confidence"] > existing.get("confidence", 0):
                    await self.strategic_insights_collection.update_one(
                        {"_id": existing["_id"]},
                        {
                            "$set": {
                                **insight,
                                "updated_at": datetime.now(),
                                "times_confirmed": existing.get("times_confirmed", 0) + 1
                            }
                        }
                    )
            else:
                # Create new insight
                insight_record = {
                    "character_id": character_id,
                    "goal_type": goal_type,
                    **insight,
                    "created_at": datetime.now(),
                    "updated_at": datetime.now(),
                    "times_confirmed": 1,
                    "applied_count": 0
                }
                
                await self.strategic_insights_collection.insert_one(insight_record)
                
                # Create memory entry for the character
                await self._create_strategic_memory(character_id, goal_type, insight)
                
                logger.info(f"New strategic insight for {character_id}: {insight['pattern']} -> {insight['recommendation']} for {goal_type}")
                
        except Exception as e:
            logger.error(f"Error storing strategic insight: {e}")
    
    async def _create_strategic_memory(self, character_id: str, goal_type: str, insight: Dict[str, Any]):
        """Create a memory entry about the strategic insight."""
        try:
            pattern_name = insight["pattern"]
            recommendation = insight["recommendation"]
            boost = insight["effectiveness_boost"]
            
            # Create human-readable insight text
            if pattern_name == "all_caps_ratio" and recommendation == "increase":
                memory_text = f"I've noticed that {goal_type} users respond {boost:.1%} better to tweets with more ALL CAPS words. This strategy is working."
            elif pattern_name == "punctuation_density" and recommendation == "decrease":
                memory_text = f"For {goal_type}, using less punctuation seems to work {boost:.1%} better. People prefer casual style."
            elif pattern_name == "emoji_count" and recommendation == "increase":
                memory_text = f"Adding more emojis to {goal_type} content improves effectiveness by {boost:.1%}. Emojis help engagement."
            elif pattern_name == "exclamation_count" and recommendation == "increase":
                memory_text = f"Using more exclamation marks for {goal_type} content boosts results by {boost:.1%}. Enthusiasm works!"
            else:
                memory_text = f"I learned that adjusting {pattern_name} by {recommendation}ing it improves {goal_type} effectiveness by {boost:.1%}."
            
            # Store in memories collection
            memory_entry = {
                "character_id": character_id,
                "text": memory_text,
                "memory_type": "strategic_insight",
                "importance": 8,  # High importance for strategic learning
                "emotional_valence": "positive",
                "tags": [goal_type, "strategy", "learning", pattern_name],
                "timestamp": datetime.now(),
                "last_accessed": datetime.now(),
                "access_count": 0,
                "associated_users": [],
                "confidence": insight["confidence"],
                "metadata": {
                    "goal_type": goal_type,
                    "pattern": pattern_name,
                    "recommendation": recommendation,
                    "effectiveness_boost": boost,
                    "strategic_insight": True
                }
            }
            
            await self.db.memories.insert_one(memory_entry)
            
        except Exception as e:
            logger.error(f"Error creating strategic memory: {e}")
    
    async def get_strategic_recommendations(
        self,
        character_id: str,
        goal_type: str,
        current_style: Dict[str, Any] = None
    ) -> List[Dict[str, Any]]:
        """Get strategic recommendations for achieving a specific goal."""
        try:
            # Get active strategic insights for this goal
            insights = await self.strategic_insights_collection.find({
                "character_id": character_id,
                "goal_type": goal_type,
                "confidence": {"$gte": 0.3}  # Only confident insights
            }).sort("confidence", -1).to_list(length=10)
            
            recommendations = []
            for insight in insights:
                rec = {
                    "pattern": insight["pattern"],
                    "action": insight["recommendation"],
                    "expected_boost": insight["effectiveness_boost"],
                    "confidence": insight["confidence"],
                    "times_confirmed": insight.get("times_confirmed", 1)
                }
                
                # Add specific guidance
                if insight["pattern"] == "all_caps_ratio" and insight["recommendation"] == "increase":
                    rec["guidance"] = "Use MORE CAPS WORDS for emphasis"
                elif insight["pattern"] == "punctuation_density" and insight["recommendation"] == "decrease":
                    rec["guidance"] = "Use less punctuation keep it casual"
                elif insight["pattern"] == "emoji_count" and insight["recommendation"] == "increase":
                    rec["guidance"] = "Add more emojis for engagement 🚀"
                elif insight["pattern"] == "exclamation_count" and insight["recommendation"] == "increase":
                    rec["guidance"] = "Use more exclamation marks to show excitement!"
                
                recommendations.append(rec)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting strategic recommendations: {e}")
            return []
    
    async def apply_strategic_insights(
        self,
        character_id: str,
        goal_type: str,
        content: str,
        style_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Apply strategic insights to optimize content for goal achievement."""
        try:
            recommendations = await self.get_strategic_recommendations(character_id, goal_type)
            
            if not recommendations:
                return {"content": content, "style_context": style_context}
            
            optimized_content = content
            optimized_style = style_context.copy()
            
            for rec in recommendations:
                if rec["confidence"] < 0.5:
                    continue  # Skip low-confidence recommendations
                
                pattern = rec["pattern"]
                action = rec["action"]
                
                # Apply content modifications
                if pattern == "all_caps_ratio" and action == "increase":
                    # Convert some words to caps
                    words = optimized_content.split()
                    for i, word in enumerate(words):
                        if len(word) > 3 and not word.isupper() and i % 4 == 0:  # Every 4th word
                            words[i] = word.upper()
                    optimized_content = " ".join(words)
                
                elif pattern == "punctuation_density" and action == "decrease":
                    # Remove some punctuation
                    optimized_content = re.sub(r'\.(?!\w)', '', optimized_content)  # Remove periods except in domains
                
                elif pattern == "emoji_count" and action == "increase":
                    # Add relevant emojis
                    if goal_type == "convert_to_bitfoot":
                        optimized_content += " 🚀💼"
                    else:
                        optimized_content += " 🔥💯"
                
                elif pattern == "exclamation_count" and action == "increase":
                    # Add exclamation marks
                    optimized_content = re.sub(r'[.!]$', '!', optimized_content)
                    if not optimized_content.endswith('!'):
                        optimized_content += "!"
                
                # Update style context
                if pattern in optimized_style:
                    if action == "increase":
                        optimized_style[pattern] = min(1.0, optimized_style[pattern] * 1.2)
                    else:
                        optimized_style[pattern] = max(0.0, optimized_style[pattern] * 0.8)
                
                # Track that we applied this insight
                await self.strategic_insights_collection.update_one(
                    {
                        "character_id": character_id,
                        "goal_type": goal_type,
                        "pattern": pattern
                    },
                    {"$inc": {"applied_count": 1}}
                )
            
            return {
                "content": optimized_content,
                "style_context": optimized_style,
                "applied_insights": [r["pattern"] for r in recommendations if r["confidence"] >= 0.5]
            }
            
        except Exception as e:
            logger.error(f"Error applying strategic insights: {e}")
            return {"content": content, "style_context": style_context}