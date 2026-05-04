#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Authentication Middleware

This module provides JWT-based authentication middleware and dependencies
for the AI Character Agent System. It handles token verification,
user authentication, and role-based access control.
"""

from typing import Optional, Dict, Any
from fastapi import Request, HTTPException, status, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from utils.config import get_config
from utils.logger import get_logger
from utils.auth import SecurityUtils

logger = get_logger(__name__)
config = get_config()

# Security configuration
security = HTTPBearer()

# Public endpoints that don't require authentication
PUBLIC_PATHS = {
    "/", "/health", "/api", "/docs", "/redoc", "/openapi.json",
    "/api/v1/auth/register", "/api/v1/auth/login", "/api/v1/auth/refresh",
    "/favicon.ico"
}


class AuthenticationError(HTTPException):
    """Custom authentication error with standardized format."""
    
    def __init__(self, detail: str = "Authentication failed"):
        super().__init__(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=detail,
            headers={"WWW-Authenticate": "Bearer"}
        )


class AuthorizationError(HTTPException):
    """Custom authorization error for insufficient permissions."""
    
    def __init__(self, detail: str = "Insufficient permissions"):
        super().__init__(
            status_code=status.HTTP_403_FORBIDDEN,
            detail=detail
        )


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security)
) -> Dict[str, Any]:
    """
    FastAPI dependency to get current authenticated user.
    
    Args:
        credentials: HTTP Bearer token credentials
        
    Returns:
        Dictionary containing user information
        
    Raises:
        AuthenticationError: If token is invalid or missing
    """
    try:
        token = credentials.credentials
        payload = SecurityUtils.verify_token_dict(token)
        
        if not payload:
            raise AuthenticationError("Invalid or expired token")
        
        user_data = {
            "user_id": payload.get("sub"),
            "username": payload.get("username", ""),
            "email": payload.get("email", ""),
            "role": payload.get("role", "user")
        }
        
        if not user_data["user_id"]:
            raise AuthenticationError("Invalid token payload")
            
        return user_data
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token verification error: {str(e)}")
        raise AuthenticationError("Authentication failed")


async def get_optional_user(request: Request) -> Optional[Dict[str, Any]]:
    """
    FastAPI dependency to get current user if authenticated, None otherwise.
    
    This dependency is useful for endpoints that work for both authenticated
    and anonymous users, providing different functionality based on auth status.
    
    Args:
        request: FastAPI request object
        
    Returns:
        User data dictionary if authenticated, None otherwise
    """
    try:
        auth_header = request.headers.get("authorization")
        if not auth_header or not auth_header.startswith("Bearer "):
            return None
            
        token = auth_header.split(" ")[1]
        payload = SecurityUtils.verify_token_dict(token)
        
        if not payload:
            return None
        
        return {
            "user_id": payload.get("sub"),
            "username": payload.get("username", ""),
            "email": payload.get("email", ""),
            "role": payload.get("role", "user")
        }
        
    except Exception as e:
        logger.debug(f"Optional auth failed: {e}")
        return None


async def require_admin(
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    FastAPI dependency that requires admin role.
    
    Args:
        current_user: Current authenticated user
        
    Returns:
        User data if user has admin role
        
    Raises:
        AuthorizationError: If user doesn't have admin role
    """
    if current_user.get("role") != "admin":
        raise AuthorizationError("Admin privileges required")
    
    return current_user


async def require_role(
    required_role: str,
    current_user: Dict[str, Any] = Depends(get_current_user)
) -> Dict[str, Any]:
    """
    FastAPI dependency that requires a specific role.
    
    Args:
        required_role: Required user role
        current_user: Current authenticated user
        
    Returns:
        User data if user has required role
        
    Raises:
        AuthorizationError: If user doesn't have required role
    """
    user_role = current_user.get("role", "")
    
    if user_role != required_role:
        raise AuthorizationError(f"Role '{required_role}' required")
    
    return current_user


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Utility function to verify a JWT token programmatically.
    
    Args:
        token: JWT token string
        
    Returns:
        Token payload if valid, None otherwise
    """
    try:
        return SecurityUtils.verify_token_dict(token)
    except Exception as e:
        logger.debug(f"Token verification failed: {e}")
        return None


def extract_token_from_header(auth_header: str) -> Optional[str]:
    """
    Extract JWT token from Authorization header.
    
    Args:
        auth_header: Authorization header value
        
    Returns:
        JWT token if valid format, None otherwise
    """
    if not auth_header or not auth_header.startswith("Bearer "):
        return None
    
    try:
        return auth_header.split(" ")[1]
    except IndexError:
        return None


def is_public_path(path: str) -> bool:
    """
    Check if a path is public (doesn't require authentication).
    
    Args:
        path: Request path to check
        
    Returns:
        True if path is public, False otherwise
    """
    # Direct match
    if path in PUBLIC_PATHS:
        return True
    
    # Check for path prefixes
    public_prefixes = ["/docs", "/redoc", "/api/v1/auth/"]
    return any(path.startswith(prefix) for prefix in public_prefixes)


class UserPermissions:
    """Helper class for checking user permissions."""
    
    @staticmethod
    def can_access_admin_panel(user: Dict[str, Any]) -> bool:
        """Check if user can access admin panel."""
        return user.get("role") == "admin"
    
    @staticmethod
    def can_manage_characters(user: Dict[str, Any]) -> bool:
        """Check if user can manage characters."""
        return user.get("role") in ["admin", "user"]
    
    @staticmethod
    def can_create_characters(user: Dict[str, Any]) -> bool:
        """Check if user can create new characters."""
        return user.get("role") in ["admin", "user"]
    
    @staticmethod
    def can_modify_character(user: Dict[str, Any], character_owner_id: str) -> bool:
        """Check if user can modify a specific character."""
        return (
            user.get("role") == "admin" or 
            user.get("user_id") == character_owner_id
        )