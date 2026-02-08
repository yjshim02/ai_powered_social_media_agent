import json
import re
from typing import Optional
from openai import OpenAI
from .base import AIProvider
from backend.config import settings


class OpenAIProvider(AIProvider):
    def __init__(self, api_key: Optional[str] = None):
        self.client = OpenAI(
            api_key=api_key or settings.api_key,
            timeout=settings.timeout,
        )

    @staticmethod
    def _fix_json(raw: str) -> str:
        """Remove trailing commas — the most common LLM JSON mistake."""
        return re.sub(r",\s*([}\]])", r"\1", raw)

    def _try_parse(self, text: str) -> dict:
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            return json.loads(self._fix_json(text))

    def _extract_json(self, text: str) -> dict:
        text = text.strip()

        try:
            return self._try_parse(text)
        except json.JSONDecodeError:
            pass

        fenced = re.search(r"```(?:json)?\s*\n?(.*?)\n?\s*```", text, re.DOTALL)
        if fenced:
            try:
                return self._try_parse(fenced.group(1).strip())
            except json.JSONDecodeError:
                pass

        start, end = text.find("{"), text.rfind("}")
        if start != -1 and end != -1 and end > start:
            return self._try_parse(text[start : end + 1])

        raise ValueError(f"Could not extract JSON from model response:\n{text[:500]}")

    def generate_json(self, prompt: str) -> dict:
        resp = self.client.chat.completions.create(
            model=settings.text_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.7,
        )
        return self._extract_json(resp.choices[0].message.content)

    def generate_image_b64(self, prompt: str, size: str = "1024x1024") -> Optional[str]:
        try:
            result = self.client.images.generate(
                model=settings.image_model,
                prompt=prompt,
                size=size,
                response_format="b64_json",
                n=1,
            )
            return result.data[0].b64_json
        except Exception:
            return None
