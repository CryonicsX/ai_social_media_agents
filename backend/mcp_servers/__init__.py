#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
MCP Servers Package
===================

This package contains all Model Context Protocol (MCP) server implementations
for the AI Agent system. It includes:

- System AI MCP: Global system management and coordination
- Character MCPs: Individual character self-awareness and management
- Base classes and utilities for MCP server creation

The MCP architecture enables AI agents to have real-time access to their own
data and system state, creating truly self-aware autonomous agents.
"""

from .base_server import BaseMCPServer
from .system_mcp.server import SystemMCPServer
from .character_mcp.server import CharacterMCPServer

__all__ = [
    'BaseMCPServer',
    'SystemMCPServer', 
    'CharacterMCPServer'
]

__version__ = '1.0.0'