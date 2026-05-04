#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
User Manager for handling user operations.
"""

from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Tuple
from modules.user.user import User, UserRole, UserStatus
from utils.auth import SecurityUtils, AuthenticationError
from utils.logger import get_logger
from pymongo.errors import DuplicateKeyError
import uuid
logger = get_logger(__name__)

class UserManagerError(Exception):
    """Base exception for User Manager errors."""
    pass

class UserManagerInitError(UserManagerError):
    """User Manager initialization error."""
    pass

class UserManager:
    """Manages user operations and authentication."""
    
    def __init__(self, db_client):
        try:

                    
            self.db = db_client
            
            # Initialize security utils
            try:
                self.security = SecurityUtils()
            except Exception as e:
                raise UserManagerInitError(f"Failed to initialize security utils: {str(e)}")
            
            # Test database connection
            try:
                # Simple test to ensure db is working
                # This is async so we can't test it here, but we can at least check if db is provided
                if not hasattr(db_client, 'users'):
                    raise UserManagerInitError("Invalid database client - missing 'users' collection")
            except Exception as e:
                raise UserManagerInitError(f"Database connection test failed: {str(e)}")
            
            logger.info("User Manager successfully initialized")
            
        except UserManagerInitError as e:
            logger.error(f"User Manager initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"User Manager initialization failed: {str(e)}")
            raise UserManagerInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def create_user(
        self,
        email: str,
        username: str,
        password: str,
        role: UserRole = UserRole.USER
    ) -> Tuple[bool, str, Optional[User]]:
        """
        Create a new user account.
        
        Returns:
            Tuple of (success, message, user)
        """
        try:
            # Validate input
            email = email.lower().strip()
            username = username.strip()
            
            is_valid_email, email_result = self.security.validate_email_format(email)
            if not is_valid_email:
                return False, email_result, None
            
            is_valid, password_issues = self.security.validate_password_strength(password)
            if not is_valid:
                return False, password_issues[0] if password_issues else "Password validation failed", None
            
            if len(username) < 3 or len(username) > 30:
                return False, "Username must be between 3-30 characters", None
            
            # Check if user already exists
            existing_user = await self.get_user_by_email(email)
            if existing_user:
                return False, "User with this email already exists", None
            
            existing_username = await self.get_user_by_username(username)
            if existing_username:
                return False, "Username already taken", None
            
            # Create user (wallet alanları olmadan)
            password_hash = self.security.hash_password(password)
            
            user = User(
                email=email,
                username=username,
                password_hash=password_hash,
                role=role,
                status=UserStatus.ACTIVE,
                chain_type="ethereum",
                wallet_address=str(uuid.uuid4()),
                verification_token=self.security.generate_secure_token()
            )
            
            # Save to database
            await self.db.users.insert_one(user.to_dict(include_sensitive=True))
            
            logger.info("User created successfully", user_id=user.id)
            return True, "User created successfully", user
            
        except DuplicateKeyError as e:
            import traceback
            traceback.print_exc()
            logger.error(f"Duplicate key error: {e}")
            return False, "User already exists", None
        except Exception as e:
            logger.error(f"Error creating user: {e}")
            return False, "Failed to create user", None
    
    async def authenticate_user(
        self,
        email: str,
        password: str,
        ip_address: str = None
    ) -> Tuple[bool, str, Optional[User]]:
        """
        Authenticate user with email and password.
        
        Returns:
            Tuple of (success, message, user)
        """
        try:
            email = email.lower().strip()
            
            # Get user
            user = await self.get_user_by_email(email)
            if not user:
                return False, "Invalid email or password", None
            
            # Check if account is locked
            if user.is_account_locked():
                return False, "Account is temporarily locked due to failed login attempts", None
            
            # Check account status
            if user.status != UserStatus.ACTIVE:
                return False, f"Account is {user.status.value}", None
            
            # Verify password
            if not self.security.verify_password(password, user.password_hash):
                # Increment failed attempts
                await self._handle_failed_login(user.id)
                return False, "Invalid email or password", None
            
            # Successful login
            await self._handle_successful_login(user.id, ip_address)
            
            logger.info("User authenticated successfully", user_id=user.id)
            return True, "Authentication successful", user
            
        except Exception as e:
            logger.error(f"Error authenticating user: {e}")
            return False, "Authentication failed", None
    
    async def get_user_by_id(self, user_id: str) -> Optional[User]:
        """Get user by ID."""
        try:
            user_data = await self.db.users.find_one({"_id": user_id})
            if user_data:
                return User.from_dict(user_data)
            return None
        except Exception as e:
            logger.error(f"Error getting user by ID: {e}")
            return None
    
    async def get_user_by_email(self, email: str) -> Optional[User]:
        """Get user by email."""
        try:
            user_data = await self.db.users.find_one({"email": email.lower()})
            if user_data:
                return User.from_dict(user_data)
            return None
        except Exception as e:
            logger.error(f"Error getting user by email: {e}")
            return None
    
    async def get_user_by_username(self, username: str) -> Optional[User]:
        """Get user by username."""
        try:
            user_data = await self.db.users.find_one({"username": username})
            if user_data:
                return User.from_dict(user_data)
            return None
        except Exception as e:
            logger.error(f"Error getting user by username: {e}")
            return None
    
    async def update_user(self, user: User) -> bool:
        """Update user in database."""
        try:
            user.updated_at = datetime.now()
            result = await self.db.users.update_one(
                {"_id": user.id},
                {"$set": user.to_dict(include_sensitive=True)}
            )
            
            success = result.modified_count > 0
            if success:
                logger.info("User updated successfully", user_id=user.id)
            
            return success
        except Exception as e:
            logger.error(f"Error updating user: {e}")
            return False
    
    async def change_password(
        self,
        user_id: str,
        current_password: str,
        new_password: str
    ) -> Tuple[bool, str]:
        """Change user password."""
        try:
            user = await self.get_user_by_id(user_id)
            if not user:
                return False, "User not found"
            
            # Verify current password
            if not self.security.verify_password(current_password, user.password_hash):
                return False, "Current password is incorrect"
            
            # Validate new password
            is_valid, password_issues = self.security.validate_password_strength(new_password)
            if not is_valid:
                return False, password_issues[0] if password_issues else "Password validation failed"
            
            # Update password
            user.password_hash = self.security.hash_password(new_password)
            await self.update_user(user)
            
            logger.info("Password changed successfully", user_id=user_id)
            return True, "Password changed successfully"
            
        except Exception as e:
            logger.error(f"Error changing password: {e}")
            return False, "Failed to change password"
    
    async def get_user_usage_stats(self, user_id: str) -> Dict[str, int]:
        """Get user's current usage statistics."""
        try:
            # Get character count
            character_count = await self.db.characters.count_documents({"owner_id": user_id})
            
            # Get today's conversation count
            today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
            conversation_count = await self.db.conversations.count_documents({
                "user_id": user_id,
                "started_at": {"$gte": today}
            })
            
            # Get today's social posts count
            post_count = await self.db.social_posts.count_documents({
                "character_id": {"$in": await self._get_user_character_ids(user_id)},
                "created_at": {"$gte": today}
            })
            
            return {
                "characters": character_count,
                "conversations_today": conversation_count,
                "social_posts_today": post_count
            }
            
        except Exception as e:
            logger.error(f"Error getting user usage stats: {e}")
            return {}
    
    async def _get_user_character_ids(self, user_id: str) -> List[str]:
        """Get list of character IDs owned by user."""
        try:
            characters = await self.db.characters.find(
                {"owner_id": user_id}, 
                {"_id": 1}
            ).to_list(length=None)
            return [char["_id"] for char in characters]
        except Exception as e:
            logger.error(f"Error getting user character IDs: {e}")
            return []
    
    async def _handle_failed_login(self, user_id: str):
        """Handle failed login attempt."""
        try:
            user = await self.get_user_by_id(user_id)
            if user:
                user.failed_login_attempts += 1
                
                # Lock account after max attempts
                if user.failed_login_attempts >= 5:  # MAX_LOGIN_ATTEMPTS
                    user.locked_until = datetime.now() + timedelta(minutes=30)  # LOCKOUT_DURATION_MINUTES
                    logger.warning("Account locked due to failed login attempts", user_id=user_id)
                
                await self.update_user(user)
        except Exception as e:
            logger.error(f"Error handling failed login: {e}")
    
    async def _handle_successful_login(self, user_id: str, ip_address: str = None):
        """Handle successful login."""
        try:
            user = await self.get_user_by_id(user_id)
            if user:
                user.last_login = datetime.now()
                user.failed_login_attempts = 0  # Reset failed attempts
                user.locked_until = None  # Unlock account
                
                # Add to login history (keep last 10)
                login_entry = {
                    "timestamp": datetime.now(),
                    "ip_address": ip_address
                }
                user.login_history.append(login_entry)
                user.login_history = user.login_history[-10:]  # Keep last 10
                
                await self.update_user(user)
        except Exception as e:
            logger.error(f"Error handling successful login: {e}") 

    async def health_check(self) -> bool:
        """Health check for user manager."""
        try:
            # Test database connection by counting users
            await self.db.users.count_documents({}, limit=1)
            return True
        except Exception as e:
            logger.error(f"User manager health check failed: {e}")
            raise Exception(f"User manager health check failed: {e}") 