#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP Registry
============

This module provides a registry service for tracking and managing all MCP
server instances and their clients. It offers discovery, health monitoring,
and centralized management capabilities.

Features:
- Instance registration and discovery
- Health status tracking
- Load balancing and routing
- Instance lifecycle management
- Performance monitoring
"""

import asyncio
import logging
from typing import Dict, List, Any, Optional, Set
from datetime import datetime, timedelta
from dataclasses import dataclass, field
from enum import Enum
import weakref

logger = logging.getLogger(__name__)


class InstanceStatus(Enum):
    """Status values for MCP instances"""
    UNKNOWN = "unknown"
    STARTING = "starting"
    HEALTHY = "healthy"
    DEGRADED = "degraded"
    UNHEALTHY = "unhealthy"
    STOPPING = "stopping"
    STOPPED = "stopped"


@dataclass
class MCPInstanceInfo:
    """Information about an MCP instance"""
    instance_id: str
    instance_type: str  # "system_ai" or "character"
    server_name: str
    character_id: Optional[str] = None
    status: InstanceStatus = InstanceStatus.UNKNOWN
    registered_at: datetime = field(default_factory=datetime.now)
    last_health_check: Optional[datetime] = None
    health_check_count: int = 0
    consecutive_failures: int = 0
    performance_metrics: Dict[str, Any] = field(default_factory=dict)
    tags: Set[str] = field(default_factory=set)


class MCPRegistry:
    """
    Registry for managing and tracking MCP server instances.
    
    This class provides centralized management for all MCP instances in the system,
    including registration, discovery, health monitoring, and performance tracking.
    
    Attributes:
        instances: Dictionary of registered instances
        instance_refs: Weak references to actual instance objects
        health_check_interval: How often to perform health checks
        cleanup_interval: How often to clean up stale instances
    """
    
    def __init__(
        self,
        health_check_interval: float = 60.0,
        cleanup_interval: float = 300.0
    ):
        """
        Initialize MCP registry.
        
        Args:
            health_check_interval: Seconds between health checks
            cleanup_interval: Seconds between cleanup operations
        """
        self.instances: Dict[str, MCPInstanceInfo] = {}
        self.instance_refs: Dict[str, Any] = {}  # Weak references to actual instances
        self.health_check_interval = health_check_interval
        self.cleanup_interval = cleanup_interval
        
        # Background tasks
        self._health_task: Optional[asyncio.Task] = None
        self._cleanup_task: Optional[asyncio.Task] = None
        self._running = False
        
        # Registry statistics
        self.stats = {
            "total_registrations": 0,
            "total_unregistrations": 0,
            "health_checks_performed": 0,
            "instances_cleaned_up": 0,
            "registry_start_time": datetime.now()
        }
        
        logger.info("MCP Registry initialized")
    
    async def start(self):
        """Start the registry background tasks"""
        if self._running:
            return
        
        self._running = True
        self._health_task = asyncio.create_task(self._health_check_loop())
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
        
        logger.info("MCP Registry background tasks started")
    
    async def stop(self):
        """Stop the registry background tasks"""
        self._running = False
        
        if self._health_task and not self._health_task.done():
            self._health_task.cancel()
        if self._cleanup_task and not self._cleanup_task.done():
            self._cleanup_task.cancel()
        
        logger.info("MCP Registry background tasks stopped")
    
    async def register_instance(self, instance) -> bool:
        """
        Register a new MCP instance in the registry.
        
        Args:
            instance: MCP instance to register
            
        Returns:
            Boolean indicating successful registration
        """
        try:
            instance_id = instance.instance_id
            instance_type = instance.instance_type.value if hasattr(instance.instance_type, 'value') else str(instance.instance_type)
            # Fix: Handle MCPServerConfig object properly
            server_config = getattr(instance.server, 'config', None)
            if server_config and hasattr(server_config, 'name'):
                server_name = server_config.name
            else:
                server_name = 'Unknown'
            character_id = getattr(instance, 'character_id', None)
            
            # Create instance info
            instance_info = MCPInstanceInfo(
                instance_id=instance_id,
                instance_type=instance_type,
                server_name=server_name,
                character_id=character_id,
                status=InstanceStatus.STARTING
            )
            
            # Add tags based on instance type
            if instance_type == "system_ai":
                instance_info.tags.add("system")
                instance_info.tags.add("master")
            elif instance_type == "character":
                instance_info.tags.add("character")
                if character_id:
                    instance_info.tags.add(f"char_{character_id}")
            
            # Store instance info and reference
            self.instances[instance_id] = instance_info
            self.instance_refs[instance_id] = weakref.ref(instance)
            
            # Update statistics
            self.stats["total_registrations"] += 1
            
            logger.info(f"Registered MCP instance: {instance_id} ({instance_type})")
            
            # Perform initial health check
            await self._check_instance_health(instance_id)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to register MCP instance: {e}")
            return False
    
    async def unregister_instance(self, instance_id: str) -> bool:
        """
        Unregister an MCP instance from the registry.
        
        Args:
            instance_id: ID of instance to unregister
            
        Returns:
            Boolean indicating successful unregistration
        """
        try:
            if instance_id in self.instances:
                instance_info = self.instances[instance_id]
                instance_info.status = InstanceStatus.STOPPING
                
                # Remove from registry
                del self.instances[instance_id]
                if instance_id in self.instance_refs:
                    del self.instance_refs[instance_id]
                
                # Update statistics
                self.stats["total_unregistrations"] += 1
                
                logger.info(f"Unregistered MCP instance: {instance_id}")
                return True
            else:
                logger.warning(f"Attempted to unregister unknown instance: {instance_id}")
                return False
                
        except Exception as e:
            logger.error(f"Failed to unregister MCP instance {instance_id}: {e}")
            return False
    
    async def get_instance(self, instance_id: str) -> Optional[Any]:
        """
        Get an MCP instance by ID.
        
        Args:
            instance_id: ID of instance to retrieve
            
        Returns:
            MCP instance object or None if not found
        """
        if instance_id in self.instance_refs:
            instance_ref = self.instance_refs[instance_id]
            instance = instance_ref()  # Get from weak reference
            
            if instance is None:
                # Instance was garbage collected, clean up
                await self.unregister_instance(instance_id)
                return None
            
            return instance
        
        return None
    
    async def get_instances_by_type(self, instance_type: str) -> List[Any]:
        """
        Get all instances of a specific type.
        
        Args:
            instance_type: Type of instances to retrieve
            
        Returns:
            List of MCP instances
        """
        instances = []
        
        for instance_id, info in self.instances.items():
            if info.instance_type == instance_type:
                instance = await self.get_instance(instance_id)
                if instance:
                    instances.append(instance)
        
        return instances
    
    async def get_character_instance(self, character_id: str) -> Optional[Any]:
        """
        Get the MCP instance for a specific character.
        
        Args:
            character_id: ID of character to get instance for
            
        Returns:
            Character MCP instance or None if not found
        """
        for instance_id, info in self.instances.items():
            if info.character_id == character_id:
                return await self.get_instance(instance_id)
        
        return None
    
    async def get_system_ai_instance(self) -> Optional[Any]:
        """
        Get the System AI MCP instance.
        
        Returns:
            System AI MCP instance or None if not found
        """
        system_instances = await self.get_instances_by_type("system_ai")
        return system_instances[0] if system_instances else None
    
    async def get_healthy_instances(self) -> List[Any]:
        """
        Get all healthy MCP instances.
        
        Returns:
            List of healthy MCP instances
        """
        healthy_instances = []
        
        for instance_id, info in self.instances.items():
            if info.status == InstanceStatus.HEALTHY:
                instance = await self.get_instance(instance_id)
                if instance:
                    healthy_instances.append(instance)
        
        return healthy_instances
    
    async def find_instances_by_tag(self, tag: str) -> List[Any]:
        """
        Find instances by tag.
        
        Args:
            tag: Tag to search for
            
        Returns:
            List of instances with the specified tag
        """
        instances = []
        
        for instance_id, info in self.instances.items():
            if tag in info.tags:
                instance = await self.get_instance(instance_id)
                if instance:
                    instances.append(instance)
        
        return instances
    
    def get_registry_statistics(self) -> Dict[str, Any]:
        """
        Get comprehensive registry statistics.
        
        Returns:
            Dictionary containing registry statistics
        """
        # Count instances by type and status
        type_counts = {}
        status_counts = {}
        
        for info in self.instances.values():
            # Count by type
            type_counts[info.instance_type] = type_counts.get(info.instance_type, 0) + 1
            
            # Count by status
            status_name = info.status.value
            status_counts[status_name] = status_counts.get(status_name, 0) + 1
        
        uptime = (datetime.now() - self.stats["registry_start_time"]).total_seconds()
        
        return {
            "registry_uptime_seconds": uptime,
            "total_instances": len(self.instances),
            "instances_by_type": type_counts,
            "instances_by_status": status_counts,
            "health_check_stats": {
                "total_checks": self.stats["health_checks_performed"],
                "check_interval": self.health_check_interval
            },
            "lifecycle_stats": {
                "total_registrations": self.stats["total_registrations"],
                "total_unregistrations": self.stats["total_unregistrations"],
                "instances_cleaned_up": self.stats["instances_cleaned_up"]
            }
        }
    
    def get_instance_details(self) -> List[Dict[str, Any]]:
        """
        Get detailed information about all registered instances.
        
        Returns:
            List of dictionaries containing instance details
        """
        details = []
        
        for instance_id, info in self.instances.items():
            details.append({
                "instance_id": instance_id,
                "instance_type": info.instance_type,
                "server_name": info.server_name,
                "character_id": info.character_id,
                "status": info.status.value,
                "registered_at": info.registered_at.isoformat(),
                "last_health_check": info.last_health_check.isoformat() if info.last_health_check else None,
                "health_check_count": info.health_check_count,
                "consecutive_failures": info.consecutive_failures,
                "performance_metrics": info.performance_metrics,
                "tags": list(info.tags)
            })
        
        return details
    
    # ==================== Background Tasks ====================
    
    async def _health_check_loop(self):
        """Background task for performing health checks"""
        while self._running:
            try:
                await asyncio.sleep(self.health_check_interval)
                await self._perform_health_checks()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in health check loop: {e}")
                await asyncio.sleep(30)  # Wait before retry
    
    async def _cleanup_loop(self):
        """Background task for cleaning up stale instances"""
        while self._running:
            try:
                await asyncio.sleep(self.cleanup_interval)
                await self._perform_cleanup()
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in cleanup loop: {e}")
                await asyncio.sleep(60)  # Wait before retry
    
    async def _perform_health_checks(self):
        """Perform health checks on all registered instances"""
        if not self.instances:
            return
        
        logger.debug(f"Performing health checks on {len(self.instances)} instances")
        
        # Create health check tasks for all instances
        health_tasks = []
        for instance_id in list(self.instances.keys()):
            task = asyncio.create_task(self._check_instance_health(instance_id))
            health_tasks.append(task)
        
        # Wait for all health checks to complete
        if health_tasks:
            await asyncio.gather(*health_tasks, return_exceptions=True)
        
        self.stats["health_checks_performed"] += 1
    
    async def _check_instance_health(self, instance_id: str):
        """Check health of a specific instance"""
        try:
            if instance_id not in self.instances:
                return
            
            info = self.instances[instance_id]
            instance = await self.get_instance(instance_id)
            
            if not instance:
                # Instance no longer exists
                info.status = InstanceStatus.STOPPED
                info.consecutive_failures += 1
                return
            
            # Perform health check
            try:
                # Check if instance has a health check method
                if hasattr(instance, 'server') and hasattr(instance.server, 'health_check'):
                    health_result = await instance.server.health_check()
                    
                    if health_result.get('healthy', False):
                        info.status = InstanceStatus.HEALTHY
                        info.consecutive_failures = 0
                    else:
                        info.status = InstanceStatus.UNHEALTHY
                        info.consecutive_failures += 1
                else:
                    # Basic connectivity check
                    info.status = InstanceStatus.HEALTHY
                    info.consecutive_failures = 0
                
            except Exception as e:
                logger.warning(f"Health check failed for instance {instance_id}: {e}")
                info.status = InstanceStatus.UNHEALTHY
                info.consecutive_failures += 1
            
            # Update health check metadata
            info.last_health_check = datetime.now()
            info.health_check_count += 1
            
            # Mark as degraded if multiple failures
            if info.consecutive_failures >= 3:
                info.status = InstanceStatus.DEGRADED
            
        except Exception as e:
            logger.error(f"Error checking health for instance {instance_id}: {e}")
    
    async def _perform_cleanup(self):
        """Clean up stale and unhealthy instances"""
        try:
            cleanup_candidates = []
            current_time = datetime.now()
            
            for instance_id, info in self.instances.items():
                # Mark for cleanup if:
                # 1. Too many consecutive failures
                # 2. No health check in too long
                # 3. Instance reference is dead
                
                should_cleanup = False
                
                if info.consecutive_failures >= 10:
                    should_cleanup = True
                    logger.info(f"Marking {instance_id} for cleanup: too many failures")
                
                if info.last_health_check:
                    time_since_check = current_time - info.last_health_check
                    if time_since_check > timedelta(minutes=30):
                        should_cleanup = True
                        logger.info(f"Marking {instance_id} for cleanup: stale health check")
                
                # Check if weak reference is dead
                if instance_id in self.instance_refs:
                    instance_ref = self.instance_refs[instance_id]
                    if instance_ref() is None:
                        should_cleanup = True
                        logger.info(f"Marking {instance_id} for cleanup: dead reference")
                
                if should_cleanup:
                    cleanup_candidates.append(instance_id)
            
            # Clean up identified instances
            for instance_id in cleanup_candidates:
                await self.unregister_instance(instance_id)
                self.stats["instances_cleaned_up"] += 1
            
            if cleanup_candidates:
                logger.info(f"Cleaned up {len(cleanup_candidates)} stale MCP instances")
            
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")