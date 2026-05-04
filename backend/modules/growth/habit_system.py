#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Habit Formation System for human-like character growth.
Manages routines, habits, and behavioral patterns that develop over time.
"""

from datetime import datetime, timedelta, time
from typing import List, Dict, Any, Optional
import random
from collections import defaultdict
from enum import Enum

from utils.logger import get_logger

logger = get_logger(__name__)


class HabitStrength(Enum):
    """Stages of habit formation."""
    EMERGING = "emerging"  # 1-7 days
    DEVELOPING = "developing"  # 7-21 days
    ESTABLISHED = "established"  # 21-66 days
    INGRAINED = "ingrained"  # 66+ days


class HabitSystem:
    """
    Manages habit formation and behavioral patterns for characters.
    Tracks routines, triggers, and habit strength over time.
    """
    
    def __init__(self, db_client):
        self.db = db_client
        self.habits_collection = db_client.character_habits
        self.habit_logs_collection = db_client.habit_execution_logs
        
    async def track_behavior(
        self,
        character_id: str,
        behavior_type: str,
        context: Dict[str, Any],
        timestamp: Optional[datetime] = None
    ):
        """
        Track a behavior that might become a habit.
        
        Args:
            character_id: Character ID
            behavior_type: Type of behavior (post_morning_coffee, check_mentions_lunch, etc.)
            context: Context of the behavior (time, trigger, platform, etc.)
            timestamp: When the behavior occurred
        """
        try:
            timestamp = timestamp or datetime.now()
            
            # Log the behavior
            behavior_log = {
                "character_id": character_id,
                "behavior_type": behavior_type,
                "context": context,
                "timestamp": timestamp,
                "hour_of_day": timestamp.hour,
                "day_of_week": timestamp.weekday(),
                "platform": context.get("platform"),
                "trigger": context.get("trigger"),
                "success": context.get("success", True)
            }
            
            await self.habit_logs_collection.insert_one(behavior_log)
            
            # Check if this is forming a pattern
            await self._analyze_habit_formation(character_id, behavior_type)
            
        except Exception as e:
            logger.error(f"Error tracking behavior: {e}")
    
    async def _analyze_habit_formation(
        self,
        character_id: str,
        behavior_type: str
    ):
        """Analyze if a behavior is becoming a habit."""
        try:
            # Get recent occurrences of this behavior
            cutoff_date = datetime.now() - timedelta(days=30)
            recent_behaviors = await self.habit_logs_collection.find({
                "character_id": character_id,
                "behavior_type": behavior_type,
                "timestamp": {"$gte": cutoff_date}
            }).sort("timestamp", -1).to_list(length=100)
            
            if len(recent_behaviors) < 3:
                return  # Not enough data
            
            # Analyze patterns
            time_patterns = self._analyze_time_patterns(recent_behaviors)
            trigger_patterns = self._analyze_trigger_patterns(recent_behaviors)
            
            # Check if habit already exists
            existing_habit = await self.habits_collection.find_one({
                "character_id": character_id,
                "behavior_type": behavior_type
            })
            
            if existing_habit:
                # Update existing habit
                await self._update_habit_strength(character_id, behavior_type, recent_behaviors)
            else:
                # Check if pattern is strong enough to form habit
                if time_patterns["consistency"] > 0.6 or trigger_patterns["consistency"] > 0.7:
                    await self._create_new_habit(
                        character_id,
                        behavior_type,
                        time_patterns,
                        trigger_patterns,
                        recent_behaviors
                    )
                    
        except Exception as e:
            logger.error(f"Error analyzing habit formation: {e}")
    
    def _analyze_time_patterns(self, behaviors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze temporal patterns in behaviors."""
        hour_counts = defaultdict(int)
        day_counts = defaultdict(int)
        
        for behavior in behaviors:
            hour_counts[behavior["hour_of_day"]] += 1
            day_counts[behavior["day_of_week"]] += 1
        
        # Find most common time
        most_common_hour = max(hour_counts, key=hour_counts.get) if hour_counts else None
        hour_consistency = hour_counts[most_common_hour] / len(behaviors) if most_common_hour else 0
        
        # Check if it's time-based
        time_variance = len(set(b["hour_of_day"] for b in behaviors))
        is_time_based = time_variance <= 3  # Within 3-hour window
        
        return {
            "most_common_hour": most_common_hour,
            "consistency": hour_consistency,
            "is_time_based": is_time_based,
            "time_window": f"{most_common_hour-1}:00-{most_common_hour+1}:00" if is_time_based else None
        }
    
    def _analyze_trigger_patterns(self, behaviors: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Analyze trigger patterns in behaviors."""
        trigger_counts = defaultdict(int)
        
        for behavior in behaviors:
            if behavior.get("trigger"):
                trigger_counts[behavior["trigger"]] += 1
        
        if not trigger_counts:
            return {"consistency": 0, "primary_trigger": None}
        
        most_common_trigger = max(trigger_counts, key=trigger_counts.get)
        trigger_consistency = trigger_counts[most_common_trigger] / len(behaviors)
        
        return {
            "primary_trigger": most_common_trigger,
            "consistency": trigger_consistency,
            "all_triggers": list(trigger_counts.keys())
        }
    
    async def _create_new_habit(
        self,
        character_id: str,
        behavior_type: str,
        time_patterns: Dict[str, Any],
        trigger_patterns: Dict[str, Any],
        recent_behaviors: List[Dict[str, Any]]
    ):
        """Create a new habit entry."""
        try:
            first_occurrence = min(recent_behaviors, key=lambda x: x["timestamp"])
            days_practicing = (datetime.now() - first_occurrence["timestamp"]).days
            
            # Determine habit strength
            if days_practicing < 7:
                strength = HabitStrength.EMERGING
            elif days_practicing < 21:
                strength = HabitStrength.DEVELOPING
            elif days_practicing < 66:
                strength = HabitStrength.ESTABLISHED
            else:
                strength = HabitStrength.INGRAINED
            
            habit = {
                "character_id": character_id,
                "behavior_type": behavior_type,
                "created_at": datetime.now(),
                "first_occurrence": first_occurrence["timestamp"],
                "strength": strength.value,
                "execution_count": len(recent_behaviors),
                "days_practicing": days_practicing,
                "time_pattern": time_patterns,
                "trigger_pattern": trigger_patterns,
                "success_rate": sum(1 for b in recent_behaviors if b.get("success", True)) / len(recent_behaviors),
                "last_executed": recent_behaviors[0]["timestamp"],
                "is_active": True,
                "disruption_count": 0
            }
            
            await self.habits_collection.insert_one(habit)
            logger.info(f"New habit formed for {character_id}: {behavior_type}")
            
        except Exception as e:
            logger.error(f"Error creating new habit: {e}")
    
    async def _update_habit_strength(
        self,
        character_id: str,
        behavior_type: str,
        recent_behaviors: List[Dict[str, Any]]
    ):
        """Update strength of existing habit."""
        try:
            habit = await self.habits_collection.find_one({
                "character_id": character_id,
                "behavior_type": behavior_type
            })
            
            if not habit:
                return
            
            # Calculate days practicing
            days_practicing = (datetime.now() - habit["first_occurrence"]).days
            
            # Determine new strength
            if days_practicing < 7:
                new_strength = HabitStrength.EMERGING
            elif days_practicing < 21:
                new_strength = HabitStrength.DEVELOPING
            elif days_practicing < 66:
                new_strength = HabitStrength.ESTABLISHED
            else:
                new_strength = HabitStrength.INGRAINED
            
            # Check for disruptions
            last_execution = recent_behaviors[0]["timestamp"]
            days_since_last = (datetime.now() - last_execution).days
            
            disruption_detected = False
            if habit["time_pattern"]["is_time_based"] and days_since_last > 3:
                disruption_detected = True
            
            # Update habit
            updates = {
                "strength": new_strength.value,
                "days_practicing": days_practicing,
                "last_executed": last_execution,
                "execution_count": habit["execution_count"] + len(recent_behaviors),
                "success_rate": sum(1 for b in recent_behaviors if b.get("success", True)) / len(recent_behaviors)
            }
            
            if disruption_detected:
                updates["disruption_count"] = habit.get("disruption_count", 0) + 1
                if updates["disruption_count"] > 5:
                    updates["is_active"] = False  # Habit is broken
            
            await self.habits_collection.update_one(
                {
                    "character_id": character_id,
                    "behavior_type": behavior_type
                },
                {"$set": updates}
            )
            
        except Exception as e:
            logger.error(f"Error updating habit strength: {e}")
    
    async def get_active_habits(
        self,
        character_id: str,
        time_context: Optional[datetime] = None
    ) -> List[Dict[str, Any]]:
        """
        Get active habits for a character, optionally filtered by time context.
        
        Args:
            character_id: Character ID
            time_context: Optional time to filter time-based habits
            
        Returns:
            List of active habits
        """
        try:
            query = {
                "character_id": character_id,
                "is_active": True
            }
            
            habits = await self.habits_collection.find(query).to_list(length=50)
            
            if time_context:
                # Filter time-based habits
                current_hour = time_context.hour
                relevant_habits = []
                
                for habit in habits:
                    if habit["time_pattern"]["is_time_based"]:
                        habit_hour = habit["time_pattern"]["most_common_hour"]
                        if abs(current_hour - habit_hour) <= 1:  # Within 1 hour window
                            relevant_habits.append(habit)
                    else:
                        relevant_habits.append(habit)
                
                return relevant_habits
            
            return habits
            
        except Exception as e:
            logger.error(f"Error getting active habits: {e}")
            return []
    
    async def should_execute_habit(
        self,
        character_id: str,
        behavior_type: str,
        current_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Determine if a habit should be executed based on current context.
        
        Returns:
            Dict with should_execute boolean and confidence level
        """
        try:
            habit = await self.habits_collection.find_one({
                "character_id": character_id,
                "behavior_type": behavior_type,
                "is_active": True
            })
            
            if not habit:
                return {"should_execute": False, "confidence": 0.0, "reason": "no_habit"}
            
            current_time = current_context.get("timestamp", datetime.now())
            
            # Check time-based execution
            if habit["time_pattern"]["is_time_based"]:
                habit_hour = habit["time_pattern"]["most_common_hour"]
                current_hour = current_time.hour
                
                if abs(current_hour - habit_hour) > 2:
                    return {"should_execute": False, "confidence": 0.2, "reason": "wrong_time"}
            
            # Check trigger-based execution
            if habit["trigger_pattern"]["primary_trigger"]:
                current_trigger = current_context.get("trigger")
                if current_trigger != habit["trigger_pattern"]["primary_trigger"]:
                    return {"should_execute": False, "confidence": 0.3, "reason": "wrong_trigger"}
            
            # Check if enough time has passed since last execution
            hours_since_last = (current_time - habit["last_executed"]).total_seconds() / 3600
            
            # Habits shouldn't execute too frequently
            if hours_since_last < 6:  # Minimum 6 hours between executions
                return {"should_execute": False, "confidence": 0.1, "reason": "too_soon"}
            
            # Calculate execution confidence based on habit strength
            strength_confidence = {
                HabitStrength.EMERGING.value: 0.6,
                HabitStrength.DEVELOPING.value: 0.75,
                HabitStrength.ESTABLISHED.value: 0.85,
                HabitStrength.INGRAINED.value: 0.95
            }
            
            confidence = strength_confidence.get(habit["strength"], 0.5)
            
            # Add some randomness for realism
            if habit["strength"] != HabitStrength.INGRAINED.value:
                confidence *= random.uniform(0.8, 1.0)
            
            return {
                "should_execute": confidence > 0.5,
                "confidence": confidence,
                "reason": "habit_match",
                "habit_strength": habit["strength"]
            }
            
        except Exception as e:
            logger.error(f"Error checking habit execution: {e}")
            return {"should_execute": False, "confidence": 0.0, "reason": "error"}
    
    async def break_habit(
        self,
        character_id: str,
        behavior_type: str,
        reason: str = "conscious_decision"
    ):
        """
        Break or disrupt a habit.
        
        Args:
            character_id: Character ID
            behavior_type: Type of behavior
            reason: Reason for breaking the habit
        """
        try:
            await self.habits_collection.update_one(
                {
                    "character_id": character_id,
                    "behavior_type": behavior_type
                },
                {
                    "$set": {
                        "is_active": False,
                        "broken_at": datetime.now(),
                        "break_reason": reason
                    }
                }
            )
            
            logger.info(f"Habit broken for {character_id}: {behavior_type} - {reason}")
            
        except Exception as e:
            logger.error(f"Error breaking habit: {e}")
    
    async def get_habit_summary(self, character_id: str) -> Dict[str, Any]:
        """Get summary of character's habits."""
        try:
            habits = await self.habits_collection.find({
                "character_id": character_id
            }).to_list(length=100)
            
            active_habits = [h for h in habits if h["is_active"]]
            broken_habits = [h for h in habits if not h["is_active"]]
            
            # Categorize by strength
            strength_breakdown = defaultdict(int)
            for habit in active_habits:
                strength_breakdown[habit["strength"]] += 1
            
            # Find strongest habits
            strongest_habits = sorted(
                active_habits,
                key=lambda h: (h["days_practicing"], h["execution_count"]),
                reverse=True
            )[:5]
            
            return {
                "total_habits": len(habits),
                "active_habits": len(active_habits),
                "broken_habits": len(broken_habits),
                "strength_breakdown": dict(strength_breakdown),
                "strongest_habits": [
                    {
                        "behavior": h["behavior_type"],
                        "strength": h["strength"],
                        "days": h["days_practicing"],
                        "success_rate": h["success_rate"]
                    }
                    for h in strongest_habits
                ]
            }
            
        except Exception as e:
            logger.error(f"Error getting habit summary: {e}")
            return {}