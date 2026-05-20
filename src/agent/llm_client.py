from __future__ import annotations

import os
from typing import Optional, Callable, Generator


class LLMClient:
    def __init__(
        self,
        provider: str = "anthropic",
        model: str | None = None,
        api_key: str | None = None,
        base_url: str | None = None,
        max_tokens: int = 4096,
        temperature: float = 0.3,
        timeout: float = 300.0,
    ):
        self._provider = provider or os.environ.get("CHATAGENT_PROVIDER", "anthropic")
        self.model = model or os.environ.get("CHATAGENT_MODEL")
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.timeout = timeout

        if self._provider == "openai":
            self.api_key = api_key or os.environ.get("OPENAI_API_KEY")
            self.base_url = base_url or os.environ.get("OPENAI_BASE_URL")
        else:
            self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY")
            self.base_url = base_url or os.environ.get("ANTHROPIC_BASE_URL")

    def chat(self, system_prompt: str, user_message: str) -> str:
        full = []
        for chunk in self.chat_stream(system_prompt, user_message):
            full.append(chunk)
        return self.extract_json("".join(full))

    def chat_stream(
        self,
        system_prompt: str,
        user_message: str,
    ) -> Generator[str, None, None]:
        if self._provider == "openai":
            yield from self._stream_openai(system_prompt, user_message)
        else:
            yield from self._stream_anthropic(system_prompt, user_message)

    def _stream_anthropic(self, system_prompt: str, user_message: str) -> Generator[str, None, None]:
        try:
            import anthropic
        except ImportError:
            raise ImportError("需要安装 anthropic: pip install anthropic")

        if not self.api_key:
            raise RuntimeError(
                "未设置 Anthropic API Key。请设置环境变量 ANTHROPIC_API_KEY "
                "或在 config/default.yaml 的 llm.api_key 中配置"
            )

        client_kwargs = {"api_key": self.api_key, "timeout": self.timeout}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        client = anthropic.Anthropic(**client_kwargs)
        model = self.model or "claude-sonnet-4-6"

        with client.messages.stream(
            model=model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            system=system_prompt,
            messages=[{"role": "user", "content": user_message}],
        ) as stream:
            for text in stream.text_stream:
                yield text

    def _stream_openai(self, system_prompt: str, user_message: str) -> Generator[str, None, None]:
        try:
            import openai
        except ImportError:
            raise ImportError("需要安装 openai: pip install openai")

        if not self.api_key:
            raise RuntimeError(
                "未设置 OpenAI API Key。请设置环境变量 OPENAI_API_KEY "
                "或在 config/default.yaml 的 llm.api_key 中配置"
            )

        client_kwargs = {"api_key": self.api_key, "timeout": self.timeout, "max_retries": 2}
        if self.base_url:
            client_kwargs["base_url"] = self.base_url

        client = openai.OpenAI(**client_kwargs)
        model = self.model or "gpt-4o"

        stream = client.chat.completions.create(
            model=model,
            max_tokens=self.max_tokens,
            temperature=self.temperature,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_message},
            ],
            stream=True,
        )

        for chunk in stream:
            delta = chunk.choices[0].delta
            if delta and delta.content:
                yield delta.content

    @staticmethod
    def extract_json(text: str) -> str:
        text = text.strip()
        if text.startswith("```"):
            lines = text.split("\n")
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines)
        return text.strip()
