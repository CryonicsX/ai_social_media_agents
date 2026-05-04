#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Authentication API endpoints.
"""

from fastapi import APIRouter, Request, HTTPException, status
from pydantic import BaseModel, EmailStr, Field
from typing import Dict, Any, Optional
from utils.auth import SecurityUtils, AuthenticationError
from utils.logger import get_logger
from modules.user.user import UserRole

logger = get_logger(__name__)
router = APIRouter(prefix="/auth", tags=["Authentication"])

class RegisterRequest(BaseModel):
    """Data required for user registration process"""
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=30)
    password: str = Field(..., min_length=8)
    
class LoginRequest(BaseModel):
    """Data required for user login process"""
    email: EmailStr
    password: str
    
class RefreshTokenRequest(BaseModel):
    """Data required for token refresh operation"""
    refresh_token: str
    
class ChangePasswordRequest(BaseModel):
    """Data required for password change operation"""
    current_password: str
    new_password: str = Field(..., min_length=8)

class AuthResponse(BaseModel):
    """Standard response format for authentication operations"""
    success: bool
    message: str
    user: Optional[Dict[str, Any]] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    expires_in: Optional[int] = None

@router.post("/register", response_model=AuthResponse)
async def register(request: RegisterRequest, req: Request) -> AuthResponse:
    """
    Creates a new user account.
    
    Args:
        request: User registration data containing email, username, and password
        req: FastAPI request object for accessing application context
        
    Returns:
        AuthResponse: Registration result with user data and authentication tokens
        
    Raises:
        HTTPException: When registration fails (400 for validation errors, 500 for server errors)
    """
    try:
        user_manager = req.app.user_manager
        security = SecurityUtils()
        
        success, message, user = await user_manager.create_user(
            email=request.email,
            username=request.username,
            password=request.password,
            role=UserRole.USER
        )
        
        if not success:
            logger.warning(f"Registration failed: {message}")
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )
        
        access_token = security.create_access_token(user.id, user.role.value)
        refresh_token = security.create_refresh_token(user.id)
        
        logger.info("User registered successfully", user_id=user.id)
        
        user_dict = user.to_public_dict()
        user_dict["email"] = user.email
        
        return AuthResponse(
            success=True,
            message="User registered successfully",
            user=user_dict,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=24 * 3600
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Registration error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Registration failed"
        )

@router.post("/login", response_model=AuthResponse)
async def login(request: LoginRequest, req: Request) -> AuthResponse:
    """
    Authenticates user with email and password.
    
    Args:
        request: Login credentials containing email and password
        req: FastAPI request object for accessing application context and client info
        
    Returns:
        AuthResponse: Login result with user data and authentication tokens
        
    Raises:
        HTTPException: When authentication fails (401 for invalid credentials, 500 for server errors)
    """
    try:
        user_manager = req.app.user_manager
        security = SecurityUtils()
        
        client_ip = req.client.host if req.client else "unknown"
        
        success, message, user = await user_manager.authenticate_user(
            email=request.email,
            password=request.password,
            ip_address=client_ip
        )
        
        if not success:
            logger.warning(f"Login failed for {request.email}: {message}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=message
            )
        
        access_token = security.create_access_token(user.id, user.role.value)
        refresh_token = security.create_refresh_token(user.id)
        
        logger.info("User logged in successfully", user_id=user.id)
        
        user_dict = user.to_public_dict()
        user_dict["email"] = user.email
        
        return AuthResponse(
            success=True,
            message="Login successful",
            user=user_dict,
            access_token=access_token,
            refresh_token=refresh_token,
            expires_in=24 * 3600
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Login failed"
        )

@router.post("/refresh", response_model=AuthResponse)
async def refresh_token(request: RefreshTokenRequest, req: Request) -> AuthResponse:
    """
    Refreshes access token using a valid refresh token.
    
    Args:
        request: Refresh token data containing the current refresh token
        req: FastAPI request object for accessing application context
        
    Returns:
        AuthResponse: New access token with expiry information
        
    Raises:
        HTTPException: When token is invalid (401) or user is inactive (403) or server error (500)
    """
    try:
        user_manager = req.app.user_manager
        security = SecurityUtils()
        
        try:
            payload = security.verify_token(request.refresh_token)
        except AuthenticationError as e:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=str(e)
            )
        
        if payload.get("type") != "refresh":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token type"
            )
        
        user_id = payload.get("sub")
        user = await user_manager.get_user_by_id(user_id)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="User not found"
            )
        
        if user.status.value != "active":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Account is {user.status.value}"
            )
        
        access_token = security.create_access_token(user.id, user.role.value)
        
        logger.info("Token refreshed successfully", user_id=user.id)
        
        return AuthResponse(
            success=True,
            message="Token refreshed successfully",
            access_token=access_token,
            expires_in=24 * 3600
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Token refresh error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Token refresh failed"
        )

@router.get("/me")
async def get_current_user(req: Request) -> Dict[str, Any]:
    """
    Retrieves current authenticated user's information and usage statistics.
    
    Args:
        req: FastAPI request object containing authenticated user in state
        
    Returns:
        Dict containing user profile, usage statistics, limits, and permissions
        
    Raises:
        HTTPException: When user information cannot be retrieved (500)
    """
    try:
        user = req.state.user
        user_manager = req.app.user_manager
        
        usage_stats = await user_manager.get_user_usage_stats(user.id)
        
        return {
            "user": user.to_public_dict(),
            "usage": usage_stats,
            "limits": user.limits,
            "permissions": {
                "create_character": user.has_permission("create_character"),
                "manage_own_characters": user.has_permission("manage_own_characters"),
                "advanced_features": user.has_permission("advanced_features"),
                "admin_access": user.has_permission("access_admin_panel")
            }
        }
        
    except Exception as e:
        logger.error(f"Get current user error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to get user information"
        )

@router.post("/change-password")
async def change_password(request: ChangePasswordRequest, req: Request) -> Dict[str, Any]:
    """
    Changes the authenticated user's password.
    
    Args:
        request: Password change data containing current and new passwords
        req: FastAPI request object containing authenticated user in state
        
    Returns:
        Dict containing success status and confirmation message
        
    Raises:
        HTTPException: When current password is incorrect (400) or server error (500)
    """
    try:
        user = req.state.user
        user_manager = req.app.user_manager
        
        success, message = await user_manager.change_password(
            user_id=user.id,
            current_password=request.current_password,
            new_password=request.new_password
        )
        
        if not success:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message
            )
        
        logger.info("Password changed successfully", user_id=user.id)
        
        return {
            "success": True,
            "message": message
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Change password error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Failed to change password"
        )

@router.post("/logout")
async def logout(req: Request) -> Dict[str, Any]:
    """
    Logs out the current user (client should discard tokens).
    
    Note: This is a client-side logout as JWT tokens are stateless.
    The client should discard both access and refresh tokens.
    
    Args:
        req: FastAPI request object containing authenticated user in state
        
    Returns:
        Dict containing success confirmation message
        
    Raises:
        HTTPException: When logout process fails (500)
    """
    try:
        user = req.state.user
        logger.info("User logged out", user_id=user.id)
        
        return {
            "success": True,
            "message": "Logged out successfully"
        }
        
    except Exception as e:
        logger.error(f"Logout error: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Logout failed"
        )