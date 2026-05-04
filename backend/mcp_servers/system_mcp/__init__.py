#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
System AI MCP Package
=====================

This package contains the System AI MCP server implementation.
The System AI has global access to all characters, behaviors, and system metrics.

Features:
- Character management and coordination
- Behavior orchestration across all characters
- System monitoring and analytics
- Global decision making and optimization
"""

from .server import SystemMCPServer
from .tools import SystemMCPTools
from .prompts import SystemMCPPrompts

__all__ = [
    'SystemMCPServer',
    'SystemMCPTools', 
    'SystemMCPPrompts'
]