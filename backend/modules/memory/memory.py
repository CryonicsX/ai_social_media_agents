#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Memory class for the AI Character Agent System.
Represents a single memory in the character's memory stream.
"""

from datetime import datetime
from typing import List, Optional, Dict, Any, Union
import uuid

class Memory:
    """
    Represents a single memory in the character's memory stream.
    Includes metadata for retrieval, decay, and importance.
    """
    
    def __init__(
        self,
        text: str,
        memory_type: str,
        importance: int = 5,
        emotional_valence: str = "neutral",
        tags: Optional[List[str]] = None,
        associated_users: Optional[List[str]] = None,
        confidence: float = 1.0,
        metadata: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize a memory.
        
        Args:
            text: Natural language description of the memory
            memory_type: Type of memory (interaction, reflection, insight, seed)
            importance: Importance score (1-10)
            emotional_valence: Emotional tone (e.g., happy, sad)
            tags: List of topic tags
            associated_users: List of user IDs involved
            confidence: Confidence score (0-1)
            metadata: Additional metadata for the memory
        """
        self.id = str(uuid.uuid4())
        self.text = text
        self.memory_type = memory_type
        
        # Validate importance score (1-10)
        if not 1 <= importance <= 10:
            raise ValueError("Importance score must be between 1 and 10")
        self.importance = importance
        
        self.emotional_valence = emotional_valence
        self.tags = tags or []
        self.timestamp = datetime.now()
        self.last_accessed = datetime.now()
        self.access_count = 0
        self.associated_users = associated_users or []
        
        # Validate confidence score (0-1)
        if not 0 <= confidence <= 1:
            raise ValueError("Confidence score must be between 0 and 1")
        self.confidence = confidence
        
        self.metadata = metadata or {}
        self.embedding = None  # Will be set by MemoryManager
    
    def to_dict(self) -> Dict[str, Any]:
        """
        Convert memory to dictionary for database storage.
        
        Returns:
            Dictionary representation of memory
        """
        return {
            "id": self.id,
            "text": self.text,
            "memory_type": self.memory_type,
            "importance": self.importance,
            "emotional_valence": self.emotional_valence,
            "tags": self.tags,
            "timestamp": self.timestamp,
            "last_accessed": self.last_accessed,
            "access_count": self.access_count,
            "associated_users": self.associated_users,
            "confidence": self.confidence,
            "metadata": self.metadata,
            "embedding": self.embedding
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Memory':
        """
        Create a Memory object from dictionary data.
        
        Args:
            data: Dictionary containing memory data
            
        Returns:
            Memory object
        """
        memory = cls(
            text=data["text"],
            memory_type=data["memory_type"],
            importance=data["importance"],
            emotional_valence=data["emotional_valence"],
            tags=data["tags"],
            associated_users=data["associated_users"],
            confidence=data["confidence"],
            metadata=data.get("metadata", {})
        )
        
        # Set additional fields
        memory.id = data.get("id") or str(uuid.uuid4())
        memory.timestamp = data.get("timestamp", datetime.now())
        memory.last_accessed = data.get("last_accessed", datetime.now())
        memory.access_count = data.get("access_count", 0)
        memory.embedding = data.get("embedding")
        
        return memory
    
    def access(self) -> None:
        """
        Mark this memory as accessed, updating the last_accessed timestamp
        and incrementing the access counter.
        """
        self.last_accessed = datetime.now()
        self.access_count += 1
        
    def __str__(self) -> str:
        """String representation of the memory."""
        return f"Memory({self.memory_type}, importance={self.importance}): {self.text[:50]}..."
        
    def __repr__(self) -> str:
        """Detailed representation of the memory."""
        return (f"Memory(id={self.id}, type={self.memory_type}, "
                f"importance={self.importance}, confidence={self.confidence}, "
                f"timestamp={self.timestamp.isoformat()})") 