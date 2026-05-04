#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Knowledge API endpoints for the AI Character Agent System.
Provides routes for adding, retrieving, and managing character knowledge.
"""

from typing import List, Dict, Any, Optional
from fastapi import APIRouter, HTTPException, Body, Query, Path, Request, status as http_status, Depends, UploadFile, File
from pydantic import BaseModel, Field
from datetime import datetime
import aiofiles
import os
import aiohttp
from bs4 import BeautifulSoup
from urllib.parse import urlparse
import json

from middleware.auth_middleware import get_current_user
from modules.user.user import User
from utils.logger import get_logger

logger = get_logger(__name__)

try:
    from langchain_community.document_loaders import WebBaseLoader
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    from langchain_openai import ChatOpenAI
    LANGCHAIN_AVAILABLE = True
except ImportError:
    LANGCHAIN_AVAILABLE = False
    logger.warning("LangChain not available. URL processing will use basic extraction.")

try:
    from langchain_community.document_loaders import TextLoader, PyPDFLoader, CSVLoader
    from langchain_community.document_loaders import UnstructuredWordDocumentLoader
    LANGCHAIN_FILE_AVAILABLE = True
except ImportError:
    LANGCHAIN_FILE_AVAILABLE = False
    logger.warning("LangChain file loaders not available")

import tempfile
import shutil

try:
    import magic
    MAGIC_AVAILABLE = True
except ImportError:
    MAGIC_AVAILABLE = False
    logger.warning("python-magic not available. Basic file validation will be used.")

ALLOWED_FILE_EXTENSIONS = {
    '.txt': 'text/plain',
    '.pdf': 'application/pdf', 
    '.csv': 'text/csv',
    '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
}

MAX_FILE_SIZE = 10 * 1024 * 1024
MAX_FILES_PER_REQUEST = 5

class KnowledgeAddRequest(BaseModel):
    """Request model for adding knowledge to a character."""
    content: str = Field(..., description="Knowledge content to add to character's memory")
    source: str = Field("user_provided", description="Source of the knowledge")
    importance: int = Field(8, description="Importance level (1-10)", ge=1, le=10)
    tags: Optional[List[str]] = Field(None, description="Tags for categorizing the knowledge")

class KnowledgeListRequest(BaseModel):
    """Request model for listing character knowledge."""
    query: Optional[str] = Field(None, description="Search query to filter knowledge")
    tags: Optional[List[str]] = Field(None, description="Filter by tags")
    limit: int = Field(20, description="Number of knowledge items to retrieve", ge=1, le=100)
    offset: int = Field(0, description="Offset for pagination")

class KnowledgeResponse(BaseModel):
    """Response model for knowledge operations."""
    success: bool
    memory_id: Optional[str] = None
    content: Optional[str] = None
    message: Optional[str] = None
    error: Optional[str] = None

class KnowledgeListResponse(BaseModel):
    """Response model for listing knowledge items."""
    success: bool
    items: Optional[List[Dict[str, Any]]] = None
    total: Optional[int] = None
    limit: Optional[int] = None
    offset: Optional[int] = None
    error: Optional[str] = None

class URLKnowledgeRequest(BaseModel):
    """Request model for adding knowledge from URLs."""
    urls: List[str] = Field(..., description="List of URLs to extract knowledge from")
    processing_type: str = Field("extract_key_information", description="Processing type")
    category: str = Field("General Knowledge", description="Knowledge category")
    priority: str = Field("Medium", description="Priority level")
    auto_update: bool = Field(False, description="Auto-update when source changes")
    private_knowledge: bool = Field(True, description="Private knowledge flag")
    notifications: bool = Field(True, description="Enable notifications")

class FileKnowledgeRequest(BaseModel):
    """Request model for adding knowledge from files."""
    processing_type: str = Field("extract_key_information", description="Processing type")
    category: str = Field("General Knowledge", description="Knowledge category")
    priority: str = Field("Medium", description="Priority level")
    auto_update: bool = Field(False, description="Auto-update when source changes")
    private_knowledge: bool = Field(True, description="Private knowledge flag")
    notifications: bool = Field(True, description="Enable notifications")

class BatchKnowledgeRequest(BaseModel):
    """Request model for adding knowledge to multiple characters."""
    character_ids: List[str] = Field(..., description="List of character IDs")
    content: str = Field(..., description="Knowledge content")
    source: str = Field("batch_add", description="Source of knowledge")
    importance: int = Field(5, ge=1, le=10, description="Importance level")
    tags: Optional[List[str]] = Field(None, description="Tags")
    category: str = Field("General Knowledge", description="Knowledge category")
    priority: str = Field("Medium", description="Priority level")

router = APIRouter(prefix="/knowledge", tags=["knowledge"])

async def verify_character_ownership(character_id: str, user_id: str, character_manager) -> None:
    """
    Verify that the user owns the specified character.
    
    Args:
        character_id: Character ID to check
        user_id: User ID to verify ownership
        character_manager: Character manager instance
        
    Raises:
        HTTPException: If character not found or user doesn't own it
    """
    character = await character_manager.get_character(character_id)
    if not character:
        raise HTTPException(
            status_code=http_status.HTTP_404_NOT_FOUND,
            detail="Character not found"
        )
    
    if character.owner_id != user_id:
        raise HTTPException(
            status_code=http_status.HTTP_403_FORBIDDEN, 
            detail="You don't have permission to access this character"
        )
    
def is_valid_url(url: str) -> bool:
    """
    Validate URL format and scheme.
    
    Args:
        url: URL string to validate
        
    Returns:
        True if URL is valid, False otherwise
    """
    try:
        parsed = urlparse(url)
        return parsed.scheme in ['http', 'https'] and parsed.netloc
    except:
        return False


def validate_file_security(file: UploadFile) -> tuple[bool, str]:
    """
    Validate file for security - extension, MIME type (if available), and size.
    
    Args:
        file: Uploaded file to validate
        
    Returns:
        Tuple of (is_valid, error_message)
    """
    try:
        if not file.filename:
            return False, "No filename provided"
        
        file_ext = os.path.splitext(file.filename.lower())[1]
        if file_ext not in ALLOWED_FILE_EXTENSIONS:
            return False, f"File extension '{file_ext}' not allowed. Allowed: {list(ALLOWED_FILE_EXTENSIONS.keys())}"
        
        if file.size and file.size > MAX_FILE_SIZE:
            return False, f"File too large. Max size: {MAX_FILE_SIZE // (1024*1024)}MB"
        
        if '..' in file.filename or '/' in file.filename or '\\' in file.filename:
            return False, "Invalid filename - path traversal attempt detected"
        
        if MAGIC_AVAILABLE:
            try:
                file_content = file.file.read(1024)
                file.file.seek(0)
                
                mime_type = magic.from_buffer(file_content, mime=True)
                expected_mime = ALLOWED_FILE_EXTENSIONS.get(file_ext)
                
                if expected_mime and not mime_type.startswith(expected_mime.split('/')[0]):
                    return False, f"File content doesn't match extension. Expected: {expected_mime}, Got: {mime_type}"
                    
            except Exception as e:
                logger.warning(f"MIME type check failed: {e}")
        
        return True, "File validation passed"
        
    except Exception as e:
        return False, f"File validation error: {str(e)}"

def get_file_type_for_loader(filename: str) -> str:
    """
    Get file type for LangChain loader.
    
    Args:
        filename: Name of the file
        
    Returns:
        File type string for loader selection
    """
    ext = os.path.splitext(filename.lower())[1]
    type_mapping = {
        '.txt': 'txt',
        '.pdf': 'pdf', 
        '.csv': 'csv',
        '.docx': 'docx'
    }
    return type_mapping.get(ext, 'txt')

async def load_file_chunks(file_path: str, file_type: str = "txt") -> List[Dict[str, Any]]:
    """
    Load file and split into chunks using LangChain.
    
    Args:
        file_path: Path to the file to load
        file_type: Type of file (txt, pdf, csv, docx)
        
    Returns:
        List of document chunks
    """
    try:
        if file_type == "txt":
            loader = TextLoader(file_path, encoding='utf-8')
        elif file_type == "pdf":
            loader = PyPDFLoader(file_path)
        elif file_type == "csv":
            loader = CSVLoader(file_path)
        elif file_type == "docx":
            loader = UnstructuredWordDocumentLoader(file_path)
        else:
            raise ValueError(f"Unsupported file type: {file_type}")

        docs = loader.load()
        
        splitter = RecursiveCharacterTextSplitter(
            chunk_size=1000, 
            chunk_overlap=200,
            separators=["\n\n", "\n", ". ", " ", ""]
        )
        chunks = splitter.split_documents(docs)
        
        return chunks
        
    except Exception as e:
        logger.error(f"Error loading file chunks: {e}")
        return []

async def extract_content_from_files(file_paths_and_types: List[tuple], llm_service) -> List[Dict[str, Any]]:
    """
    Extract structured content from files using LangChain and LLM.
    
    Args:
        file_paths_and_types: List of tuples containing (file_path, file_type, original_filename)
        llm_service: LLM service instance for content processing
        
    Returns:
        List of extracted and processed content summaries
    """
    if not LANGCHAIN_FILE_AVAILABLE:
        logger.error("LangChain file loaders not available")
        return []
    
    try:
        all_summaries = []
        
        for file_path, file_type, original_filename in file_paths_and_types:
            logger.info(f"Processing file: {original_filename} (type: {file_type})")
            
            chunks = await load_file_chunks(file_path, file_type)
            
            if not chunks:
                logger.warning(f"No chunks extracted from {original_filename}")
                continue
            
            logger.info(f"Processing {len(chunks)} chunks from {original_filename}")
            
            for chunk in chunks:
                prompt = f"""
