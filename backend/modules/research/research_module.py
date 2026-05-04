#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
Research Module for the AI Character Agent System.
Enables the character to be curious, ask questions, and simulate information gathering.
"""

import random
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple, Union

from ..memory import Memory
from utils.logger import get_logger
from utils.character_lookup import find_character_flexible

logger = get_logger(__name__)

class ResearchModuleError(Exception):
    """Base exception for Research Module errors."""
    pass

class ResearchModuleInitError(ResearchModuleError):
    """Research Module initialization error."""
    pass

class ResearchModule:
    """
    Enables the character to be curious and simulate research and discovery.
    Acts as a curiosity driver, allowing the agent to explore topics and learn.
    """
    
    def __init__(self, db_client, llm_service):
        """
        Initialize the research module.
        
        Args:
            db_client: MongoDB client
            llm_service: LLM service for text generation
        """
        try:

            self.db = db_client
            self.llm_service = llm_service
            self.research_collection = db_client.research_insights
            
            logger.info("Research Module successfully initialized")
            
        except ResearchModuleInitError as e:
            logger.error(f"Research Module initialization failed: {str(e)}")
            raise
        except Exception as e:
            logger.error(f"Research Module initialization failed: {str(e)}")
            raise ResearchModuleInitError(f"Unexpected error during initialization: {str(e)}")
    
    async def should_research(self, character_id: str, context: str, current_curiosity: float = None) -> bool:
        """
        Determine if the character should engage in research based on
        curiosity level and topic relevance.
        
        Args:
            character_id: Character ID
            context: The current conversation or context
            current_curiosity: Optional override for character's curiosity level
            
        Returns:
            Boolean indicating whether research should be performed
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return False
            
            # Get character's current curiosity level
            if current_curiosity is None:
                current_curiosity = character.get("current_state", {}).get("curiosity_level", 0.5)
            
            # Get character's base curiosity personality trait (0-10 scale)
            base_curiosity = character.get("personality", {}).get("curiosity", 5)
            
            # Normalize base curiosity to 0-1 range
            base_curiosity_normalized = base_curiosity / 10.0
            
            # Calculate research probability
            # Higher base curiosity and current curiosity increase the probability
            research_probability = (base_curiosity_normalized * 0.6) + (current_curiosity * 0.4)
            
            # Additional factors can be added here (e.g., topic novelty, complexity)
            
            # Apply random chance based on probability
            should_research = random.random() < research_probability
            
            if should_research:
                logger.debug(f"Research triggered for character {character_id} (probability: {research_probability:.2f})")
            
            return should_research
            
        except Exception as e:
            logger.error(f"Error determining if research should be performed: {e}")
            return False
    
    async def generate_research_queries(self, character_id: str, context: str, topic: Optional[str] = None) -> List[str]:
        """
        Generate research queries based on the current context and optionally a specific topic.
        
        Args:
            character_id: Character ID
            context: The current conversation or context
            topic: Optional specific topic to focus on
            
        Returns:
            List of research query strings
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return []
            
            # Get character's personality for context
            personality = character.get("personality", {})
            bio = character.get("bio", {})
            
            # Create prompt for generating research queries
            system_message = """
You are helping an AI character generate natural research questions based on a conversation or context.
The character is curious and wants to learn more about topics that come up.
Generate relevant, thoughtful questions that the character would naturally want to know more about.
These should be questions that would occur to someone with the character's personality and knowledge level.
"""
            
            prompt = f"""
Character Name: {bio.get('name', 'Unknown')}
Personality Traits:
- Curiosity: {personality.get('curiosity', 5)}/10
- Openness: {personality.get('openness', 5)}/10
- Intelligence: {personality.get('intelligence', 5)}/10

Current Context:
{context}

{f"Specific Topic to Focus On: {topic}" if topic else ""}

Generate 2-4 research questions that I (the character) would naturally want to know more about based on this context.
These should reflect my personality and interests.
Format each as a clear, direct question that could be researched.
"""
            
            # Generate research queries using LLM
            queries_text = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.8,
                max_tokens=300
            )
            
            if not queries_text:
                logger.error(f"Failed to generate research queries for character {character_id}")
                return []
            
            # Parse the output into individual queries
            queries = []
            for line in queries_text.strip().split("\n"):
                line = line.strip()
                if line and ("?" in line):
                    # Remove any numbering or bullet points
                    if line[0].isdigit() and line[1:3] in [". ", ") "]:
                        line = line[3:].strip()
                    elif line.startswith("- "):
                        line = line[2:].strip()
                    queries.append(line)
            
            logger.debug(f"Generated {len(queries)} research queries for character {character_id}")
            return queries
            
        except Exception as e:
            logger.error(f"Error generating research queries: {e}")
            return []
    
    async def perform_research(self, character_id: str, query: str, context: Dict[str, Any] = None) -> Dict[str, Any]:
        """
        Simulate the character performing research on a query.
        In a real implementation, this could connect to search APIs or knowledge bases.
        
        Args:
            character_id: Character ID
            query: Research query
            context: Optional context from platform research for enhanced analysis
            
        Returns:
            Dictionary containing research results and metadata
        """
        try:
            # Get character data
            character = await find_character_flexible(self.db, character_id)
            if not character:
                logger.error(f"Character not found: {character_id}")
                return {"success": False, "error": "Character not found"}
            
            # Create prompt for simulating research results
            system_message = """
