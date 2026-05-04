#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
WebSocket Manager for real-time communication with the frontend.
"""

from typing import Dict, Set, Any, Self
from fastapi import WebSocket, WebSocketDisconnect

from utils.logger import get_logger

logger = get_logger(__name__)

_INSTANCE = None

class WebSocketManagerError(Exception):
    """Base exception for WebSocket Manager errors."""
    pass

class WebSocketManagerInitError(WebSocketManagerError):
    """WebSocket Manager initialization error."""
    pass

class WebSocketManager:
    """
    WebSocket Manager for real-time communication with the frontend.
    """
    
    def __new__(cls, *args, **kwargs) -> Self:
        global _INSTANCE
        if _INSTANCE is None:
            _INSTANCE = super(WebSocketManager, cls).__new__(cls)
            _INSTANCE.active_connections = {}
            _INSTANCE.character_rooms = {}
            _INSTANCE.initialized = False
        return _INSTANCE
        
    def __init__(self, db_client=None) -> None:
        if not getattr(self, 'initialized', False):
            try:
                self.active_connections: Dict[str, Set[WebSocket]] = {}
                self.character_rooms: Dict[str, Set[WebSocket]] = {}
                self.db = db_client
                self.initialized = True
                
                logger.info("WebSocket Manager successfully initialized")
                
            except Exception as e:
                logger.error(f"WebSocket Manager initialization failed: {str(e)}")
                raise WebSocketManagerInitError(f"Failed to initialize WebSocket Manager: {str(e)}")
        
    async def connect(self, websocket: WebSocket, client_id: str) -> None:
        """
        Connect a client to the WebSocket manager
        Args:
            websocket: The WebSocket connection to connect
            client_id: The ID of the client to connect
        Returns:
            None
        """
        await websocket.accept()
        
        if client_id not in self.active_connections:
            self.active_connections[client_id] = set()
        
        self.active_connections[client_id].add(websocket)
        
        logger.debug(f"Client {client_id} connected")
    
    def disconnect(self, websocket: WebSocket, client_id: str) -> None:
        """
        Disconnect a client from the WebSocket manager
        Args:
            websocket: The WebSocket connection to disconnect
            client_id: The ID of the client to disconnect
        Returns:
            None
        """
        if client_id in self.active_connections:
            self.active_connections[client_id].discard(websocket)
            
            if not self.active_connections[client_id]:
                del self.active_connections[client_id]
        
        for room_id, room in list(self.character_rooms.items()):
            room.discard(websocket)
            if not room:
                del self.character_rooms[room_id]
        
        logger.debug(f"Client {client_id} disconnected")
    
    async def join_room(self, websocket: WebSocket, room_id: str) -> None:
        """
        Join a specific room (like a character room)
        Args:
            websocket: The WebSocket connection to join the room
            room_id: The ID of the room to join
        Returns:
            None
        """
        if room_id not in self.character_rooms:
            self.character_rooms[room_id] = set()
        
        self.character_rooms[room_id].add(websocket)
        logger.debug(f"Client joined room {room_id}, active rooms: {list(self.character_rooms.keys())}")
        
        await websocket.send_json({
            "type": "room_joined",
            "data": {
                "room_id": room_id
            }
        })
    
    async def leave_room(self, websocket: WebSocket, room_id: str) -> None:
        """
        Leave a specific room
        Args:
            websocket: The WebSocket connection to leave the room
            room_id: The ID of the room to leave
        Returns:
            None
        """
        if room_id in self.character_rooms:
            self.character_rooms[room_id].discard(websocket)
            
            if not self.character_rooms[room_id]:
                del self.character_rooms[room_id]
        
        await websocket.send_json({
            "type": "room_left",
            "data": {
                "room_id": room_id
            }
        })
        
        logger.debug(f"Client left room {room_id}")
    
    async def broadcast_to_client(self, client_id: str, message: Dict[str, Any]) -> None:
        """
        Send a message to all connections of a specific client
        Args:
            client_id: The ID of the client to broadcast to
            message: The message to broadcast
        Returns:
            None
        """
        if client_id in self.active_connections:
            disconnected = set()
            
            for connection in self.active_connections[client_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending message to client {client_id}: {str(e)}")
                    disconnected.add(connection)
            
            for connection in disconnected:
                self.active_connections[client_id].discard(connection)
    
    async def broadcast_to_room(self, room_id: str, message: Dict[str, Any]) -> None:
        """
        Send a message to all connections in a specific room
        Args:
            room_id: The ID of the room to broadcast to
            message: The message to broadcast
        Returns:
            None
        """
        logger.debug(f"Broadcasting to room {room_id}, available rooms: {list(self.character_rooms.keys())}")
        
        """
        try:
            if hasattr(self, 'db') and self.db is not None:
                # Extract character_id from room_id (format: character_{character_id})
                character_id = None
                if room_id.startswith("character_"):
                    character_id = room_id.replace("character_", "")
                
                # Event data oluştur
                event_data = {
                    "_id": str(uuid.uuid4()),
                    "character_id": character_id,
                    "room_id": room_id,
                    "event_type": message.get("type", "unknown"),
                    "event_data": message.get("data", {}),
                    "message": message,
                    "timestamp": datetime.now(),
                    "created_at": datetime.now()
                }
                
                # Events collection'a kaydet
                await self.db.events.insert_one(event_data)
                
        except Exception as e:
            logger.warning(f"Failed to save event to database: {e}")
        """
        if room_id in self.character_rooms:
            disconnected = set()
            client_count = len(self.character_rooms[room_id])
            logger.debug(f"Broadcasting to {client_count} clients in room {room_id}")
            
            for connection in self.character_rooms[room_id]:
                try:
                    await connection.send_json(message)
                except Exception as e:
                    logger.error(f"Error sending message to room {room_id}: {str(e)}")
                    disconnected.add(connection)
            
            for connection in disconnected:
                self.character_rooms[room_id].discard(connection)

    def get_connection_count(self) -> int:
        """
        Get current WebSocket connection count.
        Returns:
            int: The number of active WebSocket connections
        """
        try:
            if hasattr(self, 'active_connections'):
                if isinstance(self.active_connections, dict):
                    total_connections = sum(len(connections) for connections in self.active_connections.values())
                    return total_connections
                elif isinstance(self.active_connections, list):
                    return len(self.active_connections)
                else:
                    return 0
            else:
                return 0
        except Exception as e:
            raise Exception(f"WebSocket connection count failed: {e}")