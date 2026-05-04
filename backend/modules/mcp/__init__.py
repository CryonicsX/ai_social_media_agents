#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP Management Module
=====================

This module provides comprehensive management for Model Context Protocol (MCP) 
integration within the AI Agent system. It handles dynamic instance creation,
lifecycle management, and coordination between System AI and Character MCPs.

Features:
- Dynamic MCP server spawning and management
- Character-specific MCP instance isolation
- System AI coordination and oversight
- MCP client wrappers and communication
- Registry and discovery services
- Security and access control
"""

from .mcp_manager import MCPManager
from .mcp_client import MCPClient
from .mcp_registry import MCPRegistry

__all__ = [
    'MCPManager',
    'MCPClient', 
    'MCPRegistry'
]

__version__ = '1.0.0'