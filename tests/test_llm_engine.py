"""Tests for llm_engine module."""

from unittest.mock import MagicMock, patch

import pytest

from git_auto.llm_engine import LLMEngine
from git_auto.exceptions import LLMError


class TestLLMEngine:
    """Tests for LLMEngine class."""

    def test_engine_initialization(self):
        """Test LLM engine initializes with defaults."""
        engine = LLMEngine()

        assert engine.host == "http://localhost:11434"
        assert engine.model == "qwen2.5-coder:latest"
        assert engine.temperature == 0.3

    def test_engine_custom_config(self):
        """Test LLM engine with custom configuration."""
        engine = LLMEngine(
            host="http://custom:11434",
            model="llama3.2:latest",
            temperature=0.5,
        )

        assert engine.host == "http://custom:11434"
        assert engine.model == "llama3.2:latest"
        assert engine.temperature == 0.5

    def test_generate_branch_name(self):
        """Test branch name generation with mocked client."""
        engine = LLMEngine()

        with patch.object(engine.client, "chat") as mock_chat:
            mock_chat.return_value = {
                "message": {"content": "feature/user-authentication"}
            }

            result = engine.generate_branch_name(
                context="Added login and signup endpoints",
                change_type="feat",
                features=["auth", "api"],
            )

            assert "feature" in result or "user" in result
            assert mock_chat.called

    def test_generate_branch_name_adds_prefix(self):
        """Test branch name generation adds type prefix if missing."""
        engine = LLMEngine()

        with patch.object(engine.client, "chat") as mock_chat:
            mock_chat.return_value = {"message": {"content": "user-authentication"}}

            result = engine.generate_branch_name(
                context="Added login",
                change_type="feat",
                features=["auth"],
            )

            assert "/" in result  # Should have prefix added

    def test_generate_commit_message(self):
        """Test commit message generation."""
        engine = LLMEngine()

        with patch.object(engine.client, "chat") as mock_chat:
            mock_chat.return_value = {
                "message": {"content": "feat(auth): add user login endpoint"}
            }

            result = engine.generate_commit_message(
                diff_summary="Added login functionality",
                change_type="feat",
                files=["src/auth/login.py"],
            )

            assert "feat" in result
            assert mock_chat.called

    def test_generate_commit_message_single_line(self):
        """Test commit message returns only first line."""
        engine = LLMEngine()

        with patch.object(engine.client, "chat") as mock_chat:
            mock_chat.return_value = {
                "message": {"content": "feat: add feature\n\nExtra body text"}
            }

            result = engine.generate_commit_message(
                diff_summary="Added feature",
                change_type="feat",
                files=["main.py"],
            )

            assert "\n" not in result

    def test_generate_with_retry(self):
        """Test generation retries on failure."""
        engine = LLMEngine()

        with patch.object(engine.client, "chat") as mock_chat:
            # Fail twice, succeed on third
            mock_chat.side_effect = [
                Exception("Network error"),
                Exception("Timeout"),
                {"message": {"content": "success"}},
            ]

            with patch("time.sleep"):  # Skip actual sleep
                result = engine.generate("test prompt", max_retries=3)

            assert result == "success"
            assert mock_chat.call_count == 3

    def test_generate_raises_after_max_retries(self):
        """Test generation raises error after max retries."""
        engine = LLMEngine()

        with patch.object(engine.client, "chat") as mock_chat:
            mock_chat.side_effect = Exception("Persistent error")

            with patch("time.sleep"):
                with pytest.raises(LLMError, match="Failed to generate"):
                    engine.generate("test prompt", max_retries=2)

    def test_check_connection_success(self):
        """Test connection check succeeds."""
        engine = LLMEngine()

        with patch.object(engine.client, "list") as mock_list:
            mock_list.return_value = {"models": [{"name": "qwen2.5-coder:latest"}]}

            result = engine.check_connection()
            assert result is True

    def test_check_connection_model_not_found(self):
        """Test connection check fails when model not available."""
        engine = LLMEngine(model="nonexistent:latest")

        with patch.object(engine.client, "list") as mock_list:
            mock_list.return_value = {"models": [{"name": "other-model:latest"}]}

            result = engine.check_connection()
            assert result is False

    def test_check_connection_failure(self):
        """Test connection check handles errors."""
        engine = LLMEngine()

        with patch.object(engine.client, "list") as mock_list:
            mock_list.side_effect = Exception("Connection refused")

            result = engine.check_connection()
            assert result is False

    def test_list_models(self):
        """Test listing available models."""
        engine = LLMEngine()

        with patch.object(engine.client, "list") as mock_list:
            mock_list.return_value = {
                "models": [
                    {"name": "model1:latest", "size": 1000000000},
                    {"name": "model2:latest", "size": 2000000000},
                ]
            }

            models = engine.list_models()

            assert len(models) == 2
            assert models[0]["name"] == "model1:latest"