You are an AI assistant that extracts structured information from file content.

Extract key information from the following text and respond with ONLY a valid JSON object:

{{
  "content": "A comprehensive summary with specific details and complete information. Write complete sentences without truncation.",
  "source": "{original_filename}",
  "importance": 8,
  "tags": ["tag1", "tag2", "tag3", "tag4"]
}}

IMPORTANT REQUIREMENTS:
- Content must be 3-5 complete sentences with specific details
- NO truncation, NO "..." or ellipsis
- Include specific information, numbers, features mentioned
- Importance should be 6-9 based on relevance  
- Tags should be relevant keywords (4-8 tags)
- Write complete thoughts without cutting off
- Respond ONLY with the JSON object

File: {original_filename}
Content:
{chunk.page_content}
"""
                
                try:
                    response = await llm_service.generate_text(prompt)
                    
                    json_text = response.strip()
                    import re
                    json_text = re.sub(r'```json\s*', '', json_text)
                    json_text = re.sub(r'```\s*$', '', json_text)
                    
                    json_match = re.search(r'\{.*\}', json_text, re.DOTALL)
                    if json_match:
                        json_text = json_match.group(0)
                    
                    parsed_json = json.loads(json_text)
                    
                    content = parsed_json.get('content', '').strip()
                    if (content and 
                        len(content) > 50 and 
                        not content.endswith('...') and
                        '...' not in content[-20:]):
                        
                        parsed_json['source'] = original_filename
                        all_summaries.append(parsed_json)
                    
                except json.JSONDecodeError as e:
                    logger.error(f"JSON parsing error for {original_filename}: {e}")
                    continue
                except Exception as e:
                    logger.error(f"Error processing chunk from {original_filename}: {e}")
                    continue
        
        if all_summaries:
            unique_summaries = []
            for summary in all_summaries:
                is_duplicate = False
                content_words = set(summary.get('content', '').lower().split())
                
                for existing in unique_summaries:
                    existing_words = set(existing.get('content', '').lower().split())
                    if len(content_words & existing_words) > len(content_words) * 0.8:
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    unique_summaries.append(summary)
            
            unique_summaries.sort(key=lambda x: x.get('importance', 0), reverse=True)
            return unique_summaries[:20]
        
        return []
        
    except Exception as e:
        logger.error(f"Error in file content extraction: {e}")
        return []
    
async def extract_content_with_langchain(urls: List[str], processing_type: str, llm_service) -> List[Dict[str, Any]]:
    """
    Extract content from URLs using LangChain and existing LLM service.
    
    Args:
        urls: List of URLs to extract content from
        processing_type: Type of content processing to perform
        llm_service: LLM service instance for content processing
        
    Returns:
        List of extracted and processed content summaries
    """
    if not LANGCHAIN_AVAILABLE:
        logger.error("LangChain not available for advanced URL processing")
        return []
    
    try:
        all_summaries = []
        
        for url in urls:
            try:
                logger.info(f"Processing URL: {url}")
                
                loader = WebBaseLoader([url])
                loader.requests_kwargs = {
                    'timeout': 30,
                    'headers': {
                        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
                    }
                }
                
                docs = loader.load()
                
                if not docs or not docs[0].page_content.strip():
                    logger.warning(f"No content extracted from {url}")
                    continue
                
                full_content = docs[0].page_content
                logger.info(f"Extracted {len(full_content)} characters from {url}")
                
                splitter = RecursiveCharacterTextSplitter(
                    chunk_size=4000,
                    chunk_overlap=500,
                    separators=["\n\n", "\n", ". ", " ", ""]
                )
                chunks = splitter.split_documents(docs)
                
                logger.info(f"Split into {len(chunks)} chunks for {url}")
                
                url_summaries = []
                
                for i, chunk in enumerate(chunks):
                    if len(chunk.page_content.strip()) < 100:
                        continue
                        
                    prompt = f"""
