# LLM Module Documentation

## Overview

The LLM module provides a unified interface for interacting with multiple Large Language Model providers. It uses the OpenAI SDK as a common interface, supporting DeepSeek, OpenAI, Qwen, and other OpenAI-compatible APIs.

## Architecture

```
llm/
├── __init__.py           # Module exports
├── base.py              # Abstract base classes and models
├── openai_provider.py   # OpenAI-compatible implementation
└── factory.py           # Provider factory function
```

## Core Components

### 1. Message and Response Models

```python
from src.llm import Message, LLMResponse

# Message structure
message = Message(role="user", content="Hello")

# Response structure
response = LLMResponse(
    content="Hello! How can I help?",
    usage={"prompt_tokens": 10, "completion_tokens": 8, "total_tokens": 18},
    model="deepseek-chat"
)
```

### 2. LLMProvider Base Class

Abstract base class defining the interface for all LLM providers:

- `chat()`: Main chat completion method
- `simple_chat()`: Simplified single-message interface

### 3. OpenAIProvider

Implementation using OpenAI SDK, compatible with:
- DeepSeek API
- OpenAI API
- Qwen (DashScope) API
- Any OpenAI-compatible API

## Usage

### Basic Usage

```python
from src.llm import get_llm_provider
from src.config import Config

# Get provider from config
llm = get_llm_provider(
    provider=Config.LLM_PROVIDER,
    api_key=Config.LLM_API_KEY,
    base_url=Config.LLM_BASE_URL,
    model=Config.LLM_MODEL,
)

# Simple chat
response = llm.simple_chat(
    user_message="Explain what a software engineer does",
    system_message="You are a helpful career advisor",
    temperature=0.7,
)
print(response)
```

### Advanced Usage with Message History

```python
from src.llm import Message

messages = [
    Message(role="system", content="You are a job analyst"),
    Message(role="user", content="What skills are needed for this job?"),
    Message(role="assistant", content="Let me analyze the job description..."),
    Message(role="user", content="Focus on technical skills"),
]

response = llm.chat(messages=messages, temperature=0.3)
print(response.content)
print(f"Tokens used: {response.usage}")
```

### JSON Mode

For structured output:

```python
response = llm.simple_chat(
    user_message="Extract job title and location from: 'Senior Engineer - Paris'",
    system_message="Extract information as JSON with keys: title, location",
    json_mode=True,  # Enforces JSON output
)

import json
data = json.loads(response)
print(data["title"])  # "Senior Engineer"
```

## Supported Providers

### DeepSeek

```python
llm = get_llm_provider(
    provider="deepseek",
    api_key="your_api_key",
)
# Uses: base_url="https://api.deepseek.com/v1", model="deepseek-chat"
```

### OpenAI

```python
llm = get_llm_provider(
    provider="openai",
    api_key="your_api_key",
)
# Uses: default OpenAI endpoint, model="gpt-4"
```

### Qwen

```python
llm = get_llm_provider(
    provider="qwen",
    api_key="your_api_key",
)
# Uses: base_url="https://dashscope.aliyuncs.com/compatible-mode/v1", model="qwen-max"
```

## Adding New Providers

To add a new OpenAI-compatible provider:

1. Add configuration to `factory.py`:

```python
provider_configs = {
    # ...
    "newprovider": {
        "base_url": "https://api.newprovider.com/v1",
        "model": "model-name",
    },
}
```

2. Update `.env.example` with provider option

That's it! The existing `OpenAIProvider` will handle the new provider.

## Error Handling

```python
from loguru import logger

try:
    response = llm.simple_chat("Hello")
except Exception as e:
    logger.error(f"LLM call failed: {e}")
    # Handle error
```

## Best Practices

1. **Temperature Settings**:
   - Use 0.1-0.3 for factual extraction (job parsing)
   - Use 0.7-0.9 for creative tasks (descriptions)

2. **Token Management**:
   - Set `max_tokens` for predictable costs
   - Monitor usage via `response.usage`

3. **System Messages**:
   - Always provide clear system messages for role definition
   - Include output format requirements in system message

4. **JSON Mode**:
   - Enable `json_mode=True` for structured data extraction
   - Always mention JSON format in system/user message

## Configuration

Set in `.env`:

```bash
LLM_PROVIDER=deepseek
LLM_API_KEY=sk-xxx
LLM_BASE_URL=https://api.deepseek.com/v1
LLM_MODEL=deepseek-chat
```

Or override programmatically:

```python
llm = get_llm_provider(
    provider="deepseek",
    api_key="custom_key",
    base_url="custom_url",
    model="custom_model",
)
```
