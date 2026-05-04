#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Goals Module for the AI Character Agent System.
Manages dynamic goal setting and tracking independently from behavior configuration.
"""

from .goal_manager import GoalManager, GoalStatus, GoalPriority

__all__ = ['GoalManager', 'GoalStatus', 'GoalPriority']