You are an AI assistant that extracts comprehensive information from web content.

Analyze the following content and create a detailed, informative summary. Respond with ONLY a valid JSON object:

{{
  "content": "A comprehensive and complete summary with specific details, features, and facts. Write complete sentences without any truncation or ellipsis.",
  "source": "{url}",
  "importance": 8,
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"]
}}

IMPORTANT REQUIREMENTS:
- Content must be 4-6 complete sentences with specific details
- NO truncation, NO "..." or ellipsis
- Include specific numbers, features, benefits mentioned in the text
- Importance should be 6-9 based on information value
- Tags should be specific and relevant (5-8 tags)
- Write complete thoughts and full explanations
- Respond ONLY with the JSON object, no additional text

Content to analyze:
{chunk.page_content}
"""
                    
                    try:
                        response = await llm_service.generate_text(prompt)
                        
                        json_text = response.strip()
                        import re
                        
                        json_text = re.sub(r'```json\s*', '', json_text)
                        json_text = re.sub(r'```\s*$', '', json_text)
                        
                        json_match = re.search(r'\{.*\}', json_text, re.DOTALL)
                        if json_match:
                            json_text = json_match.group(0)
                        
                        parsed_json = json.loads(json_text)
                        
                        content = parsed_json.get('content', '').strip()
                        if (content and 
                            len(content) > 100 and 
                            not content.endswith('...') and 
                            not content.endswith('..') and
                            '...' not in content[-20:]):
                            
                            parsed_json['source'] = url
                            url_summaries.append(parsed_json)
                            logger.info(f"Successfully processed chunk {i+1} from {url}")
                        else:
                            logger.warning(f"Content quality check failed for chunk {i+1} from {url}")
                        
                    except json.JSONDecodeError as e:
                        logger.error(f"JSON parsing error for {url} chunk {i}: {e}")
                        continue
                    except Exception as e:
                        logger.error(f"Error processing chunk {i} from {url}: {e}")
                        continue
                
                all_summaries.extend(url_summaries)
                logger.info(f"Successfully extracted {len(url_summaries)} summaries from {url}")
                
            except Exception as e:
                logger.error(f"Error processing URL {url}: {e}")
                try:
                    basic_content = await extract_basic_content_from_url(url)
                    if basic_content and len(basic_content) > 50:
                        all_summaries.append({
                            "content": basic_content,
                            "source": url,
                            "importance": 6,
                            "tags": ["web_content", "basic_extraction"]
                        })
                        logger.info(f"Used basic extraction for {url}")
                except:
                    logger.error(f"Both advanced and basic extraction failed for {url}")
                continue
        
        if all_summaries:
            all_summaries.sort(key=lambda x: (x.get('importance', 0), len(x.get('content', ''))), reverse=True)
            
            unique_summaries = []
            for summary in all_summaries:
                is_duplicate = False
                content_words = set(summary.get('content', '').lower().split())
                
                for existing in unique_summaries:
                    existing_words = set(existing.get('content', '').lower().split())
                    if len(content_words & existing_words) > len(content_words) * 0.8:
                        is_duplicate = True
                        break
                
                if not is_duplicate:
                    unique_summaries.append(summary)
        
            return unique_summaries[:15]
        
        return []
        
    except Exception as e:
        logger.error(f"Error in LangChain URL processing: {e}")
        return []

async def extract_basic_content_from_url(url: str) -> str:
    """
    Basic content extraction as fallback when LangChain fails.
    
    Args:
        url: URL to extract content from
        
    Returns:
        Extracted text content or empty string if failed
    """
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=30)) as session:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            
            async with session.get(url, headers=headers) as response:
                if response.status == 200:
                    html = await response.text()
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    for script in soup(["script", "style"]):
                        script.decompose()
                    
                    text = soup.get_text()
                    
                    lines = (line.strip() for line in text.splitlines())
                    chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
                    text = ' '.join(chunk for chunk in chunks if chunk)
                    
                    if len(text) > 200:
                        sentences = text.split('. ')
                        content = '. '.join(sentences[:5])
                        return content if content.endswith('.') else content + '.'
                    
                    return text
                    
    except Exception as e:
        logger.error(f"Basic extraction failed for {url}: {e}")
        return ""
    
    return ""

@router.post("/characters/{character_id}", response_model=KnowledgeResponse, status_code=http_status.HTTP_201_CREATED)
async def add_character_knowledge(
    character_id: str = Path(..., description="Character ID"),
    request: KnowledgeAddRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Add knowledge to a character's memory.
    
    Args:
        character_id: Target character ID for knowledge addition
        request: Knowledge content and metadata to add
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeResponse: Result of knowledge addition with memory ID
        
    Raises:
        HTTPException: When character not owned (403), addition fails (400), or server error (500)
    """
    try:
        logger.info(f"Adding knowledge to character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'content_length': len(request.content),
            'importance': request.importance
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        result = await req.app.character_manager.add_knowledge(
            character_id=character_id,
            content=request.content,
            source=request.source,
            importance=request.importance,
            tags=request.tags or []
        )
        
        if not result.get("success"):
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result.get("error", "Failed to add knowledge")
            )
        
        logger.info(f"Knowledge added successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': result.get("memory_id")
        })
        
        return {
            "success": True,
            "memory_id": result.get("memory_id"),
            "content": request.content,
            "message": "Knowledge added successfully",
            "error": None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding knowledge: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add knowledge: {str(e)}"
        )

