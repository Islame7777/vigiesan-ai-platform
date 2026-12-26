"""Regression checks for truncated and malformed model JSON responses."""
from types import SimpleNamespace

from llm import _chat_structured


class SequenceClient:
    def __init__(self, contents):
        self.contents = list(contents)
        self.calls = []

    def chat(self, **kwargs):
        self.calls.append(kwargs)
        content = self.contents.pop(0)
        return SimpleNamespace(message=SimpleNamespace(content=content))


def main() -> int:
    valid = '{"status":"answered","answer":"AL-01 est documente.","cited_ids":["P05-TAB01-L02"]}'
    retry_client = SequenceClient(['{"status":"answered","answer":"AL-01'])
    retry_client.contents.append(valid)
    result = _chat_structured(retry_client, [{"role": "user", "content": "test"}], {"num_predict": 400})
    assert result.status == "answered" and result.answer.startswith("AL-01")
    assert len(retry_client.calls) == 2
    assert retry_client.calls[1]["options"]["num_predict"] >= 600

    invalid_client = SequenceClient(["{not-json", "{still-not-json"])
    result = _chat_structured(
        invalid_client, [{"role": "user", "content": "test"}],
        {"num_predict": 400}, response_language="English",
    )
    assert result.status == "needs_clarification"
    assert not result.cited_ids
    assert "complete" in result.answer
    assert len(invalid_client.calls) == 2
    print("2/2 JSON recovery checks passed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
