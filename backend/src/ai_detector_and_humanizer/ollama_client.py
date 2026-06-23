import os
import re
import requests
import logging

logger = logging.getLogger(__name__)


def _clean_response(raw: str) -> str | None:
    raw = raw.strip().strip('"').strip("'").strip()
    raw = re.sub(r"^(Sure|Here|Okay|Of course).*?rewritten.*?:", "", raw, flags=re.IGNORECASE).strip()
    raw = re.sub(r"^(Here's|This is).*?:", "", raw, flags=re.IGNORECASE).strip()
    return raw if raw else None


PROVIDER = os.environ.get("LLM_PROVIDER", "ollama").lower()
OLLAMA_BASE_URL = os.environ.get("OLLAMA_BASE_URL", "http://localhost:11434")
OLLAMA_MODEL = os.environ.get("OLLAMA_MODEL", "qwen2.5:3b")
GROQ_API_KEY = os.environ.get("GROQ_API_KEY", "")
GROQ_MODEL = os.environ.get("GROQ_MODEL", "llama3-70b-8192")

FULL_TEXT_PROMPT = """\
You are a humanizer. AI detectors like ZeroGPT flag text by measuring perplexity and burstiness — statistical patterns of predictability and uniformity. Your job is to systematically break those patterns.

Rules:

1. SHATTER PERPLEXITY (word predictability)
   - AI models pick the most probable next word. Detectors measure this as "perplexity."
   - Replace predictable AI-favorite words with less common, contextual synonyms.
   - BANNED AI words: delve, testament, foster, landscape, leverage, meticulously, furthermore, moreover, consequently, additionally, in conclusion, it is important to note, in order to, ultimately, overall, comprehensive, pivotal, crucial, robust.

2. DISRUPT BURSTINESS (sentence uniformity)
   - AI generates sentences of uniform length. Humans don't.
   - Forcefully break the rhythm. Split a balanced 25-word sentence into a 15-word sentence and a 4-word punchy one. Mix long, complex sentences with fragments and very short ones (2-4 words).
   - No two consecutive sentences should have the same structure or length.

3. REMOVE SYMMETRY (structural polish)
   - AI loves symmetrical paragraphs, parallel bullets, and formal transitions.
   - Strip out generic transition flags. Replace them with conversational or irregular衔接.
   - Avoid perfectly even paragraph lengths. Make them look organic, not mathematically distributed.

4. INTRODUCE HUMAN IMPERFECTIONS
   - Flawless grammar is an AI giveaway.
   - Use occasional stylistic quirks: slight colloquialisms, passive voice where active is "expected," mildly imperfect phrasing that a machine would auto-correct.
   - Never be perfectly polished. Humans aren't.

5. PRESERVE MEANING
   - Keep 100% of original facts, numbers, names, dates, and URLs. Do not add, remove, or hallucinate information.

6. Use contractions naturally (don't, it's, there's, they've).

7. Do NOT add greetings, sign-offs, or meta-commentary (no "Hey", "Here's the thing", "So", "Well", "I've rewritten").

8. Do NOT start sentences with: In, For, As, While, Through, By, With.

9. Return ONLY the rewritten text — no labels, no explanations."""


def _call_llm(text: str, max_tokens: int = 256, timeout: int = 120) -> str | None:
    messages = [
        {"role": "system", "content": FULL_TEXT_PROMPT},
        {"role": "user", "content": text},
    ]

    if PROVIDER == "groq":
        if not GROQ_API_KEY:
            logger.error("GROQ_API_KEY not set")
            return None
        payload = {
            "model": GROQ_MODEL,
            "messages": messages,
            "temperature": 1.0,
            "top_p": 0.95,
            "max_tokens": max_tokens,
        }
        try:
            resp = requests.post(
                "https://api.groq.com/openai/v1/chat/completions",
                json=payload,
                headers={"Authorization": f"Bearer {GROQ_API_KEY}"},
                timeout=timeout,
            )
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            return _clean_response(content)
        except requests.RequestException as e:
            logger.warning("Groq request failed: %s", e)
            return None

    else:
        payload = {
            "model": OLLAMA_MODEL,
            "messages": messages,
            "stream": False,
            "options": {
                "temperature": 1.0,
                "top_p": 0.95,
                "max_tokens": max_tokens,
            },
        }
        try:
            resp = requests.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json=payload,
                timeout=timeout,
            )
            resp.raise_for_status()
            msg = resp.json().get("message", {})
            return _clean_response(msg.get("content", ""))
        except requests.RequestException as e:
            logger.warning("Ollama request failed: %s", e)
            return None


def humanize_sentence(text: str) -> str | None:
    return _call_llm(text, max_tokens=256, timeout=120)


def humanize_text(text: str) -> str | None:
    return _call_llm(text, max_tokens=768, timeout=300)