@router.get("/characters/{character_id}", response_model=KnowledgeListResponse)
async def list_character_knowledge(
    character_id: str = Path(..., description="Character ID"),
    query: Optional[str] = Query(None, description="Search query to filter knowledge"),
    tags: Optional[str] = Query(None, description="Comma-separated tags to filter by"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    List ALL knowledge items from a character's memory without any limits.
    
    Args:
        character_id: Character ID to list knowledge for
        query: Optional search query to filter knowledge
        tags: Optional comma-separated tags to filter by
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeListResponse: List of all knowledge items
        
    Raises:
        HTTPException: When character not found (404), access denied (403), or server error (500)
    """
    try:
        logger.info(f"Listing knowledge for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'query': query,
            'tags': tags
        })
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id'] and not character.is_public:
            logger.warning(f"Unauthorized knowledge search attempt", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'character_owner': character.owner_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN, 
                detail="You don't have permission to search this character's knowledge"
            )
        """
        if not current_user.is_within_limits("max_api_calls_per_day", 1):
            logger.warning(f"User exceeded API usage limits", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily API usage limit exceeded"
            )
        """
        result = await req.app.character_manager.search_knowledge(
            character_id=character_id,
            query=query,
            limit=None  # No limit - return all knowledge items
        )
        
        if not result["success"]:
            logger.error(f"Failed to search knowledge", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'query': query,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.info(f"Knowledge search completed successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'results_count': len(result.get("items", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching knowledge: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'query': query,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search knowledge: {str(e)}"
        )

@router.get("/characters/{character_id}/items/{memory_id}", response_model=KnowledgeResponse)
async def get_knowledge_item(
    character_id: str = Path(..., description="Character ID"),
    memory_id: str = Path(..., description="Memory ID of the knowledge item"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get a specific knowledge item from a character's memory.
    
    Args:
        character_id: Character ID that owns the knowledge
        memory_id: Memory ID of the specific knowledge item
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeResponse: Specific knowledge item details
        
    Raises:
        HTTPException: When character not found (404), access denied (403), knowledge not found (404), or server error (500)
    """
    try:
        logger.info(f"Getting knowledge item {memory_id} for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id
        })
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id'] and not character.is_public:
            logger.warning(f"Unauthorized access to knowledge item", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'memory_id': memory_id,
                'character_owner': character.owner_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN, 
                detail="You don't have permission to view this character's knowledge"
            )
    
        result = await req.app.character_manager.get_knowledge_item(
            character_id=character_id,
            memory_id=memory_id
        )
        
        if not result["success"]:
                logger.error(f"Failed to get knowledge item", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'memory_id': memory_id,
                    'error': result.get("error")
                })
                raise HTTPException(
                    status_code=http_status.HTTP_404_NOT_FOUND if "not found" in result.get("error", "").lower() else http_status.HTTP_400_BAD_REQUEST, 
                    detail=result["error"]
                )
        
        logger.info(f"Knowledge item retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id
        })
            
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting knowledge item: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get knowledge item: {str(e)}"
        )

