import os
from datetime import datetime
from difflib import SequenceMatcher

import requests
from dotenv import load_dotenv
from greennode_agentbase import (
    GreenNodeAgentBaseApp,
    RequestContext,
    PingStatus,
)
from starlette.requests import Request
from starlette.responses import HTMLResponse

load_dotenv()

app = GreenNodeAgentBaseApp()

async def homepage(request: Request) -> HTMLResponse:
    html = """
    <!DOCTYPE html>
    <html lang="en">
    <head>
      <meta charset="UTF-8" />
      <meta name="viewport" content="width=device-width, initial-scale=1.0" />
      <title>AgentBase QA</title>
      <style>
        body { font-family: system-ui, sans-serif; margin: 0; padding: 0; background: #0f172a; color: #e2e8f0; }
        .page { max-width: 800px; margin: 0 auto; padding: 40px 20px; }
        h1 { margin-bottom: 0.5rem; color: #7dd3fc; }
        .card { background: #1e293b; border: 1px solid #334155; border-radius: 16px; padding: 24px; box-shadow: 0 20px 60px rgba(15, 23, 42, 0.35); }
        label { display: block; margin-bottom: 0.5rem; font-weight: 600; }
        textarea { width: 100%; min-height: 140px; border: 1px solid #334155; border-radius: 12px; background: #0f172a; color: #e2e8f0; padding: 14px; resize: vertical; }
        button { margin-top: 16px; padding: 12px 20px; border: none; border-radius: 999px; background: #38bdf8; color: #0f172a; font-weight: 700; cursor: pointer; }
        button:disabled { opacity: 0.6; cursor: not-allowed; }
        .response { margin-top: 24px; white-space: pre-wrap; line-height: 1.6; background: #0f172a; border: 1px solid #334155; border-radius: 12px; padding: 18px; }
        .footer { margin-top: 32px; font-size: 0.95rem; color: #94a3b8; }
      </style>
    </head>
    <body>
      <div class="page">
        <div class="card">
          <h1>AgentBase QA</h1>
          <p>Nhập câu hỏi của bạn và nhận câu trả lời trực tiếp từ agent.</p>
          <label for="question">Câu hỏi</label>
          <textarea id="question" placeholder="Nhập vào câu hỏi...">What is AgentBase?</textarea>
          <button id="sendButton">Gửi câu hỏi</button>
          <div class="response" id="answer">Chưa có câu trả lời.</div>
        </div>
        <div class="footer">Backend endpoint: <code>/invocations</code></div>
      </div>
      <script>
        const button = document.getElementById('sendButton');
        const textarea = document.getElementById('question');
        const answerBox = document.getElementById('answer');

        async function askQuestion() {
          const question = textarea.value.trim();
          if (!question) {
            answerBox.textContent = 'Vui lòng nhập câu hỏi.';
            return;
          }

          button.disabled = true;
          answerBox.textContent = 'Đang xử lý...';

          try {
            const response = await fetch('/invocations', {
              method: 'POST',
              headers: { 'Content-Type': 'application/json' },
              body: JSON.stringify({ question }),
            });

            if (!response.ok) {
              const text = await response.text();
              answerBox.textContent = `Lỗi backend: ${response.status} ${text}`;
            } else {
              const payload = await response.json();
              answerBox.textContent = payload.answer || 'Không có câu trả lời.';
            }
          } catch (error) {
            answerBox.textContent = `Lỗi mạng: ${error.message}`;
          } finally {
            button.disabled = false;
          }
        }

        button.addEventListener('click', askQuestion);
        textarea.addEventListener('keydown', event => {
          if (event.key === 'Enter' && (event.metaKey || event.ctrlKey)) {
            askQuestion();
          }
        });
      </script>
    </body>
    </html>
    """
    return HTMLResponse(html)

app.add_route("/", homepage, methods=["GET"])

LLM_MODEL = os.environ.get("LLM_MODEL", os.environ.get("MODEL", ""))
LLM_BASE_URL = os.environ.get("LLM_BASE_URL", os.environ.get("BASE_URL", ""))
LLM_API_KEY = os.environ.get("LLM_API_KEY", os.environ.get("OPENAI_API_KEY", ""))