You are simulating the results of research on a specific question. Generate a concise but informative
answer that represents what someone might learn if they researched this topic. Include key facts, different
perspectives, and any relevant uncertainties. The goal is to simulate knowledge acquisition, not to be
exhaustive. Avoid unnecessary introduction sentences and get straight to the informative content.

If platform-specific context is provided (like social media findings), incorporate and analyze this data
to provide deeper insights beyond just the raw information.
"""
            
            # Build enhanced prompt with context if available
            prompt = f"""
Research Question: {query}
"""
            
            # Add platform context if available
            if context:
                platform = context.get("platform", "unknown")
                platform_findings = context.get("platform_findings", [])
                sources = context.get("sources", [])
                summary = context.get("summary", "")
                raw_data = context.get("raw_tweets", [])
                
                if platform_findings or sources or summary or raw_data:
                    prompt += f"""

Platform Research Context (from {platform}):
"""
                    if summary:
                        prompt += f"Platform Summary: {summary}\n"
                    
                    if platform_findings:
                        prompt += f"Key Findings: {platform_findings}\n"
                    
                    if sources and len(sources) > 0:
                        prompt += f"Sources Found: {len(sources)} relevant sources\n"
                    
                    if raw_data and len(raw_data) > 0:
                        sample_data = raw_data[:3]  # Show first 3 samples
                        prompt += f"Sample Data: {', '.join(sample_data[:200] for sample_data in sample_data)}\n"
                    
                    prompt += """
Based on this platform-specific data, provide deeper analysis and insights that go beyond the raw information.
"""
            
            prompt += """
Generate a comprehensive research analysis that includes:
- Key factual information
- Analysis of patterns or trends (if platform data is available)
- Different perspectives where relevant
- Any significant uncertainties or ongoing debates
- Synthesis of platform findings with broader knowledge
- A brief assessment of information reliability

Keep the answer focused, analytical, and directly relevant to the research question.
"""
            
            # Generate simulated research results using LLM
            research_results = await self.llm_service.generate_text(
                prompt=prompt,
                system_message=system_message,
                temperature=0.7,
                max_tokens=800
            )
            
            if not research_results:
                logger.error(f"Failed to generate research results for query: {query}")
                return {"success": False, "error": "Failed to generate research results"}
            
            # Simulate confidence level for the research (higher for factual queries, lower for subjective ones)
            # In a real system, this could be determined more sophisticatedly
            # Higher confidence if platform context was provided
            base_confidence = 0.85 if context else 0.75
            confidence_level = random.uniform(base_confidence, 0.95)
            
            # Store research results
            research_data = {
                "character_id": character_id,
                "query": query,
                "results": research_results,
                "timestamp": datetime.now(),
                "confidence": confidence_level,
                "metadata": {
                    "simulated": True,  # Flag indicating this is simulated research
                    "enhanced_with_platform_context": bool(context),
                    "platform": context.get("platform") if context else None,
                    "context_sources_count": len(context.get("sources", [])) if context else 0
                }
            }
            
            await self.research_collection.insert_one(research_data)
            
            logger.debug(f"Performed research for character {character_id} on query: {query}")
            
            return {
                "success": True,
                "query": query,
                "results": research_results,
                "confidence": confidence_level,
                "timestamp": datetime.now().isoformat()
            }
            
        except Exception as e:
            logger.error(f"Error performing research: {e}")
            return {"success": False, "error": str(e)}
    
    async def integrate_research_to_memory(self, character_id: str, research_results: Dict[str, Any]) -> Optional[str]:
        """
        Create a memory from research results.
        
        Args:
            character_id: Character ID
            research_results: Research results data
            
        Returns:
            Memory ID if successful, None otherwise
        """
        try:
            if not research_results.get("success", False):
                return None
            
            # Create memory text without redundant prefix
            query = research_results['query']
            results = research_results['results']
            memory_text = f"Research on '{query}': {results}"
            
            # Create memory object
            memory = Memory(
                text=memory_text,
                memory_type="insight",
                importance=7,  # Research insights are relatively important
                emotional_valence="neutral",
                tags=["research", "insight"],
                confidence=research_results.get("confidence", 0.9),
                metadata={"research_query": research_results["query"]}
            )
            
            # Insert memory
            from ..memory import MemoryManager
            memory_manager = MemoryManager(self.db, self.llm_service)
            memory_id = await memory_manager.create_memory(character_id, memory)
            
            logger.debug(f"Integrated research results into memory for character {character_id}")
            return memory_id
            
        except Exception as e:
            logger.error(f"Error integrating research to memory: {e}")
            return None 