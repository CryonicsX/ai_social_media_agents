#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Base MCP Server Implementation
==============================

This module provides the base class for all MCP servers in the AI Agent system.
It handles common functionality like server lifecycle, tool registration,
error handling, and logging.

Features:
- Async server management
- Tool registration and validation
- Error handling and recovery
- Logging and monitoring
- Health checks
"""

import asyncio
import logging
import json
import traceback
from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional, Callable, Union
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

# MCP implementation without external dependencies
# We'll implement our own MCP-like interface

logger = logging.getLogger(__name__)


class ServerStatus(Enum):
    """Server status enumeration"""
    STOPPED = "stopped"
    STARTING = "starting"
    RUNNING = "running"
    STOPPING = "stopping"
    ERROR = "error"


@dataclass
class MCPToolDefinition:
    """Tool definition for MCP server"""
    name: str
    description: str
    handler: Callable
    input_schema: Dict[str, Any]
    required_permissions: List[str] = field(default_factory=list)
    rate_limit: Optional[int] = None  # calls per minute
    timeout: float = 30.0  # seconds


@dataclass
class MCPServerConfig:
    """Configuration for MCP server"""
    name: str
    version: str = "1.0.0"
    max_tools: int = 100
    max_concurrent_calls: int = 10
    default_timeout: float = 30.0
    enable_logging: bool = True
    log_level: str = "INFO"
    health_check_interval: float = 60.0  # seconds


class BaseMCPServer(ABC):
    """
    Base class for all MCP servers in the AI Agent system.
    
    This class provides common functionality and enforces a consistent
    interface for all MCP server implementations.
    
    Attributes:
        config: Server configuration
        status: Current server status
        tools: Dictionary of registered tools
        server: MCP server instance
        stats: Runtime statistics
    """
    
    def __init__(self, config: MCPServerConfig):
        """
        Initialize the base MCP server.
        
        Args:
            config: Server configuration object
        """
        self.config = config
        self.status = ServerStatus.STOPPED
        self.tools: Dict[str, MCPToolDefinition] = {}
        self.server_instance: Optional[Any] = None
        self.stats = {
            "start_time": None,
            "total_calls": 0,
            "successful_calls": 0,
            "failed_calls": 0,
            "last_error": None,
            "uptime": 0
        }
        
        # Setup logging
        self._setup_logging()
        
        # Initialize semaphore for concurrent call limiting
        self._call_semaphore = asyncio.Semaphore(config.max_concurrent_calls)
        
        # Health check task
        self._health_check_task: Optional[asyncio.Task] = None
        
        logger.info(f"Initialized {self.__class__.__name__} with config: {config.name}")
    
    def _setup_logging(self):
        """Setup logging configuration for the server"""
        if not self.config.enable_logging:
            return
        
        # Configure logger for this server instance
        server_logger = logging.getLogger(f"{__name__}.{self.config.name}")
        server_logger.setLevel(getattr(logging, self.config.log_level))
        
        # Create handler if not exists
        if not server_logger.handlers:
            handler = logging.StreamHandler()
            formatter = logging.Formatter(
                f'%(asctime)s - {self.config.name} - %(levelname)s - %(message)s'
            )
            handler.setFormatter(formatter)
            server_logger.addHandler(handler)
    
    @abstractmethod
    async def initialize_tools(self) -> List[MCPToolDefinition]:
        """
        Initialize and return the list of tools for this server.
        
        This method must be implemented by subclasses to define
        the specific tools available for their MCP server.
        
        Returns:
            List of MCPToolDefinition objects
        """
        pass
    
    @abstractmethod
    async def get_system_prompts(self) -> List[str]:
        """
        Get system prompts for this MCP server.
        
        Returns:
            List of system prompt strings
        """
        pass
    
    async def start(self, host: str = "localhost", port: int = 0) -> int:
        """
        Start the MCP server.
        
        Args:
            host: Host to bind to
            port: Port to bind to (0 for auto-assignment)
            
        Returns:
            The actual port the server is running on
            
        Raises:
            RuntimeError: If server fails to start
        """
        try:
            self.status = ServerStatus.STARTING
            logger.info(f"Starting {self.config.name} MCP server...")
            
            # Initialize our MCP-like server implementation
            self.server_instance = {"name": self.config.name, "status": "running"}
            
            # Register tools
            await self._register_all_tools()
            
            # Start the server
            # Note: This is a simplified example. Actual MCP server startup
            # would depend on the specific MCP library implementation
            
            self.stats["start_time"] = datetime.now()
            self.status = ServerStatus.RUNNING
            
            # Start health check
            if self.config.health_check_interval > 0:
                self._health_check_task = asyncio.create_task(self._health_check_loop())
            
            logger.info(f"{self.config.name} MCP server started successfully on {host}:{port}")
            return port
            
        except Exception as e:
            self.status = ServerStatus.ERROR
            self.stats["last_error"] = str(e)
            logger.error(f"Failed to start {self.config.name} MCP server: {e}")
            raise RuntimeError(f"Server startup failed: {e}")
    
    async def stop(self):
        """Stop the MCP server gracefully"""
        try:
            self.status = ServerStatus.STOPPING
            logger.info(f"Stopping {self.config.name} MCP server...")
            
            # Cancel health check
            if self._health_check_task and not self._health_check_task.done():
                self._health_check_task.cancel()
            
            # Stop the server
            if self.server:
                # Note: Actual stop implementation depends on MCP library
                pass
            
            self.status = ServerStatus.STOPPED
            logger.info(f"{self.config.name} MCP server stopped successfully")
            
        except Exception as e:
            self.status = ServerStatus.ERROR
            logger.error(f"Error stopping {self.config.name} MCP server: {e}")
    
    async def _register_all_tools(self):
        """Register all tools with the MCP server"""
        try:
            # Get tools from subclass implementation
            tool_definitions = await self.initialize_tools()
            
            for tool_def in tool_definitions:
                await self._register_tool(tool_def)
            
            logger.info(f"Registered {len(tool_definitions)} tools for {self.config.name}")
            
        except Exception as e:
            logger.error(f"Failed to register tools: {e}")
            raise
    
    async def _register_tool(self, tool_def: MCPToolDefinition):
        """
        Register a single tool with the MCP server.
        
        Args:
            tool_def: Tool definition to register
        """
        try:
            # Validate tool definition
            self._validate_tool_definition(tool_def)
            
            # Wrap handler with error handling and rate limiting
            wrapped_handler = self._wrap_tool_handler(tool_def)
            
            # Create our tool representation (no external MCP dependency)
            mcp_tool = {
                "name": tool_def.name,
                "description": tool_def.description,
                "inputSchema": tool_def.input_schema,
                "handler": wrapped_handler
            }
            
            # Register with server instance
            if self.server_instance:
                # Store tool in our server implementation
                if "tools" not in self.server_instance:
                    self.server_instance["tools"] = {}
                self.server_instance["tools"][tool_def.name] = mcp_tool
            
            # Store in our registry
            self.tools[tool_def.name] = tool_def
            
            logger.debug(f"Registered tool: {tool_def.name}")
            
        except Exception as e:
            logger.error(f"Failed to register tool {tool_def.name}: {e}")
            raise
    
    def _validate_tool_definition(self, tool_def: MCPToolDefinition):
        """Validate a tool definition"""
        if not tool_def.name:
            raise ValueError("Tool name cannot be empty")
        
        if not tool_def.description:
            raise ValueError(f"Tool {tool_def.name} must have a description")
        
        if not callable(tool_def.handler):
            raise ValueError(f"Tool {tool_def.name} handler must be callable")
        
        if len(self.tools) >= self.config.max_tools:
            raise RuntimeError(f"Maximum number of tools ({self.config.max_tools}) exceeded")
    
    def _wrap_tool_handler(self, tool_def: MCPToolDefinition) -> Callable:
        """
        Wrap a tool handler with error handling, logging, and rate limiting.
        
        Args:
            tool_def: Tool definition
            
        Returns:
            Wrapped handler function
        """
        async def wrapped_handler(*args, **kwargs):
            async with self._call_semaphore:  # Limit concurrent calls
                start_time = datetime.now()
                
                try:
                    # Log call
                    logger.debug(f"Calling tool: {tool_def.name}")
                    self.stats["total_calls"] += 1
                    
                    # Apply timeout
                    result = await asyncio.wait_for(
                        tool_def.handler(*args, **kwargs),
                        timeout=tool_def.timeout
                    )
                    
                    # Log success
                    duration = (datetime.now() - start_time).total_seconds()
                    logger.debug(f"Tool {tool_def.name} completed in {duration:.2f}s")
                    self.stats["successful_calls"] += 1
                    
                    return result
                    
                except asyncio.TimeoutError:
                    self.stats["failed_calls"] += 1
                    error_msg = f"Tool {tool_def.name} timed out after {tool_def.timeout}s"
                    logger.error(error_msg)
                    return {"error": error_msg}
                    
                except Exception as e:
                    self.stats["failed_calls"] += 1
                    self.stats["last_error"] = str(e)
                    error_msg = f"Tool {tool_def.name} failed: {str(e)}"
                    logger.error(f"{error_msg}\n{traceback.format_exc()}")
                    return {"error": error_msg}
        
        return wrapped_handler
    
    async def _health_check_loop(self):
        """Health check loop that runs periodically"""
        while self.status == ServerStatus.RUNNING:
            try:
                await asyncio.sleep(self.config.health_check_interval)
                
                # Update uptime
                if self.stats["start_time"]:
                    self.stats["uptime"] = (datetime.now() - self.stats["start_time"]).total_seconds()
                
                # Perform health check
                await self._perform_health_check()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Health check failed: {e}")
    
    async def _perform_health_check(self):
        """Perform health check operations"""
        # Check if server is still responsive
        # Check error rates
        # Check memory usage, etc.
        
        total_calls = self.stats["total_calls"]
        failed_calls = self.stats["failed_calls"]
        
        if total_calls > 0:
            error_rate = failed_calls / total_calls
            if error_rate > 0.1:  # 10% error rate threshold
                logger.warning(f"High error rate detected: {error_rate:.2%}")
    
    def get_status(self) -> Dict[str, Any]:
        """Get current server status and statistics"""
        return {
            "name": self.config.name,
            "status": self.status.value,
            "stats": self.stats.copy(),
            "tools": list(self.tools.keys()),
            "config": {
                "max_tools": self.config.max_tools,
                "max_concurrent_calls": self.config.max_concurrent_calls,
                "version": self.config.version
            }
        }
    
    async def call_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """
        Call a tool by name with given arguments.
        
        Args:
            tool_name: Name of the tool to call
            arguments: Arguments to pass to the tool
            
        Returns:
            Tool execution result
            
        Raises:
            ValueError: If tool not found
        """
        if tool_name not in self.tools:
            raise ValueError(f"Tool '{tool_name}' not found")
        
        tool_def = self.tools[tool_name]
        return await tool_def.handler(**arguments)
    
    async def execute_tool(self, tool_name: str, parameters: Dict[str, Any] = None) -> Any:
        """
        Execute a tool by name with given parameters.
        
        This is an alias for call_tool to match MCP client expectations.
        
        Args:
            tool_name: Name of the tool to execute
            parameters: Parameters to pass to the tool
            
        Returns:
            Tool execution result
        """
        return await self.call_tool(tool_name, parameters or {})
    
    async def health_check(self) -> Dict[str, Any]:
        """
        Perform a health check on the server.
        
        Returns:
            Dictionary containing health status information
        """
        try:
            await self._perform_health_check()
            
            uptime = 0
            if self.stats["start_time"]:
                uptime = (datetime.now() - self.stats["start_time"]).total_seconds()
            
            return {
                "healthy": self.status == ServerStatus.RUNNING,
                "status": self.status.value,
                "uptime_seconds": uptime,
                "total_calls": self.stats["total_calls"],
                "success_rate": (
                    self.stats["successful_calls"] / self.stats["total_calls"] 
                    if self.stats["total_calls"] > 0 else 1.0
                ),
                "tool_count": len(self.tools),
                "last_error": self.stats["last_error"]
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "healthy": False,
                "status": "error",
                "error": str(e)
            }