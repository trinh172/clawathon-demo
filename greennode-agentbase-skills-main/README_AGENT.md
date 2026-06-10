# FAQ Agent for GreenNode AgentBase

This is a simple internal FAQ assistant built for GreenNode AgentBase.
It checks a local FAQ knowledge base first, then falls back to an OpenAI-compatible LLM if needed.

## Files

- `main.py` — agent entrypoint using `GreenNodeAgentBaseApp`
- `requirements.txt` — Python dependencies
- `Dockerfile` — container build image
- `.dockerignore` — files excluded from Docker build
- `.env.example` — example environment variable configuration

## Setup

1. Copy the example environment file:
   ```bash
   cp .env.example .env
   ```

2. Fill in `LLM_MODEL`, `LLM_BASE_URL`, and `LLM_API_KEY` in `.env`.
   - For GreenNode AI Platform, use `/agentbase-llm` to get an API key and set the OpenAI-compatible base URL.

3. Install dependencies:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install --no-cache-dir -r requirements.txt
   ```

4. Run locally:
   ```bash
   python main.py
   ```

5. Test the agent:
   ```bash
   curl -X POST http://localhost:8080/invocations \
     -H "Content-Type: application/json" \
     -d '{"question": "What is AgentBase?"}'
   ```

## Deploy

This project is ready for AgentBase deployment as a Custom Agent.

- Build the Docker image with the provided `Dockerfile`.
- Push it to the registry.
- Deploy using `/agentbase-deploy` or the GreenNode AgentBase wizard.

If you want, I can tiếp tục hướng dẫn bạn từng bước deploy lên AgentBase ngay bây giờ.
