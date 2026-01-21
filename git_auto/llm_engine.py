"""Ollama LLM integration for git-auto."""

import time
from typing import List, Optional

from ollama import Client, ResponseError

from .prompts import (
    BRANCH_NAME_PROMPT,
    BRANCH_NAME_SYSTEM_PROMPT,
    COMMIT_MESSAGE_PROMPT,
    COMMIT_MESSAGE_SYSTEM_PROMPT,
    PR_DESCRIPTION_PROMPT,
    PR_DESCRIPTION_SYSTEM_PROMPT,
)
from .exceptions import LLMError


class LLMEngine:
    """Interface with Ollama for AI-powered text generation."""

    DEFAULT_MODEL = "qwen2.5-coder:latest"
    DEFAULT_HOST = "http://localhost:11434"

    def __init__(
        self,
        host: str = DEFAULT_HOST,
        model: str = DEFAULT_MODEL,
        temperature: float = 0.3,
    ):
        """Initialize LLM engine with Ollama client."""
        self.host = host
        self.model = model
        self.temperature = temperature
        self.client = Client(host=host)

    def check_connection(self) -> bool:
        """Verify Ollama is running and model is available."""
        try:
            models = self.client.list()
            model_names = [m.get("name", "") for m in models.get("models", [])]
            return any(self.model in name for name in model_names)
        except Exception:
            return False

    def list_models(self) -> List[dict]:
        """List available Ollama models."""
        try:
            result = self.client.list()
            return result.get("models", [])
        except Exception as e:
            raise LLMError(f"Failed to list models: {e}")

    def generate(
        self,
        prompt: str,
        system_prompt: Optional[str] = None,
        max_retries: int = 3,
    ) -> str:
        """Generate text with retry logic."""
        last_error = None

        for attempt in range(max_retries):
            try:
                messages = []
                if system_prompt:
                    messages.append({"role": "system", "content": system_prompt})
                messages.append({"role": "user", "content": prompt})

                response = self.client.chat(
                    model=self.model,
                    messages=messages,
                    options={
                        "temperature": self.temperature,
                        "num_predict": 100,  # Limit tokens for faster response
                    },
                )

                content = response.get("message", {}).get("content", "").strip()
                if content:
                    return content

            except ResponseError as e:
                last_error = e
                if attempt < max_retries - 1:
                    time.sleep(1 * (attempt + 1))  # Exponential backoff
            except Exception as e:
                last_error = e
                if attempt < max_retries - 1:
                    time.sleep(1 * (attempt + 1))

        raise LLMError(f"Failed to generate after {max_retries} attempts: {last_error}")

    def generate_branch_name(
        self,
        context: str,
        change_type: str,
        features: List[str],
    ) -> str:
        """Generate branch name using LLM."""
        # Map commit type to branch type
        branch_type_map = {
            "feat": "feature",
            "fix": "bugfix",
            "docs": "docs",
            "test": "test",
            "refactor": "refactor",
            "chore": "chore",
            "perf": "perf",
        }
        branch_type = branch_type_map.get(change_type, "feature")

        prompt = BRANCH_NAME_PROMPT.format(
            context=context,
            change_type=branch_type,
            features=", ".join(features),
        )

        result = self.generate(prompt, BRANCH_NAME_SYSTEM_PROMPT)

        # Clean up the result - remove quotes, extra whitespace
        result = result.strip().strip("\"'`").strip()

        # If LLM didn't include the type prefix, add it
        if "/" not in result:
            result = f"{branch_type}/{result}"

        return result.lower()

    def generate_commit_message(
        self,
        diff_summary: str,
        change_type: str,
        files: List[str],
    ) -> str:
        """Generate conventional commit message."""
        prompt = COMMIT_MESSAGE_PROMPT.format(
            diff_summary=diff_summary,
            change_type=change_type,
            files="\n".join(f"- {f}" for f in files[:10]),  # Limit files shown
        )

        result = self.generate(prompt, COMMIT_MESSAGE_SYSTEM_PROMPT)

        # Clean up the result
        result = result.strip().strip("\"'`").strip()

        # Get just the first line if multiple lines were generated
        result = result.split("\n")[0].strip()

        return result

    def generate_pr_description(
        self,
        branch_name: str,
        commit_message: str,
        change_summary: str,
    ) -> str:
        """Generate pull request description."""
        prompt = PR_DESCRIPTION_PROMPT.format(
            branch_name=branch_name,
            commit_message=commit_message,
            change_summary=change_summary,
        )

        return self.generate(prompt, PR_DESCRIPTION_SYSTEM_PROMPT)
