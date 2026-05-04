#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Twitter Platform Adapter for the AI Character Agent System.
Provides integration with Twitter/X for character social media presence.
"""

import logging
import asyncio
import time
import re
import json
from datetime import datetime
from typing import List, Dict, Any, Optional, Union

# Import the Twitter client from platforms directory
from platforms.twitter.client.client import Client
from platforms.twitter.errors import TwitterException
from utils.character_lookup import find_character_flexible

logger = logging.getLogger(__name__)

class TwitterAdapter:
    """
    Adapter for Twitter/X platform integration.
    Handles authentication, posting tweets, and monitoring interactions.
    """
    
    def __init__(self, db_client):
        """
        Initialize the Twitter adapter.
        Args:
            db_client: MongoDB client to access the database
        """
        self.clients = {}  # Store authenticated clients by character_id
        self.db = db_client  # Store the database client
        self.auth_failures = {}  # character_id -> {last_failure_time, failure_count} mapping
        self.auth_retry_limit = 3  # Maximum number of consecutive failures
        self.auth_retry_cooldown = 3600  # Cooldown time in seconds (1 hour)
    
    async def _update_character_flexible(self, character_id: str, update_data: dict, character_data: dict = None):
        """
        Update character using flexible character lookup.
        
        Args:
            character_id: Character ID
            update_data: Data to update
            character_data: Optional character data (to avoid extra lookup)
        """
        try:
            if character_data is None:
                character_data = await find_character_flexible(self.db, character_id)
            
            if character_data:
                # Use character_id if available, otherwise use _id
                character_query = {"character_id": str(character_id)} if "character_id" in character_data else {"_id": character_id}
                await self.db.characters.update_one(character_query, update_data)
            else:
                logger.warning(f"Character not found for update: {character_id}")
        except Exception as e:
            logger.error(f"Error updating character {character_id}: {e}")


    def check_connection_required(func):
        """
        Decorator that automatically checks Twitter connection.
        Can be used for all methods that call Twitter API.
        """
        async def wrapper(self, character_id, *args, **kwargs):
            # 1. Check if client exists
            if character_id not in self.clients:
                # Get character data from database
                character_data = await find_character_flexible(self.db, character_id)
                if not character_data:
                    return {"success": False, "error": "Character not found"}
                    
                twitter_account = character_data.get("social_accounts", {}).get("twitter", {})

                
                # Check if credentials exist
                if not twitter_account or not twitter_account.get("cookies"):
                    return {"success": False, "error": "Character has no Twitter credentials"}
                    
                # Check authentication history
                now = time.time()
                failure_info = self.auth_failures.get(character_id, {})
                failure_count = failure_info.get("failure_count", 0)
                last_failure = failure_info.get("last_failure_time", 0)
                
                # If too many attempts have been made and cooldown period has not passed, bypass
                if failure_count >= self.auth_retry_limit and (now - last_failure) < self.auth_retry_cooldown:
                    cooldown_minutes = int((self.auth_retry_cooldown - (now - last_failure)) / 60)
                    return {
                        "success": False, 
                        "error": f"Authentication failed multiple times. Retry in {cooldown_minutes} minutes",
                        "auth_error": True,
                        "retry_after": cooldown_minutes
                    }
                
                # Try to reconnect
                try:
                    auth_result = await self.authenticate(
                        character_id=character_id,
                        cookies=twitter_account["cookies"], # type: ignore
                        language=twitter_account.get("language", "en"),
                        proxy=twitter_account.get("proxy"), # type: ignore
                        captcha_solver=twitter_account.get("captcha_solver") # type: ignore 
                    )
                    
                    if auth_result["success"]: # type: ignore
                        logger.debug(f"Reconnected to Twitter for character {character_id}")
                        # Remove from auth_failures if successful connection
                        if character_id in self.auth_failures: # type: ignore
                            del self.auth_failures[character_id] # type: ignore
                    else:
                        # Authentication error - update failure count
                        self.auth_failures[character_id] = { # type: ignore
                            "failure_count": failure_count + 1,
                            "last_failure_time": now,
                            "error": auth_result.get("error", "Unknown authentication error")
                        }
                        
                        # Update database with auth_error information
                        await self._update_character_flexible(
                            character_id, 
                            {"$set": {
                                "social_accounts.twitter.is_active": False,
                                "social_accounts.twitter.auth_error": True,
                                "social_accounts.twitter.last_error": auth_result.get("error"),
                                "social_accounts.twitter.last_error_time": datetime.now()
                            }},
                            character_data
                        )
                        
                        return auth_result
                except Exception as e:
                    logger.error(f"Error reconnecting to Twitter: {e}")
                    
                    # Update database with error information
                    await self._update_character_flexible(
                        character_id,
                        {"$set": {
                            "social_accounts.twitter.is_active": False,
                            "social_accounts.twitter.auth_error": True,
                            "social_accounts.twitter.last_error": str(e),
                            "social_accounts.twitter.last_error_time": datetime.now()
                        }},
                        character_data
                    )
                    
                    # Update failure count
                    self.auth_failures[character_id] = { # type: ignore
                        "failure_count": failure_count + 1,
                        "last_failure_time": now,
                        "error": str(e)
                    }
                    
                    return {
                        "success": False,
                        "error": f"Authentication error: {str(e)}",
                        "auth_error": True
                    }
            
            # 2. Client exists, check if session is active
            try:
                client = self.clients[character_id] # type: ignore
                if not await client.is_logged_in():
                    # Session expired, remove client and try to reconnect
                    del self.clients[character_id] # type: ignore
                    
                    # Call ourselves recursively to start the reconnection process
                    return await wrapper(self, character_id, *args, **kwargs)
            except Exception as e:
                # In case of error, remove client
                if character_id in self.clients: # type: ignore
                    del self.clients[character_id] # type: ignore
                    
                logger.error(f"Error checking Twitter connection: {e}")
                
                # Call ourselves recursively to start the reconnection process
                return await wrapper(self, character_id, *args, **kwargs)
            
            # 3. Connection is valid, call the actual function
            try:
                return await func(self, character_id, *args, **kwargs)
            except Exception as e:
                logger.error(f"Error in Twitter operation {func.__name__}: {e}")
                
                # If an error occurs in the API call, check the client and clean it if necessary
                if 'authorization' in str(e).lower() or 'token' in str(e).lower() or 'cookie' in str(e).lower():
                    if character_id in self.clients: # type: ignore
                        del self.clients[character_id] # type: ignore
                    
                    # Update database with is_active=false
                    await self._update_character_flexible(
                        character_id,
                        {"$set": {"social_accounts.twitter.is_active": False}}
                    )
                
                return {
                    "success": False,
                    "error": f"Twitter operation failed: {str(e)}"
                }
        
        return wrapper
    
    async def initialize_connections(self):
        """
        Load existing Twitter connections from database and populate clients dictionary.
        Reestablish connections using Authenticate method.
        """
        try:
            # Get all characters with Twitter connection from database
            characters = await self.db.characters.find(
                {"social_accounts.twitter": {"$exists": True}}
            ).to_list(length=None)
            

            connected_count = 0
            
            for character in characters:
                character_id = character["_id"] # type: ignore
                twitter_account = character["social_accounts"]["twitter"] # type: ignore
                
                # If account is active and all required credentials are present
                if twitter_account.get("cookies"):
                    # Check for auth error
                    auth_error = twitter_account.get("auth_error", False)
                    
                    # If auth error exists and last error time is within 1 hour, skip
                    if auth_error and twitter_account.get("last_error_time"):
                        last_error_time = twitter_account["last_error_time"]
                        if isinstance(last_error_time, str):
                            last_error_time = datetime.fromisoformat(last_error_time.replace("Z", "+00:00"))
                        
                        # If time since error is less than 1 hour, skip
                        time_since_error = (datetime.now() - last_error_time).total_seconds()
                        if time_since_error < 3600:  # 1 hour (in seconds)
                            logger.debug(f"Skipping Twitter connection for character {character_id} due to recent auth error")
                            continue
                    
                    try:
                        # Reconnect
                        auth_result = await self.authenticate(
                            character_id=character_id,
                            cookies=twitter_account["cookies"],
                            language=twitter_account.get("language", "en"),
                            proxy=twitter_account.get("proxy"),
                            captcha_solver=twitter_account.get("captcha_solver")
                        )
                        
                        if auth_result["success"]:
                            connected_count += 1
                            logger.debug(f"Restored Twitter connection for character {character_id}")
                        else:
                            logger.warning(f"Failed to restore Twitter connection for character {character_id}: {auth_result.get('error')}")
                        
                    except Exception as e:
                        logger.error(f"Error reconnecting Twitter for character {character_id}: {e}")
            
            logger.debug(f"Successfully loaded {connected_count}/{len(characters)} Twitter connections")
            
        except Exception as e:
            logger.error(f"Error initializing Twitter connections: {e}")

    async def authenticate(self, character_id: str, cookies: List[Dict[str, Any]], language: str = "en", proxy: str = None, captcha_solver: str = None) -> Dict[str, Any]:
        """
        Authenticate with Twitter/X platform using cookies.
        
        Args:
            character_id: Character ID to associate with this authentication
            cookies: List of Twitter/X cookies
            language: Language for the Twitter client
            proxy: Proxy for the Twitter client
            captcha_solver: Captcha solver for the Twitter client
            
        Returns:
            Authentication result with success status and user information
        """
        max_retries = 5
        retry_count = 0
        retry_delay = 5  # seconds
        
        while True:
            try:
                # Create Twitter client instance
                client = Client(
                    language=language,
                    proxy=proxy,
                    captcha_solver=captcha_solver
                )
                
                # Attempt login
                client.load_cookies(cookies)
                
                # Get user profile information
                try:
                    user_profile = await client.user()
                except Exception as profile_error:
                    error_str = str(profile_error)
                    # Check for the specific error code 34
                    if '"code":34' in error_str and "that page does not exist" in error_str:
                        if retry_count < max_retries:
                            retry_count += 1
                            logger.warning(f"Twitter authentication encountered 'page does not exist' error. Retrying ({retry_count}/{max_retries}) in {retry_delay} seconds...")
                            await asyncio.sleep(retry_delay)
                            continue
                    # If we've exhausted retries or it's a different error, propagate it
                    raise

                if user_profile:
                    # Update character data with Twitter account information
                    update_data = {
                        "social_accounts.twitter": {
                            "platform": "twitter",
                            "is_active": True,
                            "connected_at": datetime.now(),
                            "username": user_profile.screen_name,
                            "user_id": str(user_profile.id),
                            "display_name": user_profile.name,
                            "profile_image_url": user_profile.profile_image_url,
                            "bio": user_profile.description,
                            "location": user_profile.location,
                            "url": user_profile.url,
                            "created_at": user_profile.created_at,
                            "verified": user_profile.verified,
                            "followers_count": user_profile.followers_count,
                            "following_count": user_profile.following_count,
                            "profile_banner_url": user_profile.profile_banner_url,
                            "is_active": True,
                            "cookies": cookies,
                            "language": language,
                            "proxy": proxy,
                            "captcha_solver": captcha_solver,
                            "auth_error": False,
                            "last_error": None
                        }
                    }

                    # Update character data in database
                    await self._update_character_flexible(
                        character_id,
                        {"$set": update_data}
                    )

                    # Store client instance for later use
                    self.clients[character_id] = client

                    logger.debug(f"Twitter authentication successful for character {character_id}: @{user_profile.screen_name}")
                    
                    return {
                        "success": True,
                        "cookies": cookies,
                        "language": language,
                        "proxy": proxy,
                        "captcha_solver": captcha_solver,
                        "user_id": user_profile.id,
                        "username": user_profile.screen_name,
                        "display_name": user_profile.name,
                        "bio": user_profile.description,
                        "location": user_profile.location,
                        "url": user_profile.url,
                        "created_at": user_profile.created_at,
                        "verified": user_profile.verified,
                        "profile_image_url": user_profile.profile_image_url,
                        "followers_count": user_profile.followers_count,
                        "following_count": user_profile.following_count,
                        "profile_banner_url": user_profile.profile_banner_url,
                    }
                
                else:
                    # If login fails, update is_active=false in database
                    await self._update_character_flexible(
                        character_id,
                        {"$set": {
                            "social_accounts.twitter.is_active": False,
                            "social_accounts.twitter.auth_error": True,
                            "social_accounts.twitter.last_error": "Login verification failed",
                            "social_accounts.twitter.last_error_time": datetime.now()
                        }}
                    )
                    return {
                        "success": False,
                        "error": "Login verification failed"
                    }
                
            except Exception as e:
                error_str = str(e)
                # Check if it's the page not found error and we haven't exceeded retries
                if '"code":34' in error_str and "that page does not exist" in error_str and retry_count < max_retries:
                    retry_count += 1
                    logger.warning(f"Twitter authentication encountered 'page does not exist' error. Retrying ({retry_count}/{max_retries}) in {retry_delay} seconds...")
                    await asyncio.sleep(retry_delay)
                    continue
                
                logger.error(f"Twitter authentication failed for character {character_id}: {e}")
                
                try:
                    # First check if character exists and get its data
                    character_data = await find_character_flexible(self.db, character_id)
                    
                    # Create social_accounts if it doesn't exist
                    if character_data and "social_accounts" not in character_data:
                        await self._update_character_flexible(
                            character_id,
                            {"$set": {"social_accounts": {}}},
                            character_data
                        )

                    await self._update_character_flexible(
                        character_id,
                        {"$set": {
                            "social_accounts.twitter": {
                                "platform": "twitter",
                                "is_active": False,
                                "auth_error": True,
                                "last_error": str(e),
                                "last_error_time": datetime.now()
                            }
                        }},
                        character_data
                    )
                except Exception as update_error:
                    logger.error(f"Failed to update social_accounts after auth error: {update_error}")
                    
                return {
                    "success": False,
                    "error": f"Authentication failed: {str(e)}"
                }

    @check_connection_required
    async def create_tweet(
        self, 
        character_id: str,
        text: str = '',
        media_ids: list[str] = None,
        poll_uri: str = None,
        reply_to: str = None,
        conversation_control: str = None,
        attachment_url: str = None,
        community_id: str = None,
        share_with_followers: bool = False,
        is_note_tweet: bool = False,
        richtext_options: list[dict] = None,
        edit_tweet_id: str = None
    ) -> Dict[str, Any]:
        """
        Create a tweet for the specified character.
        
        Args:
            character_id: Character ID
            text: Tweet text content
            media_ids: Optional list of media IDs to attach
            poll_uri: Optional poll URI to attach
            reply_to: Optional tweet ID to reply to
            conversation_control: Optional conversation control setting ('followers', 'verified', 'mentioned')
            attachment_url: Optional URL to attach
            community_id: Optional community ID to post to
            share_with_followers: Whether to share with followers
            is_note_tweet: Whether this is a Note tweet
            richtext_options: Optional rich text formatting options
            edit_tweet_id: Optional tweet ID to edit
            
        Returns:
            Dictionary with tweet creation result
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]
            
            # Create the tweet
            tweet = await client.create_tweet(
                text=text,
                media_ids=media_ids,
                poll_uri=poll_uri,
                reply_to=reply_to,
                conversation_control=conversation_control,
                attachment_url=attachment_url,
                community_id=community_id,
                share_with_followers=share_with_followers,
                is_note_tweet=is_note_tweet,
                richtext_options=richtext_options,
                edit_tweet_id=edit_tweet_id
            )
            
            return {
                "success": True,
                "tweet_id": tweet.id,
                "url": f"https://twitter.com/i/status/{tweet.id}",
                "created_at": tweet.created_at
            }
            
        except TwitterException as e:
            logger.error(f"Twitter creating tweet for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to publish tweet: {str(e)}"
            }
        except Exception as e:
            logger.error(f"Unexpected error creating tweet for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Unexpected error: {str(e)}"
            }
    
    @check_connection_required
    async def search_tweet(
        self,
        character_id: str,
        query: str,
        product: str = 'Top',  # 'Top', 'Latest', 'Media'
        count: int = 20,
        cursor: str = None,
        analyze: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Search for tweets using a query.
        
        Args:
            character_id: Character ID
            query: Search query
            product: Search type ('Top', 'Latest', 'Media')
            count: Number of results to retrieve
            cursor: Optional cursor for pagination
            
        Returns:
            Dictionary with search results
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]

            # Search tweets
            print(f"Searching for tweets with query: {query}, product: {product}, count: {count}, cursor: {cursor}")
            search_result = await client.search_tweet(
                query=query,
                product=product,
                count=count,
                cursor=cursor
            )
            
            # Process results
            tweets = []
            for tweet in search_result:
                tweets.append({
                    "id": tweet.id,
                    "text": tweet.text,
                    "created_at": tweet.created_at,
                    "author": {
                        "id": tweet.user.id,
                        "screen_name": tweet.user.screen_name,
                        "name": tweet.user.name,
                        "profile_image_url": tweet.user.profile_image_url
                    },
                    "favorite_count": tweet.favorite_count,
                    "retweet_count": tweet.retweet_count,
                    "reply_count": tweet.reply_count,
                    "quote_count": tweet.quote_count,
                    "url": f"https://twitter.com/i/status/{tweet.id}"
                })

            result = {
                "success": True,
                "items": tweets,
                "next_cursor": search_result.next_cursor,
                "platform": "twitter",
                "query": query
            }

            # Analiz yaparken context'e query ekleyelim
            if analyze and tweets:
                grok_analysis = await self.analyze_tweets_with_grok(
                    character_id=character_id,
                    tweets=tweets,
                    analysis_type="search",
                    context={"query": query, **kwargs}
                )
                
                if grok_analysis.get("success"):
                    result["actionable_tweets"] = grok_analysis.get("actionable_tweets", [])
            print(f"Search result: {result}")
            return result
            
            
        except Exception as e:
            import traceback
            traceback.print_exc()
            logger.error(f"Error searching tweets for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to search tweets: {str(e)}"
            }

    @check_connection_required
    async def get_timeline(
        self,
        character_id: str,
        count: int = 20,
        seen_tweet_ids: list[str] = None,
        cursor: str = None,
        analyze: bool = True,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Get the user's timeline tweets.
        
        Args:
            character_id: Character ID
            count: Number of tweets to retrieve
            seen_tweet_ids: List of already seen tweet IDs
            cursor: Optional cursor for pagination
            
        Returns:
            Dictionary with timeline tweets
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]
            
            # Get timeline
            timeline_result = await client.get_timeline(
                count=count,
                seen_tweet_ids=seen_tweet_ids,
                cursor=cursor
            )
            
            # Process results
            tweets = []
            for tweet in timeline_result:
                tweets.append({
                    "id": tweet.id,
                    "text": tweet.text,
                    "created_at": tweet.created_at,
                    "author": {
                        "id": tweet.user.id,
                        "screen_name": tweet.user.screen_name,
                        "name": tweet.user.name,
                        "profile_image_url": tweet.user.profile_image_url
                    },
                    "favorite_count": tweet.favorite_count,
                    "retweet_count": tweet.retweet_count,
                    "reply_count": tweet.reply_count,
                    "quote_count": tweet.quote_count,
                    "url": f"https://twitter.com/i/status/{tweet.id}"
                })

            result = {
                "success": True,
                "items": tweets,
                "next_cursor": timeline_result.next_cursor,
                "platform": "twitter"
            }

            # Grok AI analizi (istenirse)
            if analyze and tweets:
                grok_analysis = await self.analyze_tweets_with_grok(
                    character_id=character_id,
                    tweets=tweets,
                    analysis_type="timeline",
                    context=kwargs
                )
                
                if grok_analysis.get("success"):
                    result["actionable_tweets"] = grok_analysis.get("actionable_tweets", [])

            
            return result
            
        except Exception as e:
            logger.error(f"Error getting timeline for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get timeline: {str(e)}"
            }
        

    @check_connection_required
    async def favorite_tweet(
        self,
        character_id: str,
        tweet_id: str
    ) -> Dict[str, Any]:
        """
        Like a tweet.
        
        Args:
            character_id: Character ID
            tweet_id: ID of the tweet to like
            
        Returns:
            Dictionary with like result
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]
            
            # Like the tweet
            response = await client.favorite_tweet(tweet_id=tweet_id)
            
            return {
                "success": True,
                "tweet_id": tweet_id,
                "action": "like"
            }
            
        except Exception as e:
            logger.error(f"Error liking tweet for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to like tweet: {str(e)}"
            }

    @check_connection_required
    async def retweet(
        self,
        character_id: str,
        tweet_id: str
    ) -> Dict[str, Any]:
        """
        Retweet a tweet.
        
        Args:
            character_id: Character ID
            tweet_id: ID of the tweet to retweet
            
        Returns:
            Dictionary with retweet result
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]
            
            # Retweet the tweet
            response = await client.retweet(tweet_id=tweet_id)
            
            return {
                "success": True,
                "tweet_id": tweet_id,
                "action": "retweet"
            }
            
        except Exception as e:
            logger.error(f"Error retweeting for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to retweet: {str(e)}"
            }

    @check_connection_required
    async def get_tweet_metrics(self, character_id: str, tweet_id: str) -> Dict[str, Any]:
        """
        Retrieve engagement metrics for a specific tweet.
        
        Args:
            character_id: Character ID associated with the authenticated client
            tweet_id: ID of the tweet to get metrics for
            
        Returns:
            Tweet metrics including like/retweet/reply counts
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]
            
            # Get tweet data
            tweet = await client.get_tweet_by_id(tweet_id)
            print(tweet.favorite_count, tweet.retweet_count, tweet.reply_count, tweet.quote_count, tweet.view_count)
            return {
                "success": True,
                "metrics": {
                    "like_count": tweet.favorite_count,
                    "retweet_count": tweet.retweet_count,
                    "reply_count": tweet.reply_count,
                    "quote_count": tweet.quote_count,
                    "view_count": tweet.view_count
                }
            }
            
        except Exception as e:
            logger.error(f"Failed to get tweet metrics for character {character_id}, tweet {tweet_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get tweet metrics: {str(e)}"
            }
    
    @check_connection_required
    async def get_mentions(self, character_id: str, count: int = 20) -> Dict[str, Any]:
        """
        Get recent mentions for the character's Twitter account.
        
        Args:
            character_id: Character ID associated with the authenticated client
            count: Maximum number of mentions to retrieve
            
        Returns:
            List of mentions with interaction type and user info
        """
        try:
            # Check if client exists for this character
            if character_id not in self.clients:
                return {
                    "success": False,
                    "error": "Character not authenticated with Twitter"
                }
            
            client = self.clients[character_id]
            
            # Get mentions specifically
            mentions = await client.get_notifications(type='Mentions', count=count)
            
            # Process mentions into a standardized format
            processed_mentions = []
            for mention in mentions:
                processed_mentions.append({
                    "type": mention.type,
                    "created_at": mention.created_at,
                    "source_user": {
                        "id": mention.source.id,
                        "username": mention.source.screen_name,
                        "name": mention.source.name
                    } if mention.source else None,
                    "tweet_id": mention.tweet.id if mention.tweet else None
                })
            
            return {
                "success": True,
                "mentions": processed_mentions
            }
            
        except Exception as e:
            logger.error(f"Failed to get mentions for character {character_id}: {e}")
            return {
                "success": False,
                "error": f"Failed to get mentions: {str(e)}"
            }

    @check_connection_required
    async def analyze_tweets_with_grok(
        self,
        character_id: str,
        tweets: List[Dict[str, Any]],
        analysis_type: str = "timeline",  # timeline, search veya research
        context: Dict[str, Any] = {}
    ) -> Dict[str, Any]:
        """
        Analyze tweets with Grok AI and determine actions for the character.    
        
        Args:
            character_id: Character ID
            tweets: List of tweets to analyze
            analysis_type: Analysis type (timeline, search, research)
            context: Additional context information
            
        Returns:
            Analysis results and action recommendations
        """
        try:
            if character_id not in self.clients:
                return {"success": False, "error": "Character not authenticated with Twitter"}
            
            client = self.clients[character_id]
            
            # Get character data
            character_data = await find_character_flexible(self.db, character_id)
            if not character_data:
                return {"success": False, "error": "Character not found"}
            
            # If no tweets, return immediately
            if not tweets:
                return {"success": True, "actionable_tweets": [], "message": "No tweets to analyze"}
            
            # Doğrudan veritabanından behavior settings'i al
            behavior_settings = {}
            try:
                # Get active behaviors
                active_behaviors = await self.db.behaviors.find({
                    "character_id": character_id,
                    "status": "active",
                    "platform": "twitter"
                }).sort("created_at", -1).limit(1).to_list(length=1)
                
                if active_behaviors:
                    behavior = active_behaviors[0]
                    plan = behavior.get("plan", {})
                    
                    # Düzgün format için
                    behavior_settings = {}
                    
                    # Global settings
                    if "global_settings" in plan:
                        behavior_settings["global_settings"] = plan["global_settings"]
                    
                    # Action specific settings
                    for action in plan.get("actions", []):
                        action_type = action.get("type")
                        # Eğer action tipi eşleşiyorsa veya genel bir eşleşme varsa
                        if (action_type == analysis_type) or \
                           (analysis_type == "search" and action_type == "search") or \
                           (analysis_type == "timeline" and action_type in ["check_timeline", "check_mentions"]):
                            
                            # Interaction settings
                            if "interaction_settings" in action.get("parameters", {}):
                                behavior_settings["interaction_settings"] = action["parameters"]["interaction_settings"]
                            
                            # Mention filter
                            if "mention_filter" in action.get("parameters", {}):
                                behavior_settings["mention_filter"] = action["parameters"]["mention_filter"]
                            
                            # Reply strategy
                            if "reply_strategy" in action.get("parameters", {}):
                                behavior_settings["reply_strategy"] = action["parameters"]["reply_strategy"]
                            
                            # Diğer action parametreleri
                            for key, value in action.get("parameters", {}).items():
                                if key not in behavior_settings:
                                    behavior_settings[key] = value
                    
                    logger.debug(f"Active behavior settings: {list(behavior_settings.keys())}")
                    
            except Exception as e:
                logger.error(f"Error getting behavior settings from DB: {e}")
            
            # Create prompt with behavior settings
            prompt = self._create_grok_analysis_prompt(
                character_data=character_data,
                tweets=tweets,
                analysis_type=analysis_type,
                context={**context, "behavior_settings": behavior_settings}
            )
            
            # Call Grok AI
            try:
                conversation = await client.create_grok_conversation()
                #response = await conversation.generate(prompt, model='grok-2a')
                response = await conversation.generate(prompt, model='grok-3', debug=False)
                print(f"GROK RESPONSE: {response.message}")
                analysis_text = response.message.strip()
                
                actionable_tweets = []
                research_info = {"findings": [], "summary": ""}

                # Check if this is a research analysis
                if analysis_type == "research":
                    # Extract research findings
                    findings = re.findall(r'finding=([^\n]+)', analysis_text)
                    summary_match = re.search(r'summary=([^\n]+)', analysis_text)
                    
                    if findings:
                        research_info["findings"] = findings
                    
                    if summary_match:
                        research_info["summary"] = summary_match.group(1)

                # Extract tweet actions using regex pattern
                tweet_patterns = re.findall(r'tweet_id=([^;]+);actions=([^;]+)(?:;reply_priority=([^\n]+))?', analysis_text)

                for pattern in tweet_patterns:
                    tweet_id = pattern[0].strip()
                    actions = [action.strip() for action in pattern[1].split(',')]
                    reply_priority = pattern[2].strip() if len(pattern) > 2 and pattern[2] else None
                    
                    # Find matching tweet in original data to get full info
                    matching_tweet = next((t for t in tweets if str(t.get('id')) == tweet_id), None)
                    
                    if matching_tweet:
                        tweet_data = {
                            "tweet_id": tweet_id,
                            "actions": actions,
                            "tweet_text": matching_tweet.get("text", ""),
                            "author": matching_tweet.get("author", {}).get("screen_name", "")
                        }
                        
                        if reply_priority and "reply" in actions:
                            tweet_data["reply_priority"] = reply_priority
                        
                        actionable_tweets.append(tweet_data)

                return {
                    "success": True,
                    "actionable_tweets": actionable_tweets,
                    "research_info": research_info if analysis_type == "research" else None
                }
            except Exception as e:
                logger.error(f"Error calling Grok AI for tweet analysis: {e}")
                return {
                    "success": False, 
                    "error": f"Grok AI error: {str(e)}"
                }
        except Exception as e:
            logger.error(f"Error in tweet analysis with Grok: {e}")
            return {
                "success": False,
                "error": f"Analysis failed: {str(e)}"
            }

    @check_connection_required
    async def research_twitter_topic(
        self,
        character_id: str,
        topic: str,
        starting_query: str = None
    ) -> Dict[str, Any]:
        """
        Research a topic on Twitter and return the results.
        
        Args:
            character_id: Character ID
            topic: Topic to research
            starting_query: Starting query (if not provided, Grok will create one)
            
        Returns:
            Research results
        """
        return await self.research_topic_with_grok(
            character_id=character_id,
            topic=topic,
            query=starting_query,
            depth=2  # 2 arama iterasyonu
        )

    @check_connection_required
    async def research_topic_with_grok(
        self,
        character_id: str,
        topic: str,
        query: str = None,
        depth: int = 2
    ) -> Dict[str, Any]:
        """
        Use Grok AI to research a topic on Twitter.
        
        Args:
            character_id: Character ID
            topic: Topic to research
            query: Starting query (None will create a query with Grok)
            depth: Research depth (how many search iterations)
            
        Returns:
            Research results and learned information
        """
        try:
            if character_id not in self.clients:
                return {"success": False, "error": "Character not authenticated with Twitter"}
            
            client = self.clients[character_id]
            
            # Get character data
            character_data = await find_character_flexible(self.db, character_id)
            if not character_data:
                return {"success": False, "error": "Character not found"}
            
            # Create first query (if not provided)
            search_query = query
            if not search_query:
                # Ask Grok to create a query
                query_prompt = """
                You are helping an AI character research "{}" on Twitter.
                Create a Twitter search query that will find the most relevant information about this topic.
                Use Twitter search operators where appropriate.
                Return ONLY the search query with no explanation.
                """.format(topic)
                
                try:
                    conversation = await client.create_grok_conversation()
                    response = await conversation.generate(query_prompt, model='grok-2a')
                    search_query = response.message.strip().strip('"\'')
                except Exception as e:
                    logger.error(f"Error generating search query with Grok: {e}")
                    # Fallback query
                    search_query = f"{topic} filter:links -filter:retweets"
            
            # Run query and collect tweets
            all_results = []
            current_query = search_query
            
            for i in range(depth):
                search_result = await client.search_tweet(
                    query=current_query,
                    product="Top",
                    count=20
                )
                
                # Process results and add to list
                tweets = []
                for tweet in search_result:
                    tweets.append({
                        "id": tweet.id,
                        "text": tweet.text,
                        "created_at": tweet.created_at,
                        "author": {
                            "id": tweet.user.id,
                            "screen_name": tweet.user.screen_name,
                            "name": tweet.user.name
                        },
                        "metrics": {
                            "favorite_count": tweet.favorite_count,
                            "retweet_count": tweet.retweet_count,
                            "reply_count": tweet.reply_count
                        }
                    })
                
                all_results.extend(tweets)
                
                # Refine query (after first iteration)
                if i < depth - 1 and tweets:
                    refine_prompt = """
                    You are researching "{}" on Twitter.
                    Based on these tweets, create a new search query to find more relevant information:
                    
                    {}
                    
                    Current query: {}
                    
                    Return ONLY the new search query string with no explanation.
                    """.format(topic, [t.get('text') for t in tweets[:10]], current_query)
                    
                    try:
                        conversation = await client.create_grok_conversation()
                        response = await conversation.generate(refine_prompt, model='grok-2a')
                        current_query = response.message.strip().strip('"\'')
                    except Exception as e:
                        logger.error(f"Error refining search query: {e}")
                        # If query refinement fails, use the current query
            
            # Analyze all results and extract information
            if not all_results:
                return {
                    "success": True,
                    "topic": topic,
                    "findings": [],
                    "summary": "No relevant information found on Twitter",
                    "sources": []
                }
            
            # Use Grok AI for analysis with our new format
            analysis_prompt = """
            IMPORTANT INSTRUCTIONS:
            1. DO NOT return JSON format
            2. DO NOT use Markdown formatting
            3. DO NOT add explanations or additional text
            
            You are a research assistant analyzing Twitter content about "{}".
            
            Here are tweets you found during your research:
            
            {}
            
            Please analyze these tweets and extract the most important factual information about this topic.
            
            FORMAT YOUR RESPONSE AS FOLLOWS:
            
            finding=First important finding from the tweets
            finding=Second important finding from the tweets
            finding=Third important finding from the tweets
            summary=Brief 1-2 sentence summary of what you learned
            
            Then for important tweets, include:
            source=tweet_id:author:key information from this tweet
            
            EXAMPLE:
            finding=Most users report positive experiences with the new feature
            finding=There are concerns about privacy implications
            summary=The new feature is generally well-received but has some privacy concerns
            source=1234567890:@username:First detailed report of the feature in action
            source=9876543210:@another_user:Detailed criticism of privacy issues
            """.format(topic, [t.get('text') for t in all_results[:30]])
            
            try:
                conversation = await client.create_grok_conversation()
                response = await conversation.generate(analysis_prompt, model='grok-2a')
                analysis_text = response.message.strip()
                
                # Extract findings using regex
                findings = re.findall(r'finding=([^\n]+)', analysis_text)
                
                # Extract summary
                summary_match = re.search(r'summary=([^\n]+)', analysis_text)
                summary = summary_match.group(1) if summary_match else ""
                
                # Extract sources
                sources = []
                source_matches = re.findall(r'source=([^:]+):([^:]+):([^\n]+)', analysis_text)
                
                for source_match in source_matches:
                    if len(source_match) >= 3:
                        sources.append({
                            "tweet_id": source_match[0].strip(),
                            "author": source_match[1].strip(),
                            "key_info": source_match[2].strip()
                        })
                
                return {
                    "success": True,
                    "topic": topic,
                    "findings": findings,
                    "summary": summary,
                    "sources": sources
                }
                
            except Exception as e:
                logger.error(f"Error analyzing research results: {e}")
                
                # Manual extraction fallback (simpler version)
                findings = []
                summary = ""
                
                # Simple line-by-line extraction
                for line in response.message.split("\n"):
                    line = line.strip()
                    if line.startswith("finding="):
                        findings.append(line[8:])
                    elif line.startswith("summary="):
                        summary = line[8:]
                
                return {
                    "success": True,
                    "topic": topic,
                    "findings": findings[:5],  # Limit to 5 findings
                    "summary": summary,
                    "sources": [],
                    "manual_extraction": True
                }
        
        except Exception as e:
            logger.error(f"Error in Twitter research with Grok: {e}")
            return {
                "success": False, 
                "error": f"Research process failed: {str(e)}"
            }

    def _create_grok_analysis_prompt(
        self, 
        tweets: List[Dict[str, Any]], 
        character_data: Dict[str, Any],
        analysis_type: str,
        context: Dict[str, Any]
    ) -> str:
        """
        Create a prompt for Grok AI
        
        Args:
            tweets: List of tweets to analyze
            character_data: Character data
            analysis_type: Analysis type (timeline, search, research)
            context: Additional context information
            
        Returns:
            Prompt for Grok AI
        """
        
        # Character properties
        character_info = {
            "name": character_data.get("bio", {}).get("name", "AI Character"),
            "username": character_data.get("social_accounts", {}).get("twitter", {}).get("username", ""),
            "interests": character_data.get("bio", {}).get("interests", []) if "bio" in character_data else [],
            "personality": character_data.get("personality", {}),
            "core_values": character_data.get("core_values", []),
            "backstory": character_data.get("backstory", ""),
            "quirks": character_data.get("quirks", []),
            "voice_style": character_data.get("personality", {}).get("voice_style", "") or "neutral, informative",
            "expertise": character_data.get("bio", {}).get("expertise", []) if "bio" in character_data else []
        }
        
        # Get behavior settings from context
        behavior_settings = context.get("behavior_settings", {})
        global_settings = behavior_settings.get("global_settings", {})
        
        # Shorten tweet list (max 20)
        tweets_to_analyze = tweets[:20]
        tweet_texts = "\n\n".join([
            f"TWEET ID: {t.get('id')}\n"
            f"AUTHOR: @{t.get('author', {}).get('screen_name', '')}\n"
            f"TEXT: {t.get('text', '')}\n"
            f"LIKES: {t.get('favorite_count', 0)} RETWEETS: {t.get('retweet_count', 0)}"
            for t in tweets_to_analyze
        ])
        
        # Format instructions for all prompts - Talimatları koruyalım
        formatting_instructions = """
        IMPORTANT INSTRUCTIONS:
        1. DO NOT return JSON format
        2. DO NOT use Markdown formatting
        3. DO NOT add explanations or additional text
        
        FORMAT YOUR RESPONSE AS FOLLOWS:
        For each tweet you want to take action on, add a line in this format:
        
        tweet_id=ID;actions=like,reply,retweet;reply_priority=high/medium/low
        
        Example:
        tweet_id=1234567890;actions=like,reply;reply_priority=high
        tweet_id=9876543210;actions=retweet
        
        Only include tweets that require an action. Be selective.
        Include reply_priority ONLY if 'reply' is in the actions list.
        """
        
        # Create behavior settings section for prompt
        behavior_text = """
        BEHAVIOR SETTINGS:
        """
        
        # Add global settings
        if global_settings:
            behavior_text += f"""
            - Tone: {global_settings.get('tone', 'neutral')}
            - Response style: {global_settings.get('response_style', 'informative')}
            - Content focus: {', '.join(global_settings.get('topic_focus', [])) if isinstance(global_settings.get('topic_focus'), list) else global_settings.get('topic_focus', '')}
            - Prompt summary: {global_settings.get('prompt_summary', 'Interact with relevant content')}
            - Custom instructions: {global_settings.get('custom_instructions', '')}
            """
        
        # Add action-specific settings
        if "interaction_settings" in behavior_settings:
            interaction = behavior_settings["interaction_settings"]
            behavior_text += f"""
            - Like ratio: {interaction.get('like_ratio', 0.5)}
            - Reply ratio: {interaction.get('reply_ratio', 0.3)}
            - Retweet ratio: {interaction.get('retweet_ratio', 0.1)}
            """
        
        # Add mention filters
        if "mention_filter" in behavior_settings:
            filters = behavior_settings["mention_filter"]
            behavior_text += f"""
            - Verified only: {filters.get('include_verified_only', False)}
            - Min followers: {filters.get('min_follower_count', 0)}
            - Exclude keywords: {', '.join(filters.get('exclude_keywords', []))}
            """
        
        # Add reply strategy
        if "reply_strategy" in behavior_settings:
            behavior_text += f"""
            - Reply strategy: {behavior_settings.get('reply_strategy', '')}
            """
        
        # Add expertise text
        expertise_text = ""
        if character_info.get('expertise'):
            expertise_list = character_info['expertise']
            if isinstance(expertise_list, list):
                expertise_text = "- Expertise: " + ", ".join(expertise_list)
            else:
                expertise_text = f"- Expertise: {expertise_list}"
        
        # Create prompt based on analysis type
        if analysis_type == "timeline":
            prompt = formatting_instructions + """
            
            You are analyzing Twitter timeline for the character.
            
            CHARACTER INFO:
            - Name: """ + character_info['name'] + """
            - Interests: """ + ', '.join(character_info['interests']) + """
            - Personality traits: """ + ', '.join([f'{k}: {v}' for k, v in character_info['personality'].items()]) + """
            - Core values: """ + ', '.join(character_info['core_values']) + """
            - Voice style: """ + character_info['voice_style'] + """
            """ + expertise_text + """
            """ + behavior_text + """
            
            Your task is to determine which tweets the character should interact with based on their interests, personality, values, expertise, and behavior settings.
            For each relevant tweet, determine which actions the character should take: like, reply, retweet, or ignore.
            
            SELECTION CRITERIA:
            1. The tweet should align with the character's interests, expertise, or core values
            2. Action probabilities should follow the behavior settings
            3. Reply primarily to tweets where the character can add value or engage meaningfully
            4. Avoid topics explicitly marked as "avoid_topics" in behavior settings
            5. Prioritize tweets from users that meet mention filter criteria
            6. Prioritize tweets that match the character's specific expertise areas
            
            For tweets that require a response, set priority (high, medium, low) based on relevance to character.
            
            TWEETS TO ANALYZE:
            """ + tweet_texts
        
        elif analysis_type == "search":
            search_term = context.get("query", "")
            prompt = formatting_instructions + """
            
            You are analyzing search results for the term: """ + search_term + """
            
            CHARACTER INFO:
            - Name: """ + character_info['name'] + """
            - Interests: """ + ', '.join(character_info['interests']) + """
            - Personality traits: """ + ', '.join([f'{k}: {v}' for k, v in character_info['personality'].items()]) + """
            - Core values: """ + ', '.join(character_info['core_values']) + """
            - Voice style: """ + character_info['voice_style'] + """
            """ + expertise_text + """
            """ + behavior_text + """
            
            Your task is to determine which tweets the character should interact with based on the search results, their interests, personality, values, expertise, and behavior settings.
            For each relevant tweet, determine which actions the character should take: like, reply, retweet, or ignore.
            
            SELECTION CRITERIA:
            1. The tweet should be highly relevant to the search term AND character's interests or expertise
            2. Action probabilities should follow the behavior settings 
            3. Reply only to high-quality tweets where the character can add meaningful insights
            4. Avoid tweets that contain topics to avoid as specified in behavior settings
            5. Prioritize tweets from users that meet mention filter criteria
            6. If character has expertise in topics related to the search term, prioritize those tweets
            
            For tweets that require a response, set priority (high, medium, low) based on relevance and quality.
            
            SEARCH RESULTS:
            """ + tweet_texts
        
        # 3. Research analiz tipini ekleyelim
        elif analysis_type == "research":
            research_topic = context.get("topic", "")
            prompt = formatting_instructions + """
            
            You are researching the topic: """ + research_topic + """ on Twitter.
            
            CHARACTER INFO:
            - Name: """ + character_info['name'] + """
            - Interests: """ + ', '.join(character_info['interests']) + """
            - Voice style: """ + character_info['voice_style'] + """
            """ + expertise_text + """
            """ + behavior_text + """
            
            Your task is to analyze these tweets and extract meaningful information about the topic.
            Help the character learn key facts, insights, and perspectives.
            
            Also determine which tweets are worth interacting with (like, reply, retweet) based on the behavior settings and the character's expertise.
            
            SELECTION CRITERIA:
            1. The tweet should contain valuable information about the research topic
            2. Action probabilities should follow the behavior settings
            3. Reply only to tweets where the character can demonstrate expertise or ask insightful questions
            4. Avoid tweets containing sensitive or controversial content unless directly relevant
            5. Prioritize tweets that align with the character's expertise areas
            
            FIRST, list your research findings in this format:
            finding=This is the first interesting fact I found
            finding=This is another fact or insight
            summary=Brief 1-2 sentence summary of what was learned
            
            THEN, list actionable tweets in the standard format.
            
            TWEETS TO ANALYZE:
            """ + tweet_texts
        
        else:
            # Default prompt
            prompt = formatting_instructions + """
            
            You are analyzing tweets for the character.
            
            CHARACTER INFO:
            - Name: """ + character_info['name'] + """
            - Interests: """ + ', '.join(character_info['interests']) + """
            """ + expertise_text + """
            """ + behavior_text + """
            
            TWEETS TO ANALYZE:
            """ + tweet_texts
        
        return prompt
