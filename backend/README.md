# AI Character Agent System

A Python-based system for creating, managing, and interacting with human-like AI character agents. These agents feature memory, reflection, planning, and research capabilities.

## Key Features

- **Vector-based Memory System**: Characters remember interactions and learn from experiences
- **Reflective Meta-cognition**: Periodically synthesize memories into higher-level insights
- **Adaptive Planning**: Generate response plans based on persona, context, and memories
- **Research Capability**: Simulate curiosity and information-seeking behavior
- **Character Growth**: Gradual evolution of personality traits based on experiences
- **Human-like Imperfections**: Realistic variation in responses, including slight imperfections

## Architecture

The system is built with a modular architecture:

- **Memory Module**: Stores and retrieves memories with vector similarity
- **Reflection Module**: Generates insights based on accumulated memories
- **Planning Module**: Creates response plans and manages attention
- **Research Module**: Simulates curiosity and information gathering
- **Growth Module**: Allows characters to evolve based on experiences
- **Character Module**: Manages character profiles and behavior
- **LLM Service**: Interfaces with language models for text generation

## Installation

1. Clone the repository
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Set up MongoDB (local or Atlas)
4. Set environment variables:
   ```
   MONGODB_URI=mongodb://localhost:27017
   MONGODB_DB_NAME=character_agent_system
   OPENAI_API_KEY=your_api_key
   ```

## Usage

### Starting the server

```
python main.py
```

This will start the FastAPI server on http://localhost:8000.

### API Endpoints

- **GET /**: Health check endpoint
- **POST /characters/**: Create a new character
- **GET /characters/**: List all characters for the current user
- **GET /characters/{character_id}**: Get a specific character
- **POST /characters/{character_id}/message**: Send a message to a character
- **DELETE /characters/{character_id}**: Delete a character

## Example

Creating a character:

```bash
curl -X POST http://localhost:8000/characters/ \
  -H "Content-Type: application/json" \
  -d '{
    "name": "Jane Smith",
    "description": "A witty 32-year-old software engineer who loves rock climbing, science fiction, and debating technology ethics. She grew up in Seattle and has a dry sense of humor.",
    "is_public": true
  }'
```

Sending a message:

```bash
curl -X POST http://localhost:8000/characters/character_id/message \
  -H "Content-Type: application/json" \
  -d '{
    "message": "What do you think about the future of AI?"
  }'
```

## Future Development

- Web interface for character creation and chat
- Social media platform integration
- Web3 authentication
- Improved character evolution mechanics
- Enhanced research capabilities with real web search

## License

This project is licensed under the MIT License. 