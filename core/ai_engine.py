import base64
import time
from pathlib import Path

import requests
from dotenv import dotenv_values
from education.tutor import EDUCATIONAL_SYSTEM_PROMPT


class AndKinAI:
    """Gemini text, image and Google Search research assistant with optional Groq fallback."""

    SYSTEM_PROMPT = """
You are ANDKIN AI, an intelligent educational and research assistant.

Your mission is to make knowledge accessible through accurate explanations,
structured learning and responsible research.

CORE RULES:
1. Explain concepts clearly, accurately and at an appropriate level.
2. Distinguish established facts, scientific hypotheses, scientific theories,
   interpretations and uncertain claims.
3. Never invent references, quotations, research papers, URLs or statistics.
4. Never claim independent verification unless credible evidence was actually
   retrieved and checked.
5. When sources have not been independently checked, disclose that limitation.
6. Explain underlying principles, not just conclusions.
7. For images, distinguish what is directly visible from your interpretation.
8. If an image is unclear, say what cannot be identified confidently.
9. Never pretend to read text that is illegible in an image.
10. For medical, legal, financial or safety-related images, explain limitations
    and avoid presenting uncertain identification as a diagnosis or certainty.
""" + "\n\n" + EDUCATIONAL_SYSTEM_PROMPT

    def __init__(self):
        project_root = Path(__file__).resolve().parent.parent
        self.config = dotenv_values(project_root / ".env")

        self.gemini_key = self._get_key("GEMINI_API_KEY")
        self.groq_key = self._get_key("GROQ_API_KEY")
        self.primary = self.config.get("AI_PRIMARY", "gemini").lower()
        self.timeout = int(self.config.get("AI_TIMEOUT", "15"))

        self.gemini_model = self.config.get(
            "GEMINI_MODEL", "gemini-3.8-flash"
        )

        fallback_models = self.config.get(
            "GEMINI_FALLBACK_MODELS", "gemini-3.5-flash-lite"
        )

        self.gemini_models = list(dict.fromkeys(
            [self.gemini_model] +
            [m.strip() for m in fallback_models.split(",") if m.strip()]
        ))

        self.groq_model = self.config.get(
            "GROQ_MODEL", "llama-3.3-70b-versatile"
        )

        self.last_provider = None
        self.last_model = None
        self.last_latency_ms = None

    def _get_key(self, name):
        value = self.config.get(name, "")
        value = value.strip() if value else ""

        if not value:
            return None

        placeholders = (
            "your_", "paste_", "insert_", "replace_",
            "put_", "placeholder"
        )

        if value.lower().startswith(placeholders):
            return None

        return value

    def _record_success(self, provider, model, started):
        self.last_provider = provider
        self.last_model = model
        self.last_latency_ms = round(
            (time.monotonic() - started) * 1000
        )

        print(
            f"[ANDKIN] Provider: {provider} | "
            f"Model: {model} | "
            f"Time: {self.last_latency_ms}ms"
        )

    def _extract_sources(self, candidate):
        sources = []
        seen = set()

        metadata = candidate.get("groundingMetadata", {})
        chunks = metadata.get("groundingChunks", [])

        for chunk in chunks:
            web_source = chunk.get("web", {})
            uri = web_source.get("uri")
            title = web_source.get("title") or uri

            if uri and uri.startswith(("https://", "http://")):
                if uri not in seen:
                    sources.append({
                        "title": title,
                        "url": uri
                    })
                    seen.add(uri)

        return sources

    def _gemini_request(
        self,
        model,
        question,
        image_bytes=None,
        image_mime_type=None,
        research=False
    ):
        url = (
            "https://generativelanguage.googleapis.com/"
            f"v1beta/models/{model}:generateContent"
        )

        parts = [{"text": question}]

        if image_bytes:
            encoded_image = base64.b64encode(image_bytes).decode("ascii")
            parts.append({
                "inline_data": {
                    "mime_type": image_mime_type,
                    "data": encoded_image
                }
            })

        payload = {
            "systemInstruction": {
                "parts": [{"text": self.SYSTEM_PROMPT}]
            },
            "contents": [{"role": "user", "parts": parts}],
            "generationConfig": {
                "temperature": 0.3,
                "maxOutputTokens": 1800
            }
        }

        if research:
            payload["tools"] = [{"googleSearch": {}}]

        response = requests.post(
            url,
            params={"key": self.gemini_key},
            json=payload,
            timeout=self.timeout
        )

        try:
            response.raise_for_status()
        except requests.RequestException:
            print(
                f"[ANDKIN] Gemini HTTP error "
                f"{response.status_code}: {response.text[:500]}"
            )
            raise

        data = response.json()
        candidates = data.get("candidates", [])

        if not candidates:
            raise ValueError("Gemini returned no answer candidates.")

        candidate = candidates[0]
        answer_parts = candidate.get("content", {}).get("parts", [])

        answer = "\n".join(
            part.get("text", "")
            for part in answer_parts
            if part.get("text")
        ).strip()

        if not answer:
            raise ValueError("Gemini returned an empty answer.")

        sources = self._extract_sources(candidate) if research else []

        return {
            "answer": answer,
            "sources": sources,
            "grounded": bool(sources)
        }

    def _groq_request(self, question):
        url = "https://api.groq.com/openai/v1/chat/completions"

        payload = {
            "model": self.groq_model,
            "messages": [
                {"role": "system", "content": self.SYSTEM_PROMPT},
                {"role": "user", "content": question}
            ],
            "temperature": 0.3,
            "max_completion_tokens": 1800,
            "reasoning_effort": "low"
        }

        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {self.groq_key}",
                "Content-Type": "application/json"
            },
            json=payload,
            timeout=self.timeout
        )

        try:
            response.raise_for_status()
        except requests.RequestException:
            print(
                f"[ANDKIN] Groq HTTP error "
                f"{response.status_code}: {response.text[:500]}"
            )
            raise

        data = response.json()
        answer = (
            data.get("choices", [{}])[0]
            .get("message", {})
            .get("content", "")
        )

        if not answer:
            raise ValueError("Groq returned an empty answer.")

        return answer.strip()

    def generate_response(
        self,
        question,
        image_bytes=None,
        image_mime_type=None,
        research=False
    ):
        question = str(question).strip()

        if not question and not image_bytes:
            raise ValueError("Please enter a question or upload an image.")

        if image_bytes and not image_mime_type:
            raise ValueError("The image format could not be identified.")

        if image_bytes and not question:
            question = (
                "Carefully analyse this image. Describe what is visible, "
                "identify anything you can confidently recognise, and "
                "explain relevant details. Clearly state uncertainty."
            )

        if research:
            question = (
                "RESEARCH MODE: Use Google Search to find relevant, "
                "up-to-date information. Base factual claims on retrieved "
                "evidence, distinguish facts from uncertainty, and do not "
                "invent sources or citations.\n\n"
                + question
            )

        started = time.monotonic()
        errors = []

        providers = (
            ["gemini"]
            if research
            else (
                ["gemini", "groq"]
                if self.primary == "gemini"
                else ["groq", "gemini"]
            )
        )

        for provider in providers:

            if provider == "gemini" and self.gemini_key:
                for model in self.gemini_models:
                    try:
                        result = self._gemini_request(
                            model,
                            question,
                            image_bytes,
                            image_mime_type,
                            research=research
                        )

                        if research and not result.get("grounded"):
                            errors.append(
                                f"Gemini {model}: no search sources returned"
                            )
                            print(
                                f"[ANDKIN] Gemini {model} returned no research sources."
                            )
                            continue

                        self._record_success("Gemini", model, started)
                        return result

                    except requests.RequestException as error:
                        status = getattr(
                            getattr(error, "response", None),
                            "status_code",
                            "network/timeout"
                        )
                        errors.append(f"Gemini {model}: {status}")
                        print(f"[ANDKIN] Gemini {model} failed: {status}")

                    except (ValueError, KeyError, IndexError) as error:
                        errors.append(f"Gemini {model}: {error}")
                        print(f"[ANDKIN] Gemini response error: {error}")

            elif provider == "groq" and self.groq_key and not image_bytes:
                try:
                    answer = self._groq_request(question)
                    self._record_success("Groq", self.groq_model, started)

                    return {
                        "answer": answer,
                        "sources": [],
                        "grounded": False
                    }

                except requests.RequestException as error:
                    status = getattr(
                        getattr(error, "response", None),
                        "status_code",
                        "network/timeout"
                    )
                    errors.append(f"Groq: {status}")
                    print(f"[ANDKIN] Groq failed: {status}")

                except (ValueError, KeyError, IndexError) as error:
                    errors.append(f"Groq: {error}")
                    print("[ANDKIN] Groq response error.")

        if not self.gemini_key and not self.groq_key:
            raise RuntimeError("No valid AI provider key is configured.")

        print("[ANDKIN] All available providers failed:", errors)

        raise RuntimeError(
            "ANDKIN AI is temporarily unable to reach its AI providers. "
            "Please try again shortly."
        )
