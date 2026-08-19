import pytest

from src.page_reader import PageFetchError, PageReaderTool


def test_fetch_rejects_invalid_url():
    tool = PageReaderTool()
    with pytest.raises(ValueError):
        tool.fetch("not-a-url")


def test_fetch_extracts_text(monkeypatch):
    class FakeResponse:
        text = "<html><body><script>ignored</script><p>Hello world</p></body></html>"
        def raise_for_status(self):
            pass

    def fake_get(*args, **kwargs):
        return FakeResponse()

    monkeypatch.setattr("src.page_reader.requests.get", fake_get)
    tool = PageReaderTool()
    result = tool.fetch("https://example.com")
    assert "Hello world" in result["text"]
    assert "ignored" not in result["text"]
    assert result["truncated"] is False


def test_fetch_raises_on_empty_page(monkeypatch):
    class FakeResponse:
        text = "<html><body><script>only script, no text</script></body></html>"
        def raise_for_status(self):
            pass

    monkeypatch.setattr("src.page_reader.requests.get", lambda *a, **k: FakeResponse())
    tool = PageReaderTool()
    with pytest.raises(PageFetchError):
        tool.fetch("https://example.com")
