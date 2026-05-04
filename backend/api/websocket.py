#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
WebSocket API endpoints for real-time communication.
"""

import json
from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Query
from utils.logger import get_logger
from utils.auth import verify_token
from modules.websocket.manager import WebSocketManager

logger = get_logger(__name__)
router = APIRouter(prefix="/ws", tags=["WebSocket"])

def get_websocket_manager() -> WebSocketManager:
    """
    Get WebSocket manager instance.
    
    Returns:
        WebSocketManager: Manager instance for handling WebSocket connections
    """
    return WebSocketManager()

websocket_manager = get_websocket_manager()

async def authenticate_websocket(token: str) -> dict:
    """
    Authenticate WebSocket connection using JWT token.
    
    Args:
        token: JWT token string for authentication
        
    Returns:
        dict: User authentication data including user_id, role, and username
        
    Raises:
        HTTPException: When token is invalid or authentication fails (401)
    """
    try:
        payload = verify_token(token)
        user_id = payload.get("sub")
        
        if not user_id:
            raise HTTPException(status_code=401, detail="Invalid token")
        
        return {
            "user_id": user_id,
            "role": payload.get("role", "user"),
            "username": payload.get("username", "unknown")
        }
        
    except Exception as e:
        logger.error(f"WebSocket authentication error: {e}")
        raise HTTPException(status_code=401, detail="Authentication failed")

@router.websocket("/{client_id}")
async def websocket_endpoint(
    websocket: WebSocket, 
    client_id: str,
    token: str = Query(...)
) -> None:
    """
    WebSocket endpoint with authentication for real-time communication.
    
    Handles WebSocket connections with JWT authentication and supports various
    message types including room management, ping/pong, and general messaging.
    
    Args:
        websocket: WebSocket connection instance
        client_id: Unique identifier for the client connection
        token: JWT authentication token passed as query parameter
        
    Message Types Supported:
        - join_room: Join a specific room for group communication
        - leave_room: Leave a room
        - ping: Health check message (responds with pong)
        - echo: Echo back any other message type for testing
        
    Connection Flow:
        1. Authenticate user with JWT token
        2. Accept WebSocket connection
        3. Send welcome message with connection details
        4. Handle incoming messages based on type
        5. Manage disconnection and cleanup
        
    Raises:
        WebSocketDisconnect: When client disconnects normally
        HTTPException: When authentication fails (401)
        Exception: For any other connection or processing errors
    """
    try:
        user_data = await authenticate_websocket(token)
        
        await websocket_manager.connect(websocket, client_id)
        
        await websocket.send_json({
            "type": "connection",
            "status": "connected",
            "client_id": client_id,
            "user_id": user_data["user_id"],
            "message": f"WebSocket connection established for client {client_id}"
        })
        
        logger.info(f"WebSocket authenticated connection for client {client_id}", extra={
            'client_id': client_id,
            'user_id': user_data["user_id"]
        })
        
        try:
            while True:
                data = await websocket.receive_text()
                message = json.loads(data)
                
                message_type = message.get("type")
                
                if message_type == "join_room":
                    room_id = message.get("room_id")
                    if room_id:
                        await websocket_manager.join_room(websocket, room_id)
                        await websocket.send_json({
                            "type": "room_joined",
                            "room_id": room_id,
                            "client_id": client_id
                        })
                
                elif message_type == "leave_room":
                    room_id = message.get("room_id")
                    if room_id:
                        await websocket_manager.leave_room(websocket, room_id)
                        await websocket.send_json({
                            "type": "room_left",
                            "room_id": room_id,
                            "client_id": client_id
                        })
                
                elif message_type == "ping":
                    await websocket.send_json({
                        "type": "pong",
                        "client_id": client_id,
                        "timestamp": message.get("timestamp")
                    })
                
                else:
                    await websocket.send_json({
                        "type": "echo",
                        "client_id": client_id,
                        "user_id": user_data["user_id"],
                        "data": message
                    })
                
        except WebSocketDisconnect:
            websocket_manager.disconnect(websocket, client_id)
            logger.info(f"WebSocket disconnected for client {client_id}")
        except Exception as e:
            logger.error(f"WebSocket error for client {client_id}: {str(e)}")
            websocket_manager.disconnect(websocket, client_id)
            
    except HTTPException as e:
        logger.warning(f"WebSocket authentication failed for client {client_id}: {e.detail}")
        await websocket.close(code=1008, reason="Authentication failed")
    except Exception as e:
        logger.error(f"WebSocket connection error for client {client_id}: {e}")
        await websocket.close(code=1011, reason="Internal server error")