@router.delete("/characters/{character_id}/items/{memory_id}", status_code=http_status.HTTP_204_NO_CONTENT)
async def delete_knowledge_item(
    character_id: str = Path(..., description="Character ID"),
    memory_id: str = Path(..., description="Memory ID of the knowledge item to delete"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Delete a specific knowledge item from a character's memory.
    
    Args:
        character_id: Character ID that owns the knowledge
        memory_id: Memory ID of the knowledge item to delete
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Raises:
        HTTPException: When character not owned (403), knowledge not found (404), or server error (500)
    """
    try:
        logger.info(f"Deleting knowledge item {memory_id} from character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        db = req.app.mongodb
        memories_collection = db.memories
        
        from bson import ObjectId
        delete_result = None
        
        try:
            delete_result = await memories_collection.delete_one({
                "id": memory_id,
                "character_id": character_id
            })
        except:
            delete_result = await memories_collection.delete_one({
                "_id": memory_id,
                "character_id": character_id
            })
        
        if delete_result.deleted_count == 0:
            logger.warning(f"Knowledge item not found for deletion", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'memory_id': memory_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Knowledge item not found"
            )
        
        logger.info(f"Knowledge item deleted successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id,
            'deleted_count': delete_result.deleted_count
        })
        
        return
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting knowledge item: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete knowledge item: {str(e)}"
        )

@router.delete("/characters/{character_id}/items", status_code=http_status.HTTP_204_NO_CONTENT)
async def delete_all_character_knowledge(
    character_id: str = Path(..., description="Character ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> None:
    """
    Delete ALL knowledge items for a character.
    
    Args:
        character_id: Character ID to delete all knowledge for
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Raises:
        HTTPException: When character not owned (403) or server error (500)
    """
    try:
        logger.info(f"Deleting all knowledge for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        db = req.app.mongodb
        memories_collection = db.memories
        
        count_before = await memories_collection.count_documents({"character_id": character_id})
        
        delete_result = await memories_collection.delete_many({"character_id": character_id})
        
        logger.info(f"All knowledge deleted for character", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'items_before': count_before,
            'deleted_count': delete_result.deleted_count
        })
        
        return
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting all knowledge: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to delete all knowledge: {str(e)}"
        )
@router.post("/characters/{character_id}/batch", response_model=KnowledgeResponse)
async def add_knowledge_batch(
    character_id: str = Path(..., description="Character ID"),
    requests: List[KnowledgeAddRequest] = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Add multiple knowledge items to a character's memory in batch.
    
    Args:
        character_id: Character ID to add knowledge to
        requests: List of knowledge items to add in batch
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeResponse: Batch operation result with success count
        
    Raises:
        HTTPException: When character not owned (403), batch too large (400), limits exceeded (403), or server error (500)
    """
    try:
        logger.info(f"Adding batch knowledge to character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'batch_size': len(requests)
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        """
        if not current_user.is_within_limits("max_knowledge_items", len(requests)):
            logger.warning(f"User exceeded knowledge item limits for batch", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'batch_size': len(requests)
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN, 
                    detail="Knowledge item limit exceeded for batch operation"
                )
        """
        if len(requests) > 100:
            logger.warning(f"Batch size too large", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'batch_size': len(requests)
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="Batch size cannot exceed 100 items"
        )
    
        results = []
        successful_count = 0
        
        for i, request_item in enumerate(requests):
            try:
                result = await req.app.character_manager.add_knowledge(
                    character_id=character_id,
                    content=request_item.content,
                    source=request_item.source,
                    importance=request_item.importance,
                    tags=request_item.tags
                )
                results.append(result)
                if result["success"]:
                    successful_count += 1
                    
            except Exception as e:
                logger.error(f"Error adding knowledge item {i} in batch", extra={
                    'user_id': current_user['user_id'],
                    'character_id': character_id,
                    'batch_index': i,
                    'error': str(e)
                })
                results.append({
                    "success": False,
                    "error": f"Failed to add item {i}: {str(e)}"
                })
    
        success = successful_count > 0
        
        logger.info(f"Batch knowledge addition completed", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'successful_count': successful_count,
            'total_count': len(requests)
        })
    
        return {
            "success": success,
                "message": f"Added {successful_count} of {len(requests)} knowledge items successfully",
                "error": None if success else "Failed to add any knowledge items"
            }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch knowledge addition: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'batch_size': len(requests) if requests else 0,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add knowledge batch: {str(e)}"
        )

@router.put("/characters/{character_id}/items/{memory_id}", response_model=KnowledgeResponse)
async def update_knowledge_item(
    character_id: str = Path(..., description="Character ID"),
    memory_id: str = Path(..., description="Memory ID of the knowledge item"),
    request: KnowledgeAddRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Update a specific knowledge item in a character's memory.
    
    Args:
        character_id: Character ID
        memory_id: Memory ID of the knowledge item to update
        request: Updated knowledge data
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Update result
    """
    try:
        logger.info(f"Updating knowledge item {memory_id} for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        result = await req.app.character_manager.update_knowledge_item(
            character_id=character_id,
            memory_id=memory_id,
            content=request.content,
            source=request.source,
            importance=request.importance,
            tags=request.tags
        )
        
        if not result["success"]:
            logger.error(f"Failed to update knowledge item", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'memory_id': memory_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND if "not found" in result.get("error", "").lower() else http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.info(f"Knowledge item updated successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error updating knowledge item: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'memory_id': memory_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to update knowledge item: {str(e)}"
        )

@router.get("/characters/{character_id}/search")
async def search_character_knowledge(
    character_id: str = Path(..., description="Character ID"),
    query: str = Query(..., description="Search query"),
    limit: int = Query(20, description="Number of results to return", ge=1, le=100),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Search through a character's knowledge using semantic search.
    
    Args:
        character_id: Character ID
        query: Search query
        limit: Number of results to return
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Search results
    """
    try:
        logger.info(f"Searching knowledge for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'query': query,
            'limit': limit
        })
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id'] and not character.is_public:
            logger.warning(f"Unauthorized knowledge search attempt", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'character_owner': character.owner_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN, 
                detail="You don't have permission to search this character's knowledge"
            )
        """
        if not current_user.is_within_limits("max_api_calls_per_day", 1):
            logger.warning(f"User exceeded API usage limits", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Daily API usage limit exceeded"
            )
        """        
        result = await req.app.character_manager.search_knowledge(
            character_id=character_id,
            query=query,
            limit=limit
        )
        
        if not result["success"]:
            logger.error(f"Failed to search knowledge", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'query': query,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.info(f"Knowledge search completed successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'results_count': len(result.get("items", []))
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error searching knowledge: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'query': query,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to search knowledge: {str(e)}"
        )

@router.get("/characters/{character_id}/stats")
async def get_knowledge_stats(
    character_id: str = Path(..., description="Character ID"),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Get knowledge statistics for a character.
    
    Args:
        character_id: Character ID
        req: Request object
        current_user: Authenticated user
        
    Returns:
        Knowledge statistics
    """
    try:
        logger.info(f"Getting knowledge stats for character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id
        })
        
        character = await req.app.character_manager.get_character(character_id)
        if not character:
            raise HTTPException(
                status_code=http_status.HTTP_404_NOT_FOUND,
                detail="Character not found"
            )
        
        if character.owner_id != current_user['user_id'] and not character.is_public:
            logger.warning(f"Unauthorized knowledge stats access", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'character_owner': character.owner_id
            })
            raise HTTPException(
                status_code=http_status.HTTP_403_FORBIDDEN, 
                detail="You don't have permission to view this character's knowledge statistics"
            )
        
        result = await req.app.character_manager.get_knowledge_stats(character_id)
        
        if not result["success"]:
            logger.error(f"Failed to get knowledge stats", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'error': result.get("error")
            })
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST, 
                detail=result["error"]
            )
        
        logger.info(f"Knowledge stats retrieved successfully", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'total_items': result.get("total_items", 0)
        })
        
        return result
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting knowledge stats: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to get knowledge statistics: {str(e)}"
        )

@router.post("/characters/{character_id}/urls", response_model=KnowledgeResponse, status_code=http_status.HTTP_201_CREATED)
async def add_knowledge_from_urls(
    character_id: str = Path(..., description="Character ID"),
    request: URLKnowledgeRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
):
    """
    Add knowledge to a character's memory from URLs using advanced LangChain processing.
    
    Args:
        character_id: Character ID to add knowledge to
        request: URL processing request with URLs and processing options
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeResponse: Processing result with success count and details
        
    Raises:
        HTTPException: When character not owned (403), no valid URLs (400), or server error (500)
    """
    try:
        logger.info(f"Adding knowledge from URLs to character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'url_count': len(request.urls),
            'processing_type': request.processing_type
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        valid_urls = []
        invalid_urls = []
        
        for url in request.urls:
            if is_valid_url(url):
                valid_urls.append(url)
            else:
                invalid_urls.append(url)
        
        if not valid_urls:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="No valid URLs provided"
            )
        
        extracted_summaries = await extract_content_with_langchain(
            valid_urls, 
            request.processing_type, 
            req.app.llm_service
        )
        
        if not extracted_summaries:
            logger.warning("LangChain processing failed, falling back to basic extraction")
            extracted_summaries = []
            for url in valid_urls:
                try:
                    content = await extract_basic_content_from_url(url)
                    if content:
                        extracted_summaries.append({
                            "content": content,
                            "source": url,
                            "importance": 6,
                            "tags": [request.category.lower().replace(" ", "_")]
                        })
                except Exception as e:
                    logger.error(f"Basic extraction failed for {url}: {e}")
        
        successful_count = 0
        failed_items = []
        memory_ids = []
        
        for i, summary in enumerate(extracted_summaries):
            try:
                importance_map = {
                    "Low": 3,
                    "Medium": 5,
                    "High": 8,
                    "Critical": 10
                }
                base_importance = importance_map.get(request.priority, 5)
                final_importance = max(base_importance, summary.get('importance', 5))
                
                tags = summary.get('tags', [])
                if request.category:
                    tags.append(request.category.lower().replace(" ", "_"))
                tags.append("url_extraction")
                

                result = await req.app.character_manager.add_knowledge(
                    character_id=character_id,
                    content=summary.get('content', ''),
                    source=summary.get('source', 'unknown'),
                    importance=final_importance,
                    tags=list(set(tags))
                )
                
                if result.get("success"):
                    memory_ids.append(result.get("memory_id", ""))
                    successful_count += 1
                    logger.info(f"Successfully stored knowledge item {i+1}/{len(extracted_summaries)}")
                else:
                    failed_items.append(f"Item {i+1}: {result.get('error', 'Failed to store')}")
                    logger.error(f"Failed to store knowledge for item {i+1}: {result.get('error')}")
                    
            except Exception as e:
                error_msg = f"Item {i+1}: {str(e)}"
                failed_items.append(error_msg)
                logger.error(f"Failed to process extracted item {i+1}: {str(e)}")
        
        for url in invalid_urls:
            failed_items.append(f"{url}: Invalid URL format")
        
        logger.info(f"URL knowledge processing completed", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'successful_count': successful_count,
            'failed_count': len(failed_items),
            'total_urls': len(request.urls),
            'extracted_summaries': len(extracted_summaries)
        })
        
        success = successful_count > 0
        
        return {
            "success": success,
            "memory_id": ",".join(memory_ids) if memory_ids else None,
            "content": f"Processed {len(extracted_summaries)} knowledge items from {len(valid_urls)} URLs",
            "message": f"Added {successful_count} of {len(extracted_summaries)} knowledge items from {len(request.urls)} URLs",
            "error": f"Failed items: {failed_items}" if failed_items else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding knowledge from URLs: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add knowledge from URLs: {str(e)}"
        )

@router.post("/characters/{character_id}/files", response_model=KnowledgeResponse, status_code=http_status.HTTP_201_CREATED)
async def add_knowledge_from_files(
    character_id: str = Path(..., description="Character ID"),
    files: List[UploadFile] = File(...),
    processing_type: str = "extract_key_information",
    category: str = "General Knowledge",
    priority: str = "Medium",
    auto_update: bool = False,
    private_knowledge: bool = True,
    notifications: bool = True,
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Add knowledge to a character's memory from uploaded files using secure LangChain processing.
    
    Args:
        character_id: Character ID to add knowledge to
        files: List of uploaded files to process
        processing_type: Type of content processing to perform
        category: Knowledge category for organization
        priority: Priority level (Low, Medium, High, Critical)
        auto_update: Whether to auto-update when source changes
        private_knowledge: Whether knowledge should be private
        notifications: Whether to enable notifications
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeResponse: File processing result with success count
        
    Raises:
        HTTPException: When character not owned (403), too many files (400), no valid files (400), or server error (500)
    """
    try:
        logger.info(f"Adding knowledge from files to character {character_id}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'file_count': len(files),
            'processing_type': processing_type
        })
        
        await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
        
        if len(files) > MAX_FILES_PER_REQUEST:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail=f"Too many files. Maximum {MAX_FILES_PER_REQUEST} files per request"
            )
        
        valid_files = []
        failed_files = []
        
        for file in files:
            is_valid, message = validate_file_security(file)
            if is_valid:
                valid_files.append(file)
            else:
                failed_files.append(f"{file.filename}: {message}")
                logger.warning(f"File validation failed: {file.filename} - {message}")
        
        if not valid_files:
            raise HTTPException(
                status_code=http_status.HTTP_400_BAD_REQUEST,
                detail="No valid files provided"
            )
        
        temp_dir = tempfile.mkdtemp(prefix="knowledge_files_")
        file_paths_and_types = []
        
        try:
            for file in valid_files:
                try:
                    safe_filename = f"{len(file_paths_and_types)}_{file.filename}"
                    file_path = os.path.join(temp_dir, safe_filename)
                    
                    async with aiofiles.open(file_path, 'wb') as f:
                        content = await file.read()
                        await f.write(content)
                    
                    file_type = get_file_type_for_loader(file.filename)
                    file_paths_and_types.append((file_path, file_type, file.filename))
                    
                    logger.info(f"Saved file: {file.filename} -> {file_path}")
                    
                except Exception as e:
                    failed_files.append(f"{file.filename}: Failed to save - {str(e)}")
                    logger.error(f"Failed to save file {file.filename}: {e}")
            
            if not file_paths_and_types:
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="No files could be processed"
                )
            
            extracted_summaries = await extract_content_from_files(
                file_paths_and_types,
                req.app.llm_service
            )
            
            if not extracted_summaries:
                raise HTTPException(
                    status_code=http_status.HTTP_400_BAD_REQUEST,
                    detail="No content could be extracted from files"
                )
            
            successful_count = 0
            failed_items = []
            memory_ids = []
            
            for i, summary in enumerate(extracted_summaries):
                try:
                    importance_map = {
                        "Low": 3,
                        "Medium": 5,
                        "High": 8,
                        "Critical": 10
                    }
                    base_importance = importance_map.get(priority, 5)
                    final_importance = max(base_importance, summary.get('importance', 5))
                    
                    tags = summary.get('tags', [])
                    if category:
                        tags.append(category.lower().replace(" ", "_"))
                    tags.append("file_upload")
                    
                    result = await req.app.character_manager.add_knowledge(
                        character_id=character_id,
                        content=summary.get('content', ''),
                        source=summary.get('source', 'unknown'),
                        importance=final_importance,
                        tags=list(set(tags))
                    )
                    
                    if result.get("success"):
                        memory_ids.append(result.get("memory_id", ""))
                        successful_count += 1
                        logger.info(f"Successfully stored knowledge item {i+1}/{len(extracted_summaries)}")
                    else:
                        failed_items.append(f"Item {i+1}: {result.get('error', 'Failed to store')}")
                        logger.error(f"Failed to store knowledge for item {i+1}: {result.get('error')}")
                        
                except Exception as e:
                    error_msg = f"Item {i+1}: {str(e)}"
                    failed_items.append(error_msg)
                    logger.error(f"Failed to process extracted item {i+1}: {str(e)}")
            
            failed_items.extend(failed_files)
            
            logger.info(f"File knowledge processing completed", extra={
                'user_id': current_user['user_id'],
                'character_id': character_id,
                'successful_count': successful_count,
                'failed_count': len(failed_items),
                'total_files': len(files),
                'extracted_summaries': len(extracted_summaries)
            })
            
            success = successful_count > 0
            
            return {
                "success": success,
                "memory_id": ",".join(memory_ids) if memory_ids else None,
                "content": f"Processed {len(extracted_summaries)} knowledge items from {len(valid_files)} files",
                "message": f"Added {successful_count} of {len(extracted_summaries)} knowledge items from {len(files)} files",
                "error": f"Failed items: {failed_items}" if failed_items else None
            }
            
        finally:
            try:
                shutil.rmtree(temp_dir)
                logger.info(f"Cleaned up temporary directory: {temp_dir}")
            except Exception as e:
                logger.error(f"Failed to cleanup temp directory {temp_dir}: {e}")
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error adding knowledge from files: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'character_id': character_id,
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add knowledge from files: {str(e)}"
        )

