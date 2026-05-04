#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character Data Model

This module defines the Character class which represents an AI character agent
with its properties, state, and behavior patterns. The class handles character
data management, serialization, and persona generation for LLM interactions.
"""

import logging
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Union
from dataclasses import dataclass, field
import re
from enum import Enum

logger = logging.getLogger(__name__)

class ValidationError(Exception):
    """Character validation error."""
    pass

class CharacterDataType(Enum):
    """Valid character data types."""
    STRING = "string"
    INTEGER = "integer"
    FLOAT = "float"
    BOOLEAN = "boolean"
    LIST = "list"
    DICT = "dict"

class CharacterValidator:
    """Validates character data and fields."""
    
    BIO_VALIDATION_RULES = {
        "name": {"required": True, "type": str, "min_length": 1, "max_length": 100},
        "age": {"required": False, "type": int, "min_value": 1, "max_value": 150},
        "location": {"required": False, "type": str, "max_length": 200},
        "occupation": {"required": False, "type": str, "max_length": 200},
        "education": {"required": False, "type": str, "max_length": 300},
        "interests": {"required": False, "type": list, "max_items": 20}
    }
    
    PERSONALITY_TRAITS = [
        "curiosity", "empathy", "humor", "wit", "openness", 
        "conscientiousness", "extraversion", "agreeableness", "neuroticism"
    ]
    
    @classmethod
    def validate_bio(cls, bio: Dict[str, Any]) -> Dict[str, Any]:
        """Validate biographical information."""
        errors = []
        warnings = []
        
        for field, rules in cls.BIO_VALIDATION_RULES.items():
            value = bio.get(field)
            
            # Check required fields
            if rules.get("required", False) and not value:
                errors.append(f"Required bio field '{field}' is missing")
                continue
            
            if value is None:
                continue  # Optional field not provided
            
            # Check data type
            expected_type = rules.get("type")
            if expected_type and not isinstance(value, expected_type):
                errors.append(f"Bio field '{field}' must be of type {expected_type.__name__}")
                continue
            
            # Check string constraints
            if isinstance(value, str):
                if "min_length" in rules and len(value) < rules["min_length"]:
                    errors.append(f"Bio field '{field}' must be at least {rules['min_length']} characters")
                if "max_length" in rules and len(value) > rules["max_length"]:
                    warnings.append(f"Bio field '{field}' exceeds recommended length of {rules['max_length']} characters")
                
                # Validate name format - allow Unicode characters, numbers, and common symbols
                if field == "name":
                    # Only warn if name contains control characters or is mostly symbols
                    if re.search(r'[\x00-\x1f\x7f-\x9f]', value):  # Control characters
                        warnings.append("Name contains control characters")
                    elif len(re.findall(r'[^\w\s\'-.]', value, re.UNICODE)) > len(value) / 2:  # More than 50% special chars
                        warnings.append("Name contains many special characters")
            
            # Check integer constraints
            if isinstance(value, int):
                if "min_value" in rules and value < rules["min_value"]:
                    errors.append(f"Bio field '{field}' must be at least {rules['min_value']}")
                if "max_value" in rules and value > rules["max_value"]:
                    errors.append(f"Bio field '{field}' cannot exceed {rules['max_value']}")
            
            # Check list constraints
            if isinstance(value, list):
                if "max_items" in rules and len(value) > rules["max_items"]:
                    warnings.append(f"Bio field '{field}' has too many items (max {rules['max_items']})")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    @classmethod
    def validate_personality(cls, personality: Dict[str, int]) -> Dict[str, Any]:
        """Validate personality trait scores."""
        errors = []
        warnings = []
        
        # Check for required traits
        missing_traits = [trait for trait in cls.PERSONALITY_TRAITS if trait not in personality]
        if missing_traits:
            warnings.append(f"Missing personality traits: {missing_traits}")
        
        # Validate trait scores
        for trait, score in personality.items():
            # Accept both int and float, convert float to int if needed
            if isinstance(score, float):
                # Convert float to int (round to nearest integer)
                score = round(score)
                personality[trait] = score
            elif not isinstance(score, int):
                errors.append(f"Personality trait '{trait}' must be a number")
                continue
            
            if not (0 <= score <= 10):
                errors.append(f"Personality trait '{trait}' must be between 0 and 10")
            
            if trait not in cls.PERSONALITY_TRAITS:
                warnings.append(f"Unknown personality trait: '{trait}'")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }
    
    @classmethod
    def validate_core_values(cls, core_values: List[str]) -> Dict[str, Any]:
        """Validate core values list."""
        errors = []
        warnings = []
        
        if not isinstance(core_values, list):
            errors.append("Core values must be a list")
            return {"valid": False, "errors": errors, "warnings": warnings}
        
        if len(core_values) > 10:
            warnings.append("Too many core values (recommended: 3-7)")
        elif len(core_values) < 2:
            warnings.append("Too few core values (recommended: 3-7)")
        
        # Check for duplicates
        if len(core_values) != len(set(core_values)):
            warnings.append("Duplicate core values found")
        
        # Validate individual values
        for value in core_values:
            if not isinstance(value, str):
                errors.append("All core values must be strings")
            elif len(value.strip()) == 0:
                errors.append("Core values cannot be empty")
            elif len(value) > 100:
                warnings.append(f"Core value too long: '{value[:50]}...'")
        
        return {
            "valid": len(errors) == 0,
            "errors": errors,
            "warnings": warnings
        }

@dataclass
class CharacterMetrics:
    """Character interaction and performance metrics."""
    total_conversations: int = 0
    total_messages: int = 0
    average_response_length: float = 0.0
    average_engagement_score: float = 0.0
    
    def __post_init__(self):
        """Initialize dynamic attributes storage."""
        self._dynamic_attrs = {}
    
    def get(self, key: str, default=None):
        """Dictionary-like get method."""
        if hasattr(self, key):
            return getattr(self, key)
        return self._dynamic_attrs.get(key, default)
    
    def __getitem__(self, key: str):
        """Dictionary-like access."""
        if hasattr(self, key):
            return getattr(self, key)
        if key in self._dynamic_attrs:
            return self._dynamic_attrs[key]
        raise KeyError(key)
    
    def __setitem__(self, key: str, value):
        """Dictionary-like assignment."""
        if hasattr(self, key):
            setattr(self, key, value)
        else:
            if not hasattr(self, '_dynamic_attrs'):
                self._dynamic_attrs = {}
            self._dynamic_attrs[key] = value
    
    def __contains__(self, key: str) -> bool:
        """Dictionary-like 'in' operator."""
        return hasattr(self, key) or (hasattr(self, '_dynamic_attrs') and key in self._dynamic_attrs)


class Character:
    """
    Represents an AI character agent with personality, state, and behavior patterns.
    
    This class manages all character data including biographical information,
    personality traits, current state, and interaction metrics. It provides
    methods for serialization and persona generation for LLM interactions.
    """
    
    DEFAULT_STATE = {
        "mood": "neutral",
        "energy_level": "medium",
        "curiosity_level": 0.5,
        "attention_capacity": 3,
        "last_reflection_time": None,
        "active_conversation_count": 0,
        "last_interaction_time": None
    }
    
    DEFAULT_LLM_CONFIG = {
        "provider": "openai",
        "model": "gpt-4o",
        "temperature": 0.7,
        "max_tokens": 800
    }
    
    def __init__(
        self,
        character_id: str,
        owner_id: str,
        bio: Dict[str, Any],
        personality: Dict[str, int],
        core_values: List[str],
        backstory: str,
        quirks: List[str],
        daily_rhythms: Optional[Dict[str, Any]] = None,
        growth_parameters: Optional[Dict[str, Any]] = None,
        current_state: Optional[Dict[str, Any]] = None,
        llm_config: Optional[Dict[str, Any]] = None,
        social_accounts: Optional[Dict[str, Any]] = None,
        is_public: bool = False,
        is_active: bool = True,
        created_at: Optional[datetime] = None,
        updated_at: Optional[datetime] = None,
        version: int = 1,
        metrics: Optional[Dict[str, Any]] = None
    ) -> None:
        """
        Initialize a character with comprehensive configuration.
        
        Args:
            character_id: Unique identifier for the character
            owner_id: ID of the character's owner/creator
            bio: Biographical information (name, age, location, etc.)
            personality: Personality trait scores (0-10 scale)
            core_values: List of fundamental character values
            backstory: Character's background narrative
            quirks: Speech patterns and behavioral quirks
            daily_rhythms: Optional daily activity patterns
            growth_parameters: Optional learning and adaptation settings
            current_state: Optional current emotional/mental state
            llm_config: Optional LLM generation parameters
            social_accounts: Optional linked social media accounts
            is_public: Whether character is publicly accessible
            is_active: Whether character is currently active
            created_at: Character creation timestamp
            updated_at: Last modification timestamp
            version: Character data version for migrations
            metrics: Interaction and performance metrics
        """
        # Validate inputs before assignment
        validation_errors = []
        
        # Validate bio
        bio_validation = CharacterValidator.validate_bio(bio)
        if not bio_validation["valid"]:
            validation_errors.extend(bio_validation["errors"])
        
        # Validate personality
        personality_validation = CharacterValidator.validate_personality(personality)
        if not personality_validation["valid"]:
            validation_errors.extend(personality_validation["errors"])
        
        # Validate core values
        values_validation = CharacterValidator.validate_core_values(core_values)
        if not values_validation["valid"]:
            validation_errors.extend(values_validation["errors"])
        
        # If there are validation errors, raise exception
        if validation_errors:
            raise ValidationError(f"Character validation failed: {'; '.join(validation_errors)}")
        
        # Log warnings if any
        all_warnings = []
        all_warnings.extend(bio_validation.get("warnings", []))
        all_warnings.extend(personality_validation.get("warnings", []))
        all_warnings.extend(values_validation.get("warnings", []))
        
        if all_warnings:
            logger.warning(f"Character validation warnings: {'; '.join(all_warnings)}")
        
        self.id = character_id
        self.owner_id = owner_id
        self.bio = bio
        self.personality = personality
        self.core_values = core_values
        self.backstory = backstory
        self.quirks = quirks
        
        self.daily_rhythms = daily_rhythms or {}
        self.growth_parameters = growth_parameters or {}
        self.current_state = {**self.DEFAULT_STATE, **(current_state or {})}
        self.llm_config = {**self.DEFAULT_LLM_CONFIG, **(llm_config or {})}
        self.social_accounts = social_accounts or {}
        
        self.is_public = is_public
        self.is_active = is_active
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
        self.version = version
        
        # Metrics'i dictionary olarak tut
        default_metrics = {
            "total_conversations": 0,
            "total_messages": 0,
            "average_response_length": 0.0,
            "average_engagement_score": 0.0
        }
        
        if isinstance(metrics, dict):
            self.metrics = {**default_metrics, **metrics}
        elif isinstance(metrics, CharacterMetrics):
            self.metrics = {
                "total_conversations": metrics.total_conversations,
                "total_messages": metrics.total_messages,
                "average_response_length": metrics.average_response_length,
                "average_engagement_score": metrics.average_engagement_score
            }
        else:
            self.metrics = default_metrics
    
    def to_dict(self, include_large_fields: bool = True) -> Dict[str, Any]:
        """
        Convert character to dictionary representation for storage.
        Optimized for performance with optional field inclusion.
        
        Args:
            include_large_fields: Whether to include potentially large fields (backstory, etc.)
            
        Returns:
            Dictionary containing character data
        """
        # Build dictionary incrementally for better performance
        result = {
            "character_id": self.id,
            "owner_id": self.owner_id,
            "bio": self.bio.copy() if self.bio else {},  # Shallow copy for safety
            "personality": self.personality.copy() if self.personality else {},
            "core_values": self.core_values.copy() if self.core_values else [],
            "is_public": self.is_public,
            "is_active": self.is_active,
            "version": self.version
        }
        
        # Handle datetime fields efficiently
        if self.created_at:
            result["created_at"] = self.created_at.isoformat()
        if self.updated_at:
            result["updated_at"] = self.updated_at.isoformat()
        
        # Include large fields conditionally
        if include_large_fields:
            result.update({
                "backstory": self.backstory,
                "quirks": self.quirks.copy() if self.quirks else [],
                "daily_rhythms": self.daily_rhythms.copy() if self.daily_rhythms else {},
                "growth_parameters": self.growth_parameters.copy() if self.growth_parameters else {},
                "current_state": self.current_state.copy() if self.current_state else {},
                "llm_config": self.llm_config.copy() if self.llm_config else {},
                "social_accounts": self.social_accounts.copy() if self.social_accounts else {},
                "metrics": self.metrics.copy() if isinstance(self.metrics, dict) else self.metrics
            })
        
        return result
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any], validate: bool = True) -> 'Character':
        """
        Create character from dictionary representation.
        Optimized for performance with optional validation.
        
        Args:
            data: Dictionary containing character data
            validate: Whether to validate the data (default True)
            
        Returns:
            Character instance
        """
        # Handle datetime parsing efficiently
        created_at = cls._parse_datetime(data.get("created_at"))
        updated_at = cls._parse_datetime(data.get("updated_at"))
        
        # Migrate social accounts if needed
        social_accounts = cls._migrate_social_accounts(data.get("social_accounts"))
        
        # Handle personality data - convert strings to proper types
        personality_data = data.get("personality", {})
        if isinstance(personality_data, str):
            try:
                import json
                personality_data = json.loads(personality_data)
            except (json.JSONDecodeError, ImportError):
                logger.warning(f"Failed to parse personality JSON: {personality_data}")
                personality_data = {}
        
        # Ensure all personality values are proper types (convert strings to numbers)
        cleaned_personality = {}
        for trait, value in personality_data.items():
            if isinstance(value, str):
                try:
                    # Try to convert string to float then to int
                    cleaned_personality[trait] = int(float(value))
                except ValueError:
                    logger.warning(f"Invalid personality value for {trait}: {value}")
                    cleaned_personality[trait] = 5  # Default to middle value
            elif isinstance(value, (int, float)):
                cleaned_personality[trait] = int(round(value))
            else:
                logger.warning(f"Unexpected type for personality trait {trait}: {type(value)}")
                cleaned_personality[trait] = 5  # Default to middle value
        
        # Extract required fields with defaults
        character_data = {
            "character_id": data["character_id"],
            "owner_id": data["owner_id"],
            "bio": data.get("bio", {}),
            "personality": cleaned_personality,
            "core_values": data.get("core_values", []),
            "backstory": data.get("backstory", ""),
            "quirks": data.get("quirks", []),
            "daily_rhythms": data.get("daily_rhythms"),
            "growth_parameters": data.get("growth_parameters"),
            "current_state": data.get("current_state"),
            "llm_config": data.get("llm_config"),
            "social_accounts": social_accounts,
            "is_public": data.get("is_public", False),
            "is_active": data.get("is_active", True),
            "created_at": created_at,
            "updated_at": updated_at,
            "version": data.get("version", 1),
            "metrics": data.get("metrics", {})
        }
        
        # Skip validation for better performance if requested
        if not validate:
            # Temporarily disable validation during object creation
            original_init = cls.__init__
            
            def no_validate_init(self, *args, **kwargs):
                # Call parent initialization without validation
                object.__setattr__(self, 'id', kwargs['character_id'])
                object.__setattr__(self, 'owner_id', kwargs['owner_id'])
                object.__setattr__(self, 'bio', kwargs['bio'])
                object.__setattr__(self, 'personality', kwargs['personality'])
                object.__setattr__(self, 'core_values', kwargs['core_values'])
                object.__setattr__(self, 'backstory', kwargs['backstory'])
                object.__setattr__(self, 'quirks', kwargs['quirks'])
                object.__setattr__(self, 'daily_rhythms', kwargs['daily_rhythms'] or {})
                object.__setattr__(self, 'growth_parameters', kwargs['growth_parameters'] or {})
                object.__setattr__(self, 'current_state', {**cls.DEFAULT_STATE, **(kwargs['current_state'] or {})})
                object.__setattr__(self, 'llm_config', {**cls.DEFAULT_LLM_CONFIG, **(kwargs['llm_config'] or {})})
                object.__setattr__(self, 'social_accounts', kwargs['social_accounts'] or {})
                object.__setattr__(self, 'is_public', kwargs['is_public'])
                object.__setattr__(self, 'is_active', kwargs['is_active'])
                object.__setattr__(self, 'created_at', kwargs['created_at'] or datetime.now())
                object.__setattr__(self, 'updated_at', kwargs['updated_at'] or datetime.now())
                object.__setattr__(self, 'version', kwargs['version'])
                
                # Handle metrics
                default_metrics = {
                    "total_conversations": 0,
                    "total_messages": 0,
                    "average_response_length": 0.0,
                    "average_engagement_score": 0.0
                }
                metrics = kwargs['metrics']
                if isinstance(metrics, dict):
                    object.__setattr__(self, 'metrics', {**default_metrics, **metrics})
                else:
                    object.__setattr__(self, 'metrics', default_metrics)
            
            cls.__init__ = no_validate_init
            try:
                instance = cls(**character_data)
            finally:
                cls.__init__ = original_init
            
            return instance
        
        return cls(**character_data)
    
    @staticmethod
    def _parse_datetime(dt_value) -> Optional[datetime]:
        """Parse datetime from various formats efficiently."""
        if not dt_value:
            return None
        
        if isinstance(dt_value, datetime):
            return dt_value
        
        if isinstance(dt_value, str):
            try:
                # Handle ISO format with or without timezone
                if dt_value.endswith('Z'):
                    dt_value = dt_value[:-1] + '+00:00'
                return datetime.fromisoformat(dt_value)
            except ValueError:
                logger.warning(f"Unable to parse datetime: {dt_value}")
                return None
        
        return None
    
    @staticmethod
    def _migrate_social_accounts(social_accounts: Union[List, Dict, None]) -> Dict[str, Any]:
        """
        Migrate social accounts from old list format to new dict format.
        
        Args:
            social_accounts: Social accounts in old or new format
            
        Returns:
            Social accounts in standardized dictionary format
        """
        if isinstance(social_accounts, list):
            return {
                account.get("platform", ""): account 
                for account in social_accounts 
                if isinstance(account, dict) and "platform" in account
            }
        return social_accounts or {}
    
    def update_state(self, new_state: Dict[str, Any]) -> None:
        """
        Update character's current state.
        
        Args:
            new_state: Dictionary of state updates
        """
        self.current_state.update(new_state)
        self.updated_at = datetime.now()
    
    def update_metrics(self, new_metrics: Dict[str, Any]) -> None:
        """
        Update character metrics efficiently with atomic operations.
        
        Args:
            new_metrics: Dictionary of metric updates
        """
        if not isinstance(self.metrics, dict):
            logger.warning("Metrics is not a dictionary, converting...")
            self.metrics = {
                "total_conversations": 0,
                "total_messages": 0,
                "average_response_length": 0.0,
                "average_engagement_score": 0.0
            }
        
        # Atomic updates to prevent data corruption
        for key, value in new_metrics.items():
            if key in self.metrics:
                # Validate numeric values
                if key in ["total_conversations", "total_messages"] and not isinstance(value, int):
                    logger.warning(f"Invalid type for metric {key}: {type(value)}, expected int")
                    continue
                elif key in ["average_response_length", "average_engagement_score"] and not isinstance(value, (int, float)):
                    logger.warning(f"Invalid type for metric {key}: {type(value)}, expected number")
                    continue
                
                self.metrics[key] = value
            else:
                # Add new metric with validation
                if isinstance(value, (int, float, str)):
                    self.metrics[key] = value
                else:
                    logger.warning(f"Invalid metric value type for {key}: {type(value)}")
        
        self.updated_at = datetime.now()
    
    def increment_metric(self, metric_name: str, increment: Union[int, float] = 1) -> None:
        """
        Atomically increment a numeric metric.
        
        Args:
            metric_name: Name of the metric to increment
            increment: Amount to increment (default 1)
        """
        if not isinstance(self.metrics, dict):
            self.metrics = {}
        
        current_value = self.metrics.get(metric_name, 0)
        
        # Validate current value is numeric
        if not isinstance(current_value, (int, float)):
            logger.warning(f"Cannot increment non-numeric metric {metric_name}")
            return
        
        self.metrics[metric_name] = current_value + increment
        self.updated_at = datetime.now()
    
    def get_metric(self, metric_name: str, default: Any = None) -> Any:
        """
        Safely get a metric value.
        
        Args:
            metric_name: Name of the metric
            default: Default value if metric doesn't exist
            
        Returns:
            Metric value or default
        """
        if not isinstance(self.metrics, dict):
            return default
        
        return self.metrics.get(metric_name, default)
    
    def get_summary(self) -> str:
        """
        Get a brief summary of the character.
        
        Returns:
            Concise character summary string
        """
        name = self.bio.get("name", "Unknown")
        age = self.bio.get("age", "")
        location = self.bio.get("location", "")
        
        summary_parts = [name]
        if age:
            summary_parts.append(f"age {age}")
        if location:
            summary_parts.append(f"from {location}")
        
        return ", ".join(summary_parts)
    
    def get_detailed_persona(self) -> str:
        """
        Generate detailed persona description for LLM prompts.
        
        Returns:
            Comprehensive character persona as formatted string
        """
        name = self.bio.get("name", "Character")
        sections = [
            self._format_bio_section(),
            self._format_personality_section(),
            self._format_values_section(),
            self._format_quirks_section(),
            self._format_backstory_section(),
            self._format_state_section()
        ]
        
        # Filter out empty sections
        valid_sections = [section for section in sections if section.strip()]
        
        return f"## {name} - Character Persona\n\n" + "\n\n".join(valid_sections)
    
    def _format_bio_section(self) -> str:
        """Format basic biographical information section."""
        if not self.bio:
            return ""
        
        items = []
        for key, value in self.bio.items():
            if value:  # Only include non-empty values
                items.append(f"**{key.replace('_', ' ').title()}:** {value}")
        
        return "### Basic Information\n" + "\n".join(items) if items else ""
    
    def _format_personality_section(self) -> str:
        """Format personality traits section."""
        if not self.personality:
            return ""
        
        items = []
        for trait, score in self.personality.items():
            level = self._get_trait_level(score)
            items.append(f"**{trait.replace('_', ' ').title()}:** {level} ({score}/10)")
        
        return "### Personality Traits\n" + "\n".join(items) if items else ""
    
    def _format_values_section(self) -> str:
        """Format core values section."""
        if not self.core_values:
            return ""
        
        values_list = "\n".join([f"- {value}" for value in self.core_values])
        return f"### Core Values\n{values_list}"
    
    def _format_quirks_section(self) -> str:
        """Format quirks and speech patterns section."""
        if not self.quirks:
            return ""
        
        quirks_list = "\n".join([f"- {quirk}" for quirk in self.quirks])
        return f"### Speech Patterns & Quirks\n{quirks_list}"
    
    def _format_backstory_section(self) -> str:
        """Format backstory section."""
        if not self.backstory or not self.backstory.strip():
            return ""
        
        return f"### Backstory\n{self.backstory}"
    
    def _format_state_section(self) -> str:
        """Format current state section."""
        if not self.current_state:
            return ""
        
        state_items = []
        for key, value in self.current_state.items():
            if value is not None and key != "last_interaction_time":
                formatted_key = key.replace("_", " ").title()
                state_items.append(f"**{formatted_key}:** {value}")
        
        return "### Current State\n" + "\n".join(state_items) if state_items else ""
    
    @staticmethod
    def _get_trait_level(score: int) -> str:
        """
        Convert numeric trait score to descriptive level.
        
        Args:
            score: Trait score (0-10)
            
        Returns:
            Descriptive level string
        """
        if score <= 2:
            return "Very Low"
        elif score <= 4:
            return "Low"
        elif score <= 6:
            return "Moderate"
        elif score <= 8:
            return "High"
        else:
            return "Very High"
    
    def add_social_account(self, platform: str, account_data: Dict[str, Any]) -> None:
        """
        Add or update a social media account.
        
        Args:
            platform: Social media platform name
            account_data: Account configuration and credentials
        """
        self.social_accounts[platform] = account_data
        self.updated_at = datetime.now()
    
    def remove_social_account(self, platform: str) -> bool:
        """
        Remove a social media account.
        
        Args:
            platform: Social media platform name
            
        Returns:
            True if account was removed, False if it didn't exist
        """
        if platform in self.social_accounts:
            del self.social_accounts[platform]
            self.updated_at = datetime.now()
            return True
        return False
    
    def is_social_platform_active(self, platform: str) -> bool:
        """
        Check if a social media platform is active for this character.
        
        Args:
            platform: Social media platform name
            
        Returns:
            True if platform is configured and active
        """
        account = self.social_accounts.get(platform, {})
        return account.get("is_active", False) if account else False
    
    def __str__(self) -> str:
        """String representation of the character."""
        return f"Character({self.bio.get('name', 'Unknown')} - {self.id})"
    
    def __repr__(self) -> str:
        """Developer representation of the character."""
        return (
            f"Character(id='{self.id}', name='{self.bio.get('name', 'Unknown')}', "
            f"owner_id='{self.owner_id}', is_active={self.is_active})"
        )