#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Memory Manager for the AI Character Agent System.
Manages memory operations including creation, retrieval, and decay.
"""

import math
from datetime import datetime, timedelta
from typing import List, Dict, Any, Optional, Tuple, Union

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity

from .memory import Memory
from utils.logger import get_logger

logger = get_logger(__name__)

class MemoryManagerError(Exception):
    """Base exception for Memory Manager errors."""
    pass

class MemoryManagerInitError(MemoryManagerError):
    """Memory Manager initialization error."""
    pass

class MemoryManager:
    """
    Manages memory operations including creation, retrieval, and decay.
    Implements sophisticated retrieval mechanisms based on relevance.
    """
    
    def __init__(self, db_client, llm_service):
        """
        Initialize the memory manager.
        
        Args:
            db_client: MongoDB client
            llm_service: LLM service for embeddings and processing
        """
        try:
            
            self.db = db_client
            self.llm_service = llm_service
            self.memory_collection = db_client.memories
            
            logger.info("Memory Manager successfully initialized")
            
        except MemoryManagerInitError as e:
            logger.error(f"Memory Manager initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Memory Manager initialization failed: {str(e)}")
            raise MemoryManagerInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def create_memory(self, character_id: str, memory_obj: Memory) -> str:
        """
        Create a new memory for the character.
        
        Args:
            character_id: Character ID
            memory_obj: Memory object
            
        Returns:
            ID of the created memory
        """
        try:
            # Create embedding for the memory text
            memory_obj.embedding = await self.llm_service.get_embedding(memory_obj.text)
            
            # Prepare for database storage
            memory_data = memory_obj.to_dict()
            memory_data["character_id"] = character_id
            
            # Insert into database
            result = await self.memory_collection.insert_one(memory_data)
            
            logger.debug(f"Created memory for character {character_id}: {memory_obj.id}")
            return memory_obj.id
        except Exception as e:
            logger.error(f"Failed to create memory: {e}")
            raise
    
    async def retrieve_memories_by_relevance(
        self,
        character_id: str,
        query_text: str,
        filters: Optional[Dict[str, Any]] = None,
        limit: int = 10
    ) -> List[Memory]:
        """
        Retrieve memories relevant to the current context using vector similarity.
        Uses a combination of vector similarity, recency, and importance.
        
        Args:
            character_id: Character ID
            query_text: Text to find relevant memories for
            filters: Optional filters (e.g., memory type, time range)
            limit: Maximum memories to retrieve
            
        Returns:
            List of relevant Memory objects
        """
        try:
            # Get embedding for query text
            query_embedding = await self.llm_service.get_embedding(query_text)
            
            # Base query for character's memories
            base_query = {"character_id": character_id}
            
            # Add any additional filters
            if filters:
                base_query.update(filters)
            
            # Get memories from database
            memories_data = await self.memory_collection.find(base_query).limit(limit * 3).to_list(length=limit * 3)
            
            if not memories_data:
                logger.debug(f"No memories found for character {character_id} with filters {filters}")
                return []
            
            # Calculate relevance scores for each memory
            scored_memories = []
            now = datetime.now()
            
            for memory_data in memories_data:
                # Convert to Memory object
                memory = Memory.from_dict(memory_data)
                
                # Calculate vector similarity if embeddings exist
                similarity = 0.0
                if memory.embedding and query_embedding:
                    similarity = self._calculate_similarity(query_embedding, memory.embedding)
                
                # Calculate recency factor (inverse time decay)
                time_diff = (now - memory.timestamp).total_seconds()
                recency_factor = self._calculate_recency_factor(time_diff)
                
                # Normalize importance to 0-1 range
                norm_importance = memory.importance / 10.0
                
                # Calculate emotional relevance bonus (if available)
                emotional_factor = 0.0
                # TODO: Implement emotional relevance comparison
                
                # Calculate final relevance score
                # Weights: similarity (60%), recency (20%), importance (20%)
                relevance = (similarity * 0.6) + (recency_factor * 0.2) + (norm_importance * 0.2)
                
                scored_memories.append((memory, relevance))
            
            # Sort by relevance score (descending) and take top 'limit'
            scored_memories.sort(key=lambda x: x[1], reverse=True)
            top_memories = [memory for memory, _ in scored_memories[:limit]]
            
            # Update access timestamps for retrieved memories
            for memory in top_memories:
                memory.access()
                await self.memory_collection.update_one(
                    {"id": memory.id},
                    {"$set": {"last_accessed": memory.last_accessed, "access_count": memory.access_count}}
                )
            
            logger.debug(f"Retrieved {len(top_memories)} memories for character {character_id}")
            return top_memories
        
        except Exception as e:
            logger.error(f"Failed to retrieve memories: {e}")
            return []
    
    async def retrieve_memories_by_id(self, memory_ids: List[str]) -> List[Memory]:
        """
        Retrieve specific memories by their IDs.
        
        Args:
            memory_ids: List of memory IDs to retrieve
            
        Returns:
            List of Memory objects
        """
        try:
            memories_data = await self.memory_collection.find({"id": {"$in": memory_ids}}).to_list(length=len(memory_ids))
            return [Memory.from_dict(memory_data) for memory_data in memories_data]
        except Exception as e:
            logger.error(f"Failed to retrieve memories by ID: {e}")
            return []
    
    async def update_memory(self, memory: Memory) -> bool:
        """
        Update an existing memory.
        
        Args:
            memory: Memory object to update
            
        Returns:
            True if update was successful, False otherwise
        """
        try:
            memory_data = memory.to_dict()
            result = await self.memory_collection.update_one(
                {"id": memory.id},
                {"$set": memory_data}
            )
            return result.modified_count > 0
        except Exception as e:
            logger.error(f"Failed to update memory: {e}")
            return False
    
    async def delete_memory(self, memory_id: str) -> bool:
        """
        Delete a memory.
        
        Args:
            memory_id: ID of memory to delete
            
        Returns:
            True if deletion was successful, False otherwise
        """
        try:
            result = await self.memory_collection.delete_one({"id": memory_id})
            return result.deleted_count > 0
        except Exception as e:
            logger.error(f"Failed to delete memory: {e}")
            return False
    
    def _calculate_similarity(self, embedding1: List[float], embedding2: List[float]) -> float:
        """
        Calculate cosine similarity between two embeddings.
        
        Args:
            embedding1: First embedding vector
            embedding2: Second embedding vector
            
        Returns:
            Cosine similarity (0-1)
        """
        # Convert to numpy arrays
        vec1 = np.array(embedding1).reshape(1, -1)
        vec2 = np.array(embedding2).reshape(1, -1)
        
        # Calculate cosine similarity
        sim = cosine_similarity(vec1, vec2)[0][0]
        
        return float(sim)
    
    def _calculate_recency_factor(self, seconds_ago: float, half_life: float = 604800) -> float:
        """
        Calculate recency factor using exponential decay.
        Default half-life is 1 week (604800 seconds).
        
        Args:
            seconds_ago: Time difference in seconds
            half_life: Half-life in seconds (default: 1 week)
            
        Returns:
            Recency factor (0-1)
        """
        if seconds_ago <= 0:
            return 1.0
        
        decay_constant = math.log(2) / half_life
        recency = math.exp(-decay_constant * seconds_ago)
        
        return float(recency)
    
    async def health_check(self) -> bool:
        """Health check for memory manager."""
        try:
            # Test database connection by counting memories
            await self.db.memories.count_documents({}, limit=1)
            return True
        except Exception as e:
            logger.error(f"Memory manager health check failed: {e}")
            raise Exception(f"Memory manager health check failed: {e}")

    async def get_recent_conversations(self, user_id: str, limit: int = 10) -> List[Dict[str, Any]]:
        """Get recent conversations for a user, ordered by last activity."""
        try:
            conversations = await self.db.conversations.find(
                {"user_id": user_id}
            ).sort("updated_at", -1).limit(limit).to_list(length=limit)
            
            return conversations
        except Exception as e:
            logger.error(f"Error getting recent conversations: {e}")
            return []

    async def get_user_conversations_with_character(self, user_id: str, character_id: str, limit: int = 20) -> List[Dict[str, Any]]:
        """Get all conversations between a user and specific character."""
        try:
            conversations = await self.db.conversations.find(
                {
                    "user_id": user_id,
                    "character_id": character_id
                }
            ).sort("updated_at", -1).limit(limit).to_list(length=limit)
            
            return conversations
        except Exception as e:
            logger.error(f"Error getting user conversations with character: {e}")
            return []

    async def get_user_conversations(self, user_id: str, limit: int = 50) -> List[Dict[str, Any]]:
        """Get all conversations for a user."""
        try:
            conversations = await self.db.conversations.find(
                {"user_id": user_id}
            ).sort("updated_at", -1).limit(limit).to_list(length=limit)
            
            return conversations
        except Exception as e:
            logger.error(f"Error getting user conversations: {e}")
            return []

    async def get_conversation_by_id(self, conversation_id: str) -> Optional[Dict[str, Any]]:
        """Get a specific conversation by ID."""
        try:
            conversation = await self.db.conversations.find_one({"_id": conversation_id})
            return conversation
        except Exception as e:
            logger.error(f"Error getting conversation by ID: {e}")
            return None

    async def create_conversation(self, user_id: str, character_id: str, platform: str = "web") -> Optional[Dict[str, Any]]:
        """Create a new conversation."""
        try:
            from datetime import datetime
            import uuid
            
            conversation_data = {
                "_id": str(uuid.uuid4()),
                "character_id": character_id,
                "user_id": user_id,
                "platform": platform,
                "started_at": datetime.now(),
                "updated_at": datetime.now(),
                "is_active": True,
                "messages": [],
                "summary": "",
                "topics": [],
                "metrics": {
                    "user_messages": 0,
                    "character_messages": 0,
                    "average_response_time": 0,
                    "sentiment_score": 0,
                    "engagement_score": 0
                }
            }
            
            result = await self.db.conversations.insert_one(conversation_data)
            if result.inserted_id:
                return conversation_data
            return None
        except Exception as e:
            logger.error(f"Error creating conversation: {e}")
            return None 