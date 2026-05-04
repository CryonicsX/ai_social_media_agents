#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Character MCP Package
=====================

This package contains the Character MCP server implementation.
Each character gets its own isolated MCP instance with scoped access
to only their own data and capabilities.

Features:
- Character self-awareness and introspection
- Personal data management and control
- Individual behavior management
- Social media account oversight
- Performance tracking and optimization
- Secure, isolated access to character-specific data
"""

from .server import CharacterMCPServer
from .tools import CharacterMCPTools
from .prompts import CharacterMCPPrompts

__all__ = [
    'CharacterMCPServer',
    'CharacterMCPTools',
    'CharacterMCPPrompts'
]