@router.post("/batch", response_model=KnowledgeResponse, status_code=http_status.HTTP_201_CREATED)
async def add_knowledge_to_multiple_characters(
    request: BatchKnowledgeRequest = Body(...),
    req: Request = None,
    current_user: User = Depends(get_current_user)
) -> Any:
    """
    Add the same knowledge to multiple characters.
    
    Args:
        request: Batch knowledge request with character IDs and content
        req: FastAPI request object for accessing application context
        current_user: Authenticated user from dependency injection
        
    Returns:
        KnowledgeResponse: Batch operation result with success count
        
    Raises:
        HTTPException: When character access fails or server error (500)
    """
    try:
        logger.info(f"Adding batch knowledge to multiple characters", extra={
            'user_id': current_user['user_id'],
            'character_count': len(request.character_ids),
            'content_length': len(request.content)
        })
        
        successful_count = 0
        failed_characters = []
        memory_ids = []
        
        for character_id in request.character_ids:
            try:
                await verify_character_ownership(character_id, current_user['user_id'], req.app.character_manager)
                
                importance_map = {
                    "Low": 3,
                    "Medium": 5,
                    "High": 8,
                    "Critical": 10
                }
                importance = importance_map.get(request.priority, request.importance)
                
                result = await req.app.character_manager.add_knowledge(
                    character_id=character_id,
                    content=request.content,
                    source=request.source,
                    importance=importance,
                    tags=request.tags or [request.category.lower().replace(" ", "_")]
                )
                
                if result.get("success"):
                    memory_ids.append(f"{character_id}:{result.get('memory_id')}")
                    successful_count += 1
                else:
                    failed_characters.append(character_id)
                    
            except Exception as e:
                logger.error(f"Failed to add knowledge to character {character_id}: {str(e)}")
                failed_characters.append(character_id)
        
        logger.info(f"Batch knowledge addition completed", extra={
            'user_id': current_user['user_id'],
            'successful_count': successful_count,
            'failed_count': len(failed_characters)
        })
        
        return {
            "success": successful_count > 0,
            "memory_id": ",".join(memory_ids) if memory_ids else None,
            "content": request.content,
            "message": f"Added knowledge to {successful_count} of {len(request.character_ids)} characters",
            "error": f"Failed characters: {failed_characters}" if failed_characters else None
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error in batch knowledge addition: {str(e)}", extra={
            'user_id': current_user['user_id'],
            'error': str(e)
        })
        raise HTTPException(
            status_code=http_status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to add batch knowledge: {str(e)}"
        )