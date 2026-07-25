"""Tests for port70 GopherURI representation and parsing."""

import pytest

from port70.exceptions import URIError
from port70.uri import GOPHER_DEFAULT_PORT, GOPHER_SCHEME, GopherURI


def test_gopher_uri_init_and_properties() -> None:
    uri = GopherURI("gopher://gopher.floodgap.com/")
    assert uri.scheme == GOPHER_SCHEME
    assert uri.host == "gopher.floodgap.com"
    assert uri.port == GOPHER_DEFAULT_PORT
    assert uri.item_type == "1"
    assert uri.selector == ""
    assert uri.query is None
    assert uri.path == "/1"
    assert uri.request_string == "\r\n"
    assert uri.request_bytes == b"\r\n"
    assert not uri.is_search
    assert str(uri) == "gopher://gopher.floodgap.com/1"


def test_gopher_uri_from_string_schemeless() -> None:
    uri = GopherURI.from_string("gopher.floodgap.com/0/gopher/proxy.txt")
    assert uri.scheme == GOPHER_SCHEME
    assert uri.host == "gopher.floodgap.com"
    assert uri.port == 70
    assert uri.item_type == "0"
    assert uri.selector == "/gopher/proxy.txt"
    assert uri.path == "/0/gopher/proxy.txt"
    assert uri.request_string == "/gopher/proxy.txt\r\n"


def test_gopher_uri_custom_port() -> None:
    uri = GopherURI("gopher://example.com:7070/0/test.txt")
    assert uri.host == "example.com"
    assert uri.port == 7070
    assert uri.item_type == "0"
    assert uri.selector == "/test.txt"
    assert str(uri) == "gopher://example.com:7070/0/test.txt"


def test_gopher_uri_search_query() -> None:
    uri = GopherURI("gopher://example.com/7/v2/vs?python")
    assert uri.item_type == "7"
    assert uri.selector == "/v2/vs"
    assert uri.query == "python"
    assert uri.is_search
    assert uri.request_string == "/v2/vs\tpython\r\n"


def test_gopher_uri_tab_in_selector() -> None:
    uri = GopherURI("gopher://example.com/7/v2/vs%09python")
    assert uri.item_type == "7"
    assert uri.selector == "/v2/vs"
    assert uri.query == "python"
    assert uri.is_search


def test_gopher_uri_with_query() -> None:
    uri = GopherURI("gopher://example.com/7/v2/vs")
    new_uri = uri.with_query("asyncio")
    assert uri.query is None
    assert new_uri.query == "asyncio"
    assert new_uri.request_string == "/v2/vs\tasyncio\r\n"


def test_gopher_uri_immutable_replace() -> None:
    uri = GopherURI("gopher://example.com/1")
    new_uri = (
        uri.with_host("other.com")
        .with_port(7070)
        .with_item_type("0")
        .with_selector("/hello")
    )
    assert new_uri.host == "other.com"
    assert new_uri.port == 7070
    assert new_uri.item_type == "0"
    assert new_uri.selector == "/hello"
    assert str(new_uri) == "gopher://other.com:7070/0/hello"


def test_gopher_uri_resolve() -> None:
    base = GopherURI("gopher://example.com/1/dir/foo")
    resolved = base.resolve("bar.txt")
    assert resolved.host == "example.com"
    assert resolved.path == "/1/dir/bar.txt"


def test_gopher_uri_equality_and_hash() -> None:
    uri1 = GopherURI("gopher://example.com/1")
    uri2 = GopherURI("gopher://example.com/1")
    assert uri1 == uri2
    assert uri1 == "gopher://example.com/1"
    assert hash(uri1) == hash(uri2)


def test_gopher_uri_invalid_empty() -> None:
    with pytest.raises(URIError, match="URI cannot be empty"):
        GopherURI("")


def test_gopher_uri_invalid_scheme() -> None:
    with pytest.raises(URIError, match="Invalid URI scheme"):
        GopherURI("http://example.com/")


def test_gopher_uri_missing_host() -> None:
    with pytest.raises(URIError, match="host is missing or invalid"):
        GopherURI("gopher:///")
