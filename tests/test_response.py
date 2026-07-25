"""Tests for port70 Response object."""

from port70.response import Response
from port70.uri import GopherURI


def test_response_bytes_and_text() -> None:
    uri = GopherURI("gopher://example.com/0/file.txt")
    raw = b"Hello\r\nWorld\r\n"
    res = Response(uri=uri, raw_bytes=raw)

    assert res.content == raw
    assert res.text == "Hello\r\nWorld\r\n"
    assert res.lines == ["Hello", "World"]
    assert res.item_type == "0"
    assert res.is_text


def test_response_strip_gopher_period() -> None:
    uri = GopherURI("gopher://example.com/1")
    raw = b"iWelcome\tfake\t(NULL)\t0\r\n.\r\n"
    res = Response(uri=uri, raw_bytes=raw)

    assert res.lines == ["iWelcome\tfake\t(NULL)\t0"]


def test_response_encoding_fallback() -> None:
    uri = GopherURI("gopher://example.com/0/binary")
    raw = b"Hello \xff World"
    res = Response(uri=uri, raw_bytes=raw, encoding="utf-8")

    assert "\ufffd" in res.text


def test_response_repr() -> None:
    uri = GopherURI("gopher://example.com/")
    res = Response(uri=uri, raw_bytes=b"test")
    assert "<Response [URI: gopher://example.com/1] 4 bytes>" in repr(res)
