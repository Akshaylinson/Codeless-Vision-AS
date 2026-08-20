from __future__ import annotations

from app.services.intent_service import IntentService


def test_classifies_question_text() -> None:
    service = IntentService()
    result = service.classify("What is supervised learning?", "question", None)
    assert result.intent == "answer_question"


def test_classifies_summary_request() -> None:
    service = IntentService()
    result = service.classify("Please summarize this paragraph.", "paragraph", None)
    assert result.intent == "summarize"

