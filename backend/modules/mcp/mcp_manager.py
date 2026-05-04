#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP Manager
===========

This module provides comprehensive management for all MCP server instances
in the AI Agent system. It handles dynamic spawning, lifecycle management,
and coordination between System AI and Character MCP instances.

Features:
- Dynamic MCP server creation and destruction
- Character-specific MCP instance management
- System AI MCP coordination
- Health monitoring and recovery
- Resource management and optimization
- Security and isolation enforcement
"""

import asyncio
import logging
import weakref
from typing import Dict, List, Any, Optional, Set
from datetime import datetime
from dataclasses import dataclass, field
from enum import Enum

from mcp_servers.system_mcp.server import SystemMCPServer
from mcp_servers.character_mcp.server import CharacterMCPServer
from mcp_servers.base_server import MCPServerConfig, ServerStatus
from .mcp_registry import MCPRegistry
from .mcp_client import MCPClient

logger = logging.getLogger(__name__)


class MCPInstanceType(Enum):
    """Types of MCP instances"""
    SYSTEM_AI = "system_ai"
    CHARACTER = "character"


@dataclass
class MCPInstance:
    """Represents an active MCP server instance"""
    instance_id: str
    instance_type: MCPInstanceType
    server: Any  # MCP Server instance
    client: Optional[MCPClient]
    character_id: Optional[str] = None
    created_at: datetime = field(default_factory=datetime.now)
    last_activity: datetime = field(default_factory=datetime.now)
    health_status: str = "healthy"
    resource_usage: Dict[str, Any] = field(default_factory=dict)


class MCPManager:
    """
    MCP Manager for dynamic instance management.
    
    This class orchestrates the creation, management, and coordination of all
    MCP server instances in the AI Agent system. It provides a central point
    for MCP lifecycle management and inter-instance communication.
    
    Attributes:
        system_mcp: System AI MCP server instance
        character_mcps: Dictionary of character MCP instances
        registry: MCP instance registry
        config: Manager configuration
        dependencies: System dependencies (managers, database)
    """
    
    def __init__(
        self,
        character_manager,
        behavior_manager,
        integrations_manager,
        db_client=None,
        config: Optional[Dict[str, Any]] = None
    ):
        """
        Initialize the MCP Manager.
        
        Args:
            character_manager: Character management service
            behavior_manager: Behavior management service
            integrations_manager: Social media integrations service
            db_client: Database client for data operations
            config: Optional manager configuration
        """
        self.character_manager = character_manager
        self.behavior_manager = behavior_manager
        self.integrations_manager = integrations_manager
        self.db = db_client
        
        # Configuration
        self.config = {
            "max_character_instances": 1000,
            "health_check_interval": 60.0,
            "resource_cleanup_interval": 300.0,
            "instance_timeout": 3600.0,  # 1 hour
            "enable_auto_scaling": True,
            **(config or {})
        }
        
        # Instance management
        self.system_mcp: Optional[SystemMCPServer] = None
        self.character_mcps: Dict[str, MCPInstance] = {}
        self.registry = MCPRegistry()
        
        # Background tasks
        self._health_check_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        
        # Statistics
        self.stats = {
            "total_instances_created": 0,
            "total_instances_destroyed": 0,
            "current_active_instances": 0,
            "system_mcp_calls": 0,
            "character_mcp_calls": 0,
            "last_cleanup": None
        }
        
        logger.info("MCP Manager initialized with dynamic instance management")
    
    async def initialize(self):
        """Initialize the MCP Manager and start System AI MCP"""
        try:
            logger.info("Initializing MCP Manager...")
            
            # Create and start System AI MCP
            await self._create_system_mcp()
            
            # Start background tasks
            self._health_check_task = asyncio.create_task(self._health_check_loop())
            self._cleanup_task = asyncio.create_task(self._cleanup_loop())
            
            # Load existing character MCPs if any
            await self._load_existing_character_mcps()
            
            logger.info("MCP Manager initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize MCP Manager: {e}")
            raise
    
    async def shutdown(self):
        """Shutdown the MCP Manager and all instances"""
        try:
            logger.info("Shutting down MCP Manager...")
            
            # Cancel background tasks
            if self._health_check_task and not self._health_check_task.done():
                self._health_check_task.cancel()
            if self._cleanup_task and not self._cleanup_task.done():
                self._cleanup_task.cancel()
            
            # Shutdown all character MCPs
            character_ids = list(self.character_mcps.keys())
            for character_id in character_ids:
                await self.destroy_character_mcp(character_id)
            
            # Shutdown System AI MCP
            if self.system_mcp:
                await self.system_mcp.stop()
                self.system_mcp = None
            
            logger.info("MCP Manager shutdown completed")
            
        except Exception as e:
            logger.error(f"Error during MCP Manager shutdown: {e}")
    
    async def cleanup(self):
        """Cleanup method expected by main application"""
        await self.shutdown()
    
    # ==================== System AI MCP Management ====================
    
    async def _create_system_mcp(self):
        """Create and start the System AI MCP server"""
        try:
            logger.info("Creating System AI MCP server...")
            
            config = MCPServerConfig(
                name="SystemAI_Master",
                version="1.0.0",
                max_tools=50,
                max_concurrent_calls=20,
                default_timeout=90.0,
                enable_logging=True,
                log_level="INFO",
                health_check_interval=30.0
            )
            
            self.system_mcp = SystemMCPServer(
                character_manager=self.character_manager,
                behavior_manager=self.behavior_manager,
                integrations_manager=self.integrations_manager,
                db_client=self.db,
                config=config
            )
            
            # Start the server
            await self.system_mcp.start()
            
            # Register in registry
            instance = MCPInstance(
                instance_id="system_ai_master",
                instance_type=MCPInstanceType.SYSTEM_AI,
                server=self.system_mcp,
                client=MCPClient("system_ai_master", self.system_mcp)
            )
            
            await self.registry.register_instance(instance)
            self.stats["total_instances_created"] += 1
            self.stats["current_active_instances"] += 1
            
            logger.info("System AI MCP server created and started successfully")
            
        except Exception as e:
            logger.error(f"Failed to create System AI MCP: {e}")
            raise
    
    async def get_system_mcp_client(self) -> Optional[MCPClient]:
        """Get a client for the System AI MCP"""
        if self.system_mcp and self.system_mcp.status == ServerStatus.RUNNING:
            instance = await self.registry.get_instance("system_ai_master")
            return instance.client if instance else None
        return None
    
    # ==================== Character MCP Management ====================
    
    async def create_character_mcp(self, character_id: str) -> bool:
        """
        Create and start a new Character MCP instance.
        
        Args:
            character_id: ID of the character to create MCP for
            
        Returns:
            Boolean indicating success
        """
        try:
            # Check if instance already exists
            if character_id in self.character_mcps:
                logger.warning(f"Character MCP already exists for {character_id}")
                return True
            
            # Check instance limits
            if len(self.character_mcps) >= self.config["max_character_instances"]:
                logger.error(f"Maximum character instances ({self.config['max_character_instances']}) reached")
                return False
            
            logger.info(f"Creating Character MCP for {character_id}")
            
            # Get character data
            character = await self.character_manager.get_character(character_id)
            if not character:
                logger.error(f"Character {character_id} not found")
                return False
            
            # Convert character to dict format
            character_data = {
                "bio": getattr(character, 'bio', {}),
                "personality": getattr(character, 'personality', {}),
                "core_values": getattr(character, 'core_values', []),
                "backstory": getattr(character, 'backstory', ''),
                "quirks": getattr(character, 'quirks', [])
            }
            
            # Create server configuration
            character_name = character_data.get("bio", {}).get("name", "Character")
            config = MCPServerConfig(
                name=f"Character_{character_name}_{character_id[:8]}",
                version="1.0.0",
                max_tools=25,
                max_concurrent_calls=5,
                default_timeout=60.0,
                enable_logging=True,
                log_level="INFO",
                health_check_interval=60.0
            )
            
            # Create Character MCP server
            character_mcp = CharacterMCPServer(
                character_id=character_id,
                character_data=character_data,
                character_manager=self.character_manager,
                behavior_manager=self.behavior_manager,
                integrations_manager=self.integrations_manager,
                db_client=self.db,
                config=config
            )
            
            # Start the server
            await character_mcp.start()
            
            # Create instance record
            instance = MCPInstance(
                instance_id=f"character_{character_id}",
                instance_type=MCPInstanceType.CHARACTER,
                server=character_mcp,
                client=MCPClient(f"character_{character_id}", character_mcp),
                character_id=character_id
            )
            
            # Register and store
            await self.registry.register_instance(instance)
            self.character_mcps[character_id] = instance
            
            # Update statistics
            self.stats["total_instances_created"] += 1
            self.stats["current_active_instances"] += 1
            
            logger.info(f"Character MCP created successfully for {character_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to create Character MCP for {character_id}: {e}")
            return False
    
    async def destroy_character_mcp(self, character_id: str) -> bool:
        """
        Destroy a Character MCP instance.
        
        Args:
            character_id: ID of the character whose MCP to destroy
            
        Returns:
            Boolean indicating success
        """
        try:
            if character_id not in self.character_mcps:
                logger.warning(f"Character MCP not found for {character_id}")
                return True
            
            logger.info(f"Destroying Character MCP for {character_id}")
            
            instance = self.character_mcps[character_id]
            
            # Stop the server
            if instance.server:
                await instance.server.stop()
            
            # Unregister from registry
            await self.registry.unregister_instance(instance.instance_id)
            
            # Remove from local storage
            del self.character_mcps[character_id]
            
            # Update statistics
            self.stats["total_instances_destroyed"] += 1
            self.stats["current_active_instances"] -= 1
            
            logger.info(f"Character MCP destroyed successfully for {character_id}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to destroy Character MCP for {character_id}: {e}")
            return False
    
    async def get_character_mcp_client(self, character_id: str) -> Optional[MCPClient]:
        """
        Get a client for a specific Character MCP.
        
        Args:
            character_id: ID of the character
            
        Returns:
            MCPClient instance or None if not found
        """
        instance = self.character_mcps.get(character_id)
        if instance and instance.server.status == ServerStatus.RUNNING:
            instance.last_activity = datetime.now()
            return instance.client
        return None
    
    async def ensure_character_mcp(self, character_id: str) -> Optional[MCPClient]:
        """
        Ensure a Character MCP exists and return its client.
        
        Args:
            character_id: ID of the character
            
        Returns:
            MCPClient instance or None if creation failed
        """
        # Check if already exists
        client = await self.get_character_mcp_client(character_id)
        if client:
            return client
        
        # Create new instance
        success = await self.create_character_mcp(character_id)
        if success:
            return await self.get_character_mcp_client(character_id)
        
        return None
    
    # ==================== Instance Management ====================
    
    async def list_active_instances(self) -> List[Dict[str, Any]]:
        """Get list of all active MCP instances"""
        instances = []
        
        # Add System AI instance
        if self.system_mcp:
            instances.append({
                "instance_id": "system_ai_master",
                "type": "system_ai",
                "status": self.system_mcp.status.value,
                "character_id": None,
                "created_at": self.system_mcp.stats.get("start_time"),
                "uptime": self.system_mcp.stats.get("uptime", 0)
            })
        
        # Add Character instances
        for character_id, instance in self.character_mcps.items():
            instances.append({
                "instance_id": instance.instance_id,
                "type": "character",
                "status": instance.server.status.value,
                "character_id": character_id,
                "created_at": instance.created_at,
                "last_activity": instance.last_activity,
                "health_status": instance.health_status
            })
        
        return instances
    
    async def get_instance_stats(self) -> Dict[str, Any]:
        """Get comprehensive statistics about MCP instances"""
        active_instances = await self.list_active_instances()
        
        return {
            "total_stats": self.stats.copy(),
            "active_instances": {
                "total": len(active_instances),
                "system_ai": len([i for i in active_instances if i["type"] == "system_ai"]),
                "characters": len([i for i in active_instances if i["type"] == "character"])
            },
            "health_summary": {
                "healthy": len([i for i in active_instances if i.get("health_status") == "healthy"]),
                "unhealthy": len([i for i in active_instances if i.get("health_status") != "healthy"])
            },
            "resource_usage": await self._calculate_resource_usage(),
            "timestamp": datetime.now().isoformat()
        }
    
    # ==================== Health Monitoring ====================
    
    async def _health_check_loop(self):
        """Background task for health monitoring"""
        while True:
            try:
                await asyncio.sleep(self.config["health_check_interval"])
                await self._perform_health_checks()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(60)  # Wait before retry
    
    async def _perform_health_checks(self):
        """Perform health checks on all instances"""
        try:
            # Check System AI MCP
            if self.system_mcp:
                if self.system_mcp.status != ServerStatus.RUNNING:
                    logger.warning("System AI MCP is not running, attempting restart...")
                    await self._restart_system_mcp()
            
            # Check Character MCPs
            unhealthy_characters = []
            for character_id, instance in self.character_mcps.items():
                if instance.server.status != ServerStatus.RUNNING:
                    logger.warning(f"Character MCP {character_id} is not running")
                    instance.health_status = "unhealthy"
                    unhealthy_characters.append(character_id)
                elif self._is_instance_stale(instance):
                    logger.info(f"Character MCP {character_id} is stale, considering cleanup")
                    unhealthy_characters.append(character_id)
                else:
                    instance.health_status = "healthy"
            
            # Handle unhealthy instances
            for character_id in unhealthy_characters:
                if self.config.get("auto_restart_unhealthy", True):
                    await self._restart_character_mcp(character_id)
                    
        except Exception as e:
            logger.error(f"Error performing health checks: {e}")
    
    async def _cleanup_loop(self):
        """Background task for resource cleanup"""
        while True:
            try:
                await asyncio.sleep(self.config["resource_cleanup_interval"])
                await self._perform_cleanup()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(300)  # Wait before retry
    
    async def _perform_cleanup(self):
        """Perform resource cleanup operations"""
        try:
            logger.debug("Performing MCP resource cleanup...")
            
            # Identify stale instances
            stale_instances = []
            for character_id, instance in self.character_mcps.items():
                if self._is_instance_stale(instance):
                    stale_instances.append(character_id)
            
            # Clean up stale instances
            for character_id in stale_instances:
                logger.info(f"Cleaning up stale Character MCP for {character_id}")
                await self.destroy_character_mcp(character_id)
            
            # Update cleanup timestamp
            self.stats["last_cleanup"] = datetime.now().isoformat()
            
            if stale_instances:
                logger.info(f"Cleaned up {len(stale_instances)} stale MCP instances")
                
        except Exception as e:
            logger.error(f"Error performing cleanup: {e}")
    
    def _is_instance_stale(self, instance: MCPInstance) -> bool:
        """Check if an instance is stale and should be cleaned up"""
        if not self.config.get("enable_auto_scaling", True):
            return False
        
        # Check if instance hasn't been active recently
        time_since_activity = (datetime.now() - instance.last_activity).total_seconds()
        return time_since_activity > self.config["instance_timeout"]
    
    # ==================== Recovery Operations ====================
    
    async def _restart_system_mcp(self):
        """Restart the System AI MCP"""
        try:
            logger.info("Restarting System AI MCP...")
            
            if self.system_mcp:
                await self.system_mcp.stop()
            
            await self._create_system_mcp()
            logger.info("System AI MCP restarted successfully")
            
        except Exception as e:
            logger.error(f"Failed to restart System AI MCP: {e}")
    
    async def _restart_character_mcp(self, character_id: str):
        """Restart a Character MCP"""
        try:
            logger.info(f"Restarting Character MCP for {character_id}")
            
            # Destroy existing instance
            await self.destroy_character_mcp(character_id)
            
            # Create new instance
            success = await self.create_character_mcp(character_id)
            if success:
                logger.info(f"Character MCP restarted successfully for {character_id}")
            else:
                logger.error(f"Failed to restart Character MCP for {character_id}")
                
        except Exception as e:
            logger.error(f"Error restarting Character MCP for {character_id}: {e}")
    
    # ==================== Character Lifecycle Integration ====================
    
    async def on_character_created(self, character_id: str):
        """Handle character creation event"""
        logger.info(f"Character created: {character_id}, creating MCP instance...")
        await self.create_character_mcp(character_id)
    
    async def on_character_deleted(self, character_id: str):
        """Handle character deletion event"""
        logger.info(f"Character deleted: {character_id}, destroying MCP instance...")
        await self.destroy_character_mcp(character_id)
    
    async def on_character_updated(self, character_id: str):
        """Handle character update event"""
        logger.info(f"Character updated: {character_id}, refreshing MCP instance...")
        # Restart to pick up new character data
        await self._restart_character_mcp(character_id)
    
    # ==================== Helper Methods ====================
    
    async def _load_existing_character_mcps(self):
        """Load MCPs for existing active characters"""
        try:
            if not self.db:
                return
            
            # Get all active characters
            characters = await self.db.characters.find(
                {"is_active": True}
            ).limit(self.config["max_character_instances"]).to_list(length=None)
            
            logger.info(f"Loading MCPs for {len(characters)} existing characters...")
            
            # Create MCPs for active characters
            for char in characters:
                character_id = char.get("character_id") or str(char.get("_id"))
                if character_id:
                    await self.create_character_mcp(character_id)
                    
        except Exception as e:
            logger.error(f"Error loading existing character MCPs: {e}")
    
    async def _calculate_resource_usage(self) -> Dict[str, Any]:
        """Calculate resource usage across all instances"""
        try:
            total_memory = 0
            total_cpu = 0
            total_calls = 0
            
            # System AI stats
            if self.system_mcp:
                total_calls += self.system_mcp.stats.get("total_calls", 0)
            
            # Character MCP stats
            for instance in self.character_mcps.values():
                if instance.server:
                    total_calls += instance.server.stats.get("total_calls", 0)
            
            return {
                "total_memory_mb": total_memory,
                "total_cpu_percent": total_cpu,
                "total_api_calls": total_calls,
                "active_instances": len(self.character_mcps) + (1 if self.system_mcp else 0)
            }
            
        except Exception as e:
            logger.error(f"Error calculating resource usage: {e}")
            return {"error": str(e)}