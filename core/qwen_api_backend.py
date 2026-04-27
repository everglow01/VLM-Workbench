import json
import re
import httpx
from openai import OpenAI

from core.backend_base import BaseVLMBackend


def _parse_json_lenient(text: str | None) -> dict:
    if text is None:
        return {"_parse_failed": True, "_raw_text": ""}

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    fence = re.search(r"```(?:json)?\s*(.+?)\s*```", text, re.DOTALL)
    if fence:
        try:
            return json.loads(fence.group(1))
        except json.JSONDecodeError:
            pass

    span = re.search(r"(\{.*\}|\[.*\])", text, re.DOTALL)
    if span:
        try:
            return json.loads(span.group(1))
        except json.JSONDecodeError:
            pass

    return {"_parse_failed": True, "_raw_text": text}


class QwenAPIBackend(BaseVLMBackend):
    def __init__(self, api_key: str, base_url: str, model: str):
        self.api_key = api_key
        self.base_url = base_url
        self.model = model
        self.client = OpenAI(
            api_key=api_key,
            base_url=base_url,
            http_client=httpx.Client(trust_env=False),
        )

    def is_available(self) -> bool:
        return bool(self.api_key and self.base_url and self.model)

    def analyze(self, image_b64: str, prompt: str) -> tuple[dict, dict | None]:
        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {
                            "type": "image_url",
                            "image_url": {
                                "url": f"data:image/jpeg;base64,{image_b64}"
                            },
                        },
                    ],
                }
            ],
        )
        text = response.choices[0].message.content
        usage = None
        if response.usage is not None:
            usage = {
                "prompt_tokens": response.usage.prompt_tokens,
                "completion_tokens": response.usage.completion_tokens,
                "total_tokens": response.usage.total_tokens,
            }
        return _parse_json_lenient(text), usage