if not LLM_MODEL or not LLM_BASE_URL or not LLM_API_KEY:
    raise ValueError(
        "LLM_MODEL, LLM_BASE_URL, and LLM_API_KEY environment variables are required. "
        "Set them in your .env file or use /agentbase-llm to get a platform API key."
    )

FAQ_KB = {
    "what is agentbase": "AgentBase is GreenNode's AI agent platform for building, deploying, and managing custom AI agents with runtime, identity, memory, and monitoring services.",
    "how do i deploy an agent": "Build a Docker image, push it to the registry, then create or update an AgentBase runtime. Use the AgentBase wizard and deploy scripts to automate the workflow.",
    "what is a runtime": "A runtime is the deployed containerized instance of your agent that receives traffic through a managed endpoint.",
    "what is long term memory": "Long-term memory stores semantic facts extracted from conversations so the agent can recall user preferences and context across sessions.",
    "what is an agent identity": "Agent Identity is the registered identity of your agent in AgentBase. It allows the runtime to retrieve outbound credentials securely.",
    "what port should my agent use": "Your agent should listen on port 8080 and expose a /health endpoint that returns 200 OK.",
    "how do i configure llm": "Set LLM_MODEL, LLM_BASE_URL, and LLM_API_KEY in your .env file or use /agentbase-llm to manage GreenNode AI Platform keys.",
}


def normalize_text(text: str) -> str:
    return " ".join(text.lower().strip().split())


def find_best_faq_match(question: str) -> tuple[str | None, str | None, float]:
    normalized_question = normalize_text(question)
    best_score = 0.0
    best_keyword = None
    best_answer = None

    for keyword, answer in FAQ_KB.items():
        score = SequenceMatcher(None, normalized_question, normalize_text(keyword)).ratio()
        if score > best_score:
            best_score = score
            best_keyword = keyword
            best_answer = answer

    if best_score >= 0.70:
        return best_answer, best_keyword, best_score

    return None, None, best_score


def query_llm(question: str) -> str:
    url = f"{LLM_BASE_URL.rstrip('/')}/chat/completions"
    payload = {
        "model": LLM_MODEL,
        "messages": [
            {
                "role": "system",
                "content": "You are a helpful internal FAQ assistant. Answer succinctly and clearly.",
            },
            {"role": "user", "content": question},
        ],
        "temperature": 0.2,
        "max_tokens": 400,
    }
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }

    response = requests.post(url, json=payload, headers=headers, timeout=30)
    response.raise_for_status()
    data = response.json()

    if not data:
        raise ValueError("LLM response was empty.")

    if "choices" not in data or len(data["choices"]) == 0:
        raise ValueError("LLM response has no choices.")

    choice = data["choices"][0]
    message = choice.get("message") or choice.get("text")
    if isinstance(message, dict):
        return message.get("content", "")
    return str(message)


@app.entrypoint
def handler(payload: dict, context: RequestContext) -> dict:
    question = (
        payload.get("question")
        or payload.get("message")
        or payload.get("text")
        or ""
    )

    if not isinstance(question, str) or not question.strip():
        return {
            "status": "error",
            "error": "Please provide a question in the request body, for example {\"question\": \"...\"}.",
            "timestamp": datetime.now().isoformat(),
        }

    question_text = question.strip()
    faq_answer, matched_question, score = find_best_faq_match(question_text)

    if faq_answer:
        return {
            "status": "success",
            "source": "faq",
            "answer": faq_answer,
            "matched_question": matched_question,
            "confidence": round(score, 2),
            "timestamp": datetime.now().isoformat(),
        }

    try:
        ai_answer = query_llm(question_text)
        return {
            "status": "success",
            "source": "llm",
            "answer": ai_answer.strip(),
            "timestamp": datetime.now().isoformat(),
        }
    except Exception as exc:
        return {
            "status": "error",
            "error": str(exc),
            "timestamp": datetime.now().isoformat(),
        }


@app.ping
def health_check() -> PingStatus:
    return PingStatus.HEALTHY


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8080"))
    app.run(port=port, host="0.0.0.0")
