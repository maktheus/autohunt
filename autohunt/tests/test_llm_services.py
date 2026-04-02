"""
Tests for LLM services using mocked Ollama responses.
"""
import json
from unittest.mock import MagicMock, patch

import pytest

from autohunt.services.llm.matcher import JobMatcherService
from autohunt.services.llm.cv_adapter import CVAdapterService

MOCK_MATCH = {
    "score": 88,
    "pros": ["Python expertise", "FastAPI experience"],
    "cons": ["No Kafka experience"],
    "reasoning": "Strong candidate for core requirements.",
    "keywords_matched": ["Python", "FastAPI", "PostgreSQL"],
    "keywords_missing": ["Kafka"],
}

SAMPLE_JOB = "Backend Engineer with Python, FastAPI, PostgreSQL, Kafka."
SAMPLE_CV = "5 years Python. Built APIs with FastAPI. Used PostgreSQL heavily."


def _mock_ollama_response(content: str):
    return {"message": {"content": content}}


class TestJobMatcherService:
    def test_returns_match_result(self):
        svc = JobMatcherService()
        with patch("autohunt.services.llm.matcher.ollama.chat") as mock_chat:
            mock_chat.return_value = _mock_ollama_response(json.dumps(MOCK_MATCH))
            result = svc.score("Backend Engineer", SAMPLE_JOB, SAMPLE_CV)

        assert result.score == 88
        assert "Python" in result.keywords_matched
        assert "Kafka" in result.keywords_missing
        assert len(result.pros) == 2

    def test_raises_on_invalid_json(self):
        svc = JobMatcherService()
        with patch("autohunt.services.llm.matcher.ollama.chat") as mock_chat:
            mock_chat.return_value = _mock_ollama_response("not json at all")
            with pytest.raises(RuntimeError, match="unparseable"):
                svc.score("Title", "desc", "cv")

    def test_raises_on_ollama_failure(self):
        svc = JobMatcherService()
        with patch("autohunt.services.llm.matcher.ollama.chat", side_effect=Exception("connection refused")):
            with pytest.raises(RuntimeError, match="unavailable"):
                svc.score("Title", "desc", "cv")


class TestCVAdapterService:
    def test_keywords_appear_in_adapted_cv(self):
        svc = CVAdapterService()
        adapted_cv = "Python expert. Kafka integration. FastAPI microservices."
        with patch("autohunt.services.llm.cv_adapter.ollama.chat") as mock_chat:
            mock_chat.return_value = _mock_ollama_response(adapted_cv)
            result = svc.adapt("Backend Engineer", "Needs Python and Kafka.", SAMPLE_CV)

        assert "Kafka" in result
        assert "Python" in result

    def test_raises_on_empty_response(self):
        svc = CVAdapterService()
        with patch("autohunt.services.llm.cv_adapter.ollama.chat") as mock_chat:
            mock_chat.return_value = _mock_ollama_response("")
            with pytest.raises(RuntimeError):
                svc.adapt("Title", "desc", "cv")
