#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character Lookup Utility

This utility provides flexible character lookup functionality that can handle
both MongoDB ObjectId (_id field) and UUID character_id fields. This resolves
the issue where some code uses ObjectId from API endpoints while others expect
UUID character_id fields.
"""

import logging
from typing import Optional, Dict, Any, Union
from bson import ObjectId
from bson.errors import InvalidId

logger = logging.getLogger(__name__)


async def find_character_flexible(
    db, 
    character_id: Union[str, ObjectId], 
    projection: Optional[Dict[str, Any]] = None
) -> Optional[Dict[str, Any]]:
    """
    Find a character by either character_id (UUID) or _id (ObjectId).
    
    This function provides flexible character lookup that works with both:
    - character_id field (UUID string format)
    - _id field (MongoDB ObjectId format)
    
    The function tries character_id first (most common case), then falls back
    to _id if the lookup value appears to be an ObjectId.
    
    Args:
        db: MongoDB database instance
        character_id: Character identifier (UUID string or ObjectId)
        projection: Optional MongoDB projection for fields to return
        
    Returns:
        Character document if found, None otherwise
        
    Example:
        # Works with UUID character_id
        character = await find_character_flexible(db, "550e8400-e29b-41d4-a716-446655440000")
        
        # Works with ObjectId _id
        character = await find_character_flexible(db, "507f1f77bcf86cd799439011")
        character = await find_character_flexible(db, ObjectId("507f1f77bcf86cd799439011"))
    """
    if not character_id:
        logger.warning("find_character_flexible called with empty character_id")
        return None
    
    character_id_str = str(character_id)
    
    try:
        character = await db.characters.find_one(
            {"character_id": character_id_str}, 
            projection
        )
        
        if character:
            logger.debug(f"Character found by character_id: {character_id_str}")
            return character
        
        if _is_valid_objectid_string(character_id_str):
            try:
                object_id = ObjectId(character_id_str)
                character = await db.characters.find_one(
                    {"_id": object_id}, 
                    projection
                )
                
                if character:
                    logger.debug(f"Character found by _id: {character_id_str}")
                    return character
                    
            except InvalidId:
                logger.debug(f"Failed to convert to ObjectId: {character_id_str}")
        
        if isinstance(character_id, ObjectId):
            character = await db.characters.find_one(
                {"_id": character_id}, 
                projection
            )
            
            if character:
                logger.debug(f"Character found by direct ObjectId _id: {character_id}")
                return character
        
        logger.debug(f"Character not found with any method: {character_id_str}")
        return None
        
    except Exception as e:
        logger.error(f"Error in find_character_flexible: {e}")
        return None


def _is_valid_objectid_string(id_string: str) -> bool:
    """
    Check if a string looks like a valid MongoDB ObjectId.
    
    ObjectIds are 24-character hexadecimal strings.
    
    Args:
        id_string: String to check
        
    Returns:
        True if the string could be a valid ObjectId
    """
    if not isinstance(id_string, str):
        return False
    
    if len(id_string) != 24:
        return False
    
    try:
        int(id_string, 16)
        return True
    except ValueError:
        return False


async def find_characters_for_user_flexible(
    db, 
    user_id: str, 
    projection: Optional[Dict[str, Any]] = None,
    limit: Optional[int] = None
) -> list:
    """
    Find all characters for a user, handling both owner_id and user_id fields.
    
    Args:
        db: MongoDB database instance
        user_id: User identifier
        projection: Optional MongoDB projection for fields to return
        limit: Optional limit on number of results
        
    Returns:
        List of character documents
    """
    try:
        query = {"$or": [{"owner_id": user_id}, {"user_id": user_id}]}
        cursor = db.characters.find(query, projection)
        
        if limit:
            cursor = cursor.limit(limit)
            
        characters = await cursor.to_list(length=None)
        logger.debug(f"Found {len(characters)} characters for user: {user_id}")
        return characters
        
    except Exception as e:
        logger.error(f"Error finding characters for user: {e}")
        return []


async def get_character_ids_for_user(db, user_id: str) -> list:
    """
    Get character IDs for a user in a format that works with other queries.
    
    Returns both character_id (UUID) and _id (ObjectId) values to ensure
    compatibility with existing code that may use either format.
    
    Args:
        db: MongoDB database instance
        user_id: User identifier
        
    Returns:
        List of character identifiers (mixed UUID and ObjectId)
    """
    try:
        characters = await find_characters_for_user_flexible(
            db, user_id, {"character_id": 1, "_id": 1}
        )
        
        character_ids = []
        for char in characters:
            character_id = char.get("character_id")
            if character_id:
                character_ids.append(character_id)
            character_ids.append(str(char.get("_id")))
        
        seen = set()
        unique_ids = []
        for id_val in character_ids:
            if id_val not in seen:
                seen.add(id_val)
                unique_ids.append(id_val)
        
        logger.debug(f"Got {len(unique_ids)} character IDs for user: {user_id}")
        return unique_ids
        
    except Exception as e:
        logger.error(f"Error getting character IDs for user: {e}")
        return []