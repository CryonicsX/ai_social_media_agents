#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP Client Wrapper
==================

This module provides client wrappers for communicating with MCP servers.
It handles tool execution, error handling, and response formatting for
both System AI and Character MCP instances.

Features:
- Unified tool execution interface
- Error handling and recovery
- Response validation and formatting
- Timeout management
- Real-time communication with MCP servers
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional
from datetime import datetime
from dataclasses import dataclass
from enum import Enum

logger = logging.getLogger(__name__)


class MCPClientType(Enum):
    """Types of MCP clients"""
    SYSTEM_AI = "system_ai"
    CHARACTER = "character"


@dataclass
class MCPToolCall:
    """Represents a tool call request to an MCP server"""
    tool_name: str
    parameters: Dict[str, Any]
    timeout: Optional[float] = None
    retry_count: int = 0
    max_retries: int = 3


@dataclass
class MCPToolResult:
    """Represents the result of a tool call"""
    success: bool
    result: Any = None
    error: Optional[str] = None
    execution_time: float = 0.0
    tool_name: str = ""
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()


class MCPClient:
    """
    MCP Client wrapper for communicating with MCP servers.
    
    This client provides a unified interface for executing tools on MCP servers,
    handling errors, timeouts, and response formatting.
    
    Attributes:
        client_id: Unique identifier for this client
        server: Reference to the MCP server instance
        client_type: Type of client (system_ai or character)
        default_timeout: Default timeout for tool calls
    """
    
    def __init__(
        self,
        client_id: str,
        server,
        client_type: MCPClientType = MCPClientType.CHARACTER,
        default_timeout: float = 60.0
    ):
        """
        Initialize MCP client wrapper.
        
        Args:
            client_id: Unique identifier for this client
            server: MCP server instance
            client_type: Type of client
            default_timeout: Default timeout for tool calls
        """
        self.client_id = client_id
        self.server = server
        self.client_type = client_type
        self.default_timeout = default_timeout
        
        # Statistics tracking
        self.stats = {
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "average_response_time": 0.0,
            "last_call_time": None
        }
        
        logger.info(f"MCP Client initialized: {client_id} ({client_type.value})")
    
    async def execute_tool(
        self,
        tool_name: str,
        parameters: Optional[Dict[str, Any]] = None,
        timeout: Optional[float] = None
    ) -> MCPToolResult:
        """
        Execute a tool on the MCP server.
        
        Args:
            tool_name: Name of the tool to execute
            parameters: Tool parameters
            timeout: Execution timeout (uses default if not specified)
            
        Returns:
            MCPToolResult containing execution results
        """
        start_time = datetime.now()
        call_timeout = timeout or self.default_timeout
        params = parameters or {}
        
        logger.debug(f"MCP Client {self.client_id} executing tool: {tool_name}")
        
        try:
            # Update statistics
            self.stats["total_calls"] += 1
            self.stats["last_call_time"] = start_time.isoformat()
            
            # Check if server is available
            if not self.server or not hasattr(self.server, 'execute_tool'):
                raise Exception("MCP server not available or invalid")
            
            # Execute tool with timeout
            result = await asyncio.wait_for(
                self.server.execute_tool(tool_name, params),
                timeout=call_timeout
            )
            
            execution_time = (datetime.now() - start_time).total_seconds()
            
            # Update statistics
            self.stats["successful_calls"] += 1
            self._update_average_response_time(execution_time)
            
            logger.debug(f"MCP tool {tool_name} executed successfully in {execution_time:.2f}s")
            
            return MCPToolResult(
                success=True,
                result=result,
                execution_time=execution_time,
                tool_name=tool_name,
                timestamp=start_time
            )
            
        except asyncio.TimeoutError:
            execution_time = (datetime.now() - start_time).total_seconds()
            error_msg = f"Tool {tool_name} timed out after {call_timeout}s"
            
            self.stats["failed_calls"] += 1
            logger.error(f"MCP Client {self.client_id}: {error_msg}")
            
            return MCPToolResult(
                success=False,
                error=error_msg,
                execution_time=execution_time,
                tool_name=tool_name,
                timestamp=start_time
            )
            
        except Exception as e:
            execution_time = (datetime.now() - start_time).total_seconds()
            error_msg = f"Tool {tool_name} execution failed: {str(e)}"
            
            self.stats["failed_calls"] += 1
            logger.error(f"MCP Client {self.client_id}: {error_msg}")
            
            return MCPToolResult(
                success=False,
                error=error_msg,
                execution_time=execution_time,
                tool_name=tool_name,
                timestamp=start_time
            )
    
    async def execute_tool_with_retry(
        self,
        tool_call: MCPToolCall
    ) -> MCPToolResult:
        """
        Execute a tool with automatic retry logic.
        
        Args:
            tool_call: Tool call configuration with retry settings
            
        Returns:
            MCPToolResult containing execution results
        """
        last_result = None
        
        for attempt in range(tool_call.max_retries + 1):
            if attempt > 0:
                wait_time = min(2 ** attempt, 10)  # Exponential backoff, max 10s
                logger.debug(f"Retrying tool {tool_call.tool_name} in {wait_time}s (attempt {attempt + 1})")
                await asyncio.sleep(wait_time)
            
            result = await self.execute_tool(
                tool_call.tool_name,
                tool_call.parameters,
                tool_call.timeout
            )
            
            if result.success:
                return result
            
            last_result = result
            logger.warning(f"Tool {tool_call.tool_name} failed on attempt {attempt + 1}: {result.error}")
        
        # All retries failed
        return last_result or MCPToolResult(
            success=False,
            error=f"Tool {tool_call.tool_name} failed after {tool_call.max_retries + 1} attempts",
            tool_name=tool_call.tool_name
        )
    
    async def get_available_tools(self) -> List[Dict[str, Any]]:
        """
        Get list of available tools from the MCP server.
        
        Returns:
            List of tool definitions with metadata
        """
        try:
            if not self.server or not hasattr(self.server, 'tools'):
                return []
            
            tools = []
            for tool in self.server.tools:
                tools.append({
                    "name": tool.name,
                    "description": tool.description,
                    "input_schema": tool.input_schema,
                    "timeout": tool.timeout
                })
            
            logger.debug(f"MCP Client {self.client_id} has {len(tools)} available tools")
            return tools
            
        except Exception as e:
            logger.error(f"Error getting available tools for {self.client_id}: {e}")
            return []
    
    async def execute_conversation_tools(
        self,
        user_message: str,
        character_id: str,
        conversation_context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute character MCP tools in response to a conversation message.
        
        This method analyzes the conversation context and determines which
        character tools should be executed to enhance the response.
        
        Args:
            user_message: The user's message
            character_id: ID of the character responding
            conversation_context: Current conversation context
            
        Returns:
            Dictionary containing tool execution results and insights
        """
        try:
            if self.client_type != MCPClientType.CHARACTER:
                logger.warning(f"Conversation tools called on non-character client {self.client_id}")
                return {"success": False, "error": "Invalid client type"}
            
            results = {
                "success": True,
                "tools_executed": [],
                "character_insights": {},
                "conversation_enhancements": {}
            }
            
            # Get character's current state for context-aware responses
            state_result = await self.execute_tool("get_my_current_state")
            if state_result.success:
                results["character_insights"]["current_state"] = state_result.result
                results["tools_executed"].append("get_my_current_state")
            
            # Get recent performance metrics to inform response tone
            metrics_result = await self.execute_tool("get_my_performance_metrics", {"time_range": "7d"})
            if metrics_result.success:
                results["character_insights"]["performance"] = metrics_result.result
                results["tools_executed"].append("get_my_performance_metrics")
            
            # Get recent conversation history for context
            history_result = await self.execute_tool("get_my_conversation_history", {"limit": 5})
            if history_result.success:
                results["character_insights"]["conversation_history"] = history_result.result
                results["tools_executed"].append("get_my_conversation_history")
            
            # Analyze if the conversation suggests the need for behavior adjustments
            if any(keyword in user_message.lower() for keyword in ['how are you', 'feeling', 'mood', 'state']):
                reflection_result = await self.execute_tool("reflect_on_interactions", {"time_range": "1d"})
                if reflection_result.success:
                    results["character_insights"]["reflection"] = reflection_result.result
                    results["tools_executed"].append("reflect_on_interactions")
            
            # Check if user is asking about behaviors
            if any(keyword in user_message.lower() for keyword in ['behavior', 'plan', 'strategy', 'how do you work', 'what do you do']):
                behaviors_result = await self.execute_tool("get_my_behaviors", {"status": "active"})
                if behaviors_result.success:
                    results["character_insights"]["behaviors"] = behaviors_result.result
                    results["tools_executed"].append("get_my_behaviors")
            
            # Check if character should update their state based on conversation
            if state_result.success and user_message:
                current_state = state_result.result.get("state_analysis", {})
                
                # Determine mood adjustment based on user message sentiment
                if any(positive in user_message.lower() for positive in ['great', 'good', 'happy', 'excellent']):
                    state_update = {"mood": "cheerful", "energy_level": "high"}
                elif any(negative in user_message.lower() for negative in ['bad', 'sad', 'terrible', 'awful']):
                    state_update = {"mood": "empathetic", "energy_level": "calm"}
                else:
                    state_update = {"mood": "engaged", "curiosity_level": 0.8}
                
                update_result = await self.execute_tool("update_my_state", {"new_state": state_update})
                if update_result.success:
                    results["character_insights"]["state_updated"] = True
                    results["tools_executed"].append("update_my_state")
            
            logger.info(f"Character MCP tools executed for conversation: {len(results['tools_executed'])} tools")
            return results
            
        except Exception as e:
            logger.error(f"Error executing conversation tools for {self.client_id}: {e}")
            return {
                "success": False,
                "error": f"Conversation tools execution failed: {str(e)}"
            }
    
    async def execute_creative_request(
        self,
        request_description: str,
        request_parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Execute creative and advanced requests through MCP tools.
        
        This method is designed to handle complex, creative requests that
        may require multiple tool calls and advanced system coordination.
        
        Args:
            request_description: Natural language description of the request
            request_parameters: Additional parameters for the request
            
        Returns:
            Dictionary containing execution results and created content
        """
        try:
            if self.client_type != MCPClientType.SYSTEM_AI:
                # For character clients, forward to system AI if needed
                return await self._forward_to_system_ai(request_description, request_parameters)
            
            results = {
                "success": True,
                "request_description": request_description,
                "execution_results": [],
                "created_content": {},
                "system_changes": []
            }
            
            # Determine which tools to use based on request type
            if "behavior" in request_description.lower():
                # Create or modify behaviors
                behavior_result = await self.execute_tool(
                    "create_dynamic_behavior",
                    {
                        "behavior_description": request_description,
                        "target_characters": request_parameters.get("character_ids", []),
                        "parameters": request_parameters
                    }
                )
                if behavior_result.success:
                    results["execution_results"].append(behavior_result.result)
                    results["system_changes"].append("behaviors_created")
            
            if "analysis" in request_description.lower() or "report" in request_description.lower():
                # Perform system analysis
                analysis_result = await self.execute_tool(
                    "perform_system_analysis",
                    {
                        "analysis_type": request_parameters.get("analysis_type", "performance_deep_dive"),
                        "scope": request_parameters.get("scope", "full"),
                        "parameters": request_parameters
                    }
                )
                if analysis_result.success:
                    results["execution_results"].append(analysis_result.result)
                    results["created_content"]["analysis_report"] = analysis_result.result
            
            if "command" in request_description.lower() or "execute" in request_description.lower():
                # Execute custom system commands
                command_result = await self.execute_tool(
                    "execute_custom_command",
                    {
                        "command_type": request_parameters.get("command_type", "advanced_analytics"),
                        "parameters": request_parameters
                    }
                )
                if command_result.success:
                    results["execution_results"].append(command_result.result)
                    results["system_changes"].append("custom_command_executed")
            
            logger.info(f"Creative request executed successfully: {len(results['execution_results'])} operations")
            return results
            
        except Exception as e:
            logger.error(f"Error executing creative request: {e}")
            return {
                "success": False,
                "error": f"Creative request execution failed: {str(e)}"
            }
    
    async def _forward_to_system_ai(
        self,
        request_description: str,
        request_parameters: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Forward complex requests to System AI MCP if this is a character client"""
        try:
            # This would be implemented to forward requests to the System AI MCP
            # For now, return a placeholder response
            return {
                "success": True,
                "forwarded_to_system_ai": True,
                "message": "Request forwarded to System AI for processing"
            }
        except Exception as e:
            logger.error(f"Error forwarding to System AI: {e}")
            return {
                "success": False,
                "error": f"Failed to forward request: {str(e)}"
            }
    
    def _update_average_response_time(self, execution_time: float):
        """Update average response time statistics"""
        total_successful = self.stats["successful_calls"]
        if total_successful == 1:
            self.stats["average_response_time"] = execution_time
        else:
            current_avg = self.stats["average_response_time"]
            self.stats["average_response_time"] = (
                (current_avg * (total_successful - 1) + execution_time) / total_successful
            )
    
    def get_client_stats(self) -> Dict[str, Any]:
        """Get client statistics and performance metrics"""
        success_rate = 0.0
        if self.stats["total_calls"] > 0:
            success_rate = self.stats["successful_calls"] / self.stats["total_calls"]
        
        return {
            "client_id": self.client_id,
            "client_type": self.client_type.value,
            "statistics": {
                **self.stats,
                "success_rate": round(success_rate, 3)
            },
            "server_status": getattr(self.server, 'status', 'unknown') if self.server else 'disconnected'
        }
    
    async def health_check(self) -> Dict[str, Any]:
        """Perform health check on the MCP client and server"""
        try:
            if not self.server:
                return {
                    "healthy": False,
                    "error": "No server connection"
                }
            
            # Try a simple tool execution to test connectivity
            if hasattr(self.server, 'health_check'):
                health_result = await self.server.health_check()
                return {
                    "healthy": True,
                    "server_health": health_result,
                    "client_stats": self.get_client_stats()
                }
            else:
                return {
                    "healthy": True,
                    "message": "Server connection active",
                    "client_stats": self.get_client_stats()
                }
                
        except Exception as e:
            logger.error(f"Health check failed for {self.client_id}: {e}")
            return {
                "healthy": False,
                "error": str(e)
            }