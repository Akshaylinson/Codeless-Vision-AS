from __future__ import annotations

from app.services.speech_service import SpeechCleaner


def test_speech_cleaner_removes_markdown() -> None:
    cleaner = SpeechCleaner()
    text = cleaner.clean("**Hello**\n\n```python\nprint('x')\n```")
    assert text == "Hello"

