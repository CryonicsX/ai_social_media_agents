#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
User model for the AI Character Agent System.
"""

from datetime import datetime
from typing import Dict, Any, List, Optional
from enum import Enum
import uuid

class UserRole(Enum):
    """User roles with different permission levels."""
    USER = "user"           # Basic user - can create/manage own characters
    PREMIUM = "premium"     # Premium user - increased limits
    ADMIN = "admin"         # Admin user - can manage all users
    SUPER_ADMIN = "super_admin"  # Super admin - full system access

class UserStatus(Enum):
    """User account status."""
    ACTIVE = "active"
    SUSPENDED = "suspended"
    BANNED = "banned"
    PENDING = "pending"

class User:
    """User model for authentication and authorization."""
    
    def __init__(
        self,
        user_id: str = None,
        email: str = None,
        username: str = None,
        password_hash: str = None,
        role: UserRole = UserRole.USER,
        status: UserStatus = UserStatus.ACTIVE,
        profile: Dict[str, Any] = None,
        settings: Dict[str, Any] = None,
        limits: Dict[str, int] = None,
        created_at: datetime = None,
        updated_at: datetime = None,
        last_login: datetime = None,
        verification_token: str = None,
        reset_token: str = None,
        reset_token_expires: datetime = None,
        wallet_address: Optional[str] = None,
        chain_type: Optional[str] = None
    ) -> None:
        self.id = user_id or str(uuid.uuid4())
        self.email = email.lower() if email else None
        self.username = username
        self.password_hash = password_hash
        self.role = role if isinstance(role, UserRole) else UserRole(role)
        self.status = status if isinstance(status, UserStatus) else UserStatus(status)
        self.profile = profile or {}
        self.settings = settings or self._default_settings()
        self.limits = limits or self._default_limits()
        self.created_at = created_at or datetime.now()
        self.updated_at = updated_at or datetime.now()
        self.last_login = last_login
        self.verification_token = verification_token
        self.reset_token = reset_token
        self.reset_token_expires = reset_token_expires
        self.wallet_address = wallet_address
        self.chain_type = chain_type

        
        # Security tracking
        self.failed_login_attempts = 0
        self.locked_until = None
        self.login_history = []
        
    def _default_settings(self) -> Dict[str, Any]:
        """Default user settings."""
        return {
            "notifications": {
                "email": True,
                "push": True,
                "character_updates": True,
                "system_updates": False
            },
            "privacy": {
                "public_profile": False,
                "public_characters": False,
                "analytics": True
            },
            "preferences": {
                "theme": "dark",
                "language": "en",
                "timezone": "UTC"
            }
        }
    
    def _default_limits(self) -> Dict[str, int]:
        """Default user limits based on role."""
        if self.role == UserRole.PREMIUM:
            return {
                "max_characters": 50,
                "max_conversations_per_day": 1000,
                "max_social_posts_per_day": 500,
                "max_api_calls_per_hour": 1000
            }
        elif self.role in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            return {
                "max_characters": -1,  # Unlimited
                "max_conversations_per_day": -1,
                "max_social_posts_per_day": -1,
                "max_api_calls_per_hour": -1
            }
        else:  # Basic user
            return {
                "max_characters": 5,
                "max_conversations_per_day": 100,
                "max_social_posts_per_day": 50,
                "max_api_calls_per_hour": 100
            }
    
    def has_permission(self, permission: str) -> bool:
        """Check if user has specific permission."""
        permissions = {
            UserRole.USER: [
                "create_character", "manage_own_characters", "use_api", "view_own_data"
            ],
            UserRole.PREMIUM: [
                "create_character", "manage_own_characters", "use_api", "view_own_data",
                "advanced_features", "priority_support", "increased_limits"
            ],
            UserRole.ADMIN: [
                "create_character", "manage_own_characters", "use_api", "view_own_data",
                "manage_users", "view_analytics", "moderate_content", "access_admin_panel"
            ],
            UserRole.SUPER_ADMIN: [
                "*"  # All permissions
            ]
        }
        
        user_permissions = permissions.get(self.role, [])
        return "*" in user_permissions or permission in user_permissions
    
    def is_within_limits(self, resource: str, current_usage: int) -> bool:
        """Check if user is within usage limits."""
        if self.role in [UserRole.ADMIN, UserRole.SUPER_ADMIN]:
            return True  # No limits for admins
            
        limit = self.limits.get(resource, 0)
        if limit == -1:  # Unlimited
            return True
            
        return current_usage < limit
    
    def is_account_locked(self) -> bool:
        """Check if account is locked due to failed login attempts."""
        if self.locked_until and self.locked_until > datetime.now():
            return True
        return False
    
    def to_dict(self, include_sensitive: bool = False) -> Dict[str, Any]:
        """Convert user to dictionary."""
        data = {
            "_id": self.id,
            "email": self.email,
            "username": self.username,
            "role": self.role.value,
            "status": self.status.value,
            "profile": self.profile,
            "settings": self.settings,
            "limits": self.limits,
            "created_at": self.created_at,
            "updated_at": self.updated_at,
            "last_login": self.last_login,
            "failed_login_attempts": self.failed_login_attempts,
            "locked_until": self.locked_until
        }
        
        # Wallet alanlarını sadece dolu ise ekle
        if hasattr(self, 'wallet_address') and self.wallet_address:
            data["wallet_address"] = self.wallet_address
        if hasattr(self, 'chain_type') and self.chain_type:
            data["chain_type"] = self.chain_type
        
        if include_sensitive:
            data.update({
                "password_hash": self.password_hash,
                "verification_token": self.verification_token,
                "reset_token": self.reset_token,
                "reset_token_expires": self.reset_token_expires,
                "login_history": self.login_history
            })
            
        return data
    
    def to_public_dict(self) -> Dict[str, Any]:
        """Convert user to public dictionary (safe for API responses)."""
        return {
            "id": self.id,
            "username": self.username,
            "role": self.role.value,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "profile": {
                "display_name": self.profile.get("display_name"),
                "avatar": self.profile.get("avatar"),
                "bio": self.profile.get("bio")
            } if self.profile.get("public", False) else {}
        }
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'User':
        """Create user from dictionary."""
        return cls(
            user_id=data.get("_id"),
            email=data.get("email"),
            username=data.get("username"),
            password_hash=data.get("password_hash"),
            role=UserRole(data.get("role", "user")),
            status=UserStatus(data.get("status", "active")),
            profile=data.get("profile", {}),
            settings=data.get("settings", {}),
            limits=data.get("limits", {}),
            created_at=data.get("created_at"),
            updated_at=data.get("updated_at"),
            last_login=data.get("last_login"),
            verification_token=data.get("verification_token"),
            reset_token=data.get("reset_token"),
            reset_token_expires=data.get("reset_token_expires"),
            wallet_address=data.get("wallet_address"),
            chain_type=data.get("chain_type")
        )