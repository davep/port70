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

    spaced_uri = GopherURI("gopher://example.com/").with_query("hello world")
    assert spaced_uri.query == "hello world"
    assert str(spaced_uri) == "gopher://example.com/1?hello%20world"
    assert repr(spaced_uri) == "GopherURI('gopher://example.com/1?hello%20world')"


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


def test_gopher_uri_clone() -> None:
    uri1 = GopherURI("gopher://example.com:7070/7/search?python")
    uri2 = GopherURI(uri1)
    assert uri2.scheme == uri1.scheme
    assert uri2.host == uri1.host
    assert uri2.port == uri1.port
    assert uri2.item_type == uri1.item_type
    assert uri2.selector == uri1.selector
    assert uri2.query == uri1.query
    assert uri2.path == uri1.path


def test_gopher_uri_missing_scheme() -> None:
    with pytest.raises(URIError, match="URI scheme is missing"):
        GopherURI("://example.com")


def test_gopher_uri_parse_exception() -> None:
    with pytest.raises(URIError, match="Failed to parse URI"):
        GopherURI("gopher://example.com:999999999999999999999999/")


def test_gopher_uri_from_string_empty() -> None:
    with pytest.raises(URIError, match="URI cannot be empty"):
        GopherURI.from_string("")
    with pytest.raises(URIError, match="URI cannot be empty"):
        GopherURI.from_string("   ")


def test_gopher_uri_without_query() -> None:
    uri = GopherURI("gopher://example.com/7/search?query=test")
    clean = uri.without_query
    assert clean.query is None
    assert str(clean) == "gopher://example.com/7/search"


def test_gopher_uri_parent() -> None:
    uri = GopherURI("gopher://example.com/1/dir/subdir/page?q=1")
    parent = uri.parent
    assert parent.selector == "/dir/subdir"
    assert parent.query is None

    uri_top = GopherURI("gopher://example.com/1/dir")
    parent_top = uri_top.parent
    assert parent_top.selector == "/"


def test_gopher_uri_root() -> None:
    uri = GopherURI("gopher://example.com/0/dir/file.txt?q=1")
    root = uri.root
    assert root.item_type == "1"
    assert root.selector == ""
    assert root.query is None
    assert str(root) == "gopher://example.com/1"


def test_gopher_uri_resolve_absolute_and_error() -> None:
    base = GopherURI("gopher://example.com/1/dir/foo")
    resolved = base.resolve("gopher://other.com/0/bar.txt")
    assert resolved.host == "other.com"
    assert resolved.path == "/0/bar.txt"

    with pytest.raises(URIError, match="Failed to resolve relative URI"):
        base.resolve("gopher://example.com:999999999999999999999999/")


def test_gopher_uri_length_and_limits() -> None:
    uri = GopherURI("gopher://example.com/1")
    assert len(uri) == len("gopher://example.com/1")
    assert not uri.is_too_long
    assert uri.bytes_left == GopherURI.MAXIMUM_LENGTH - len(uri)

    long_selector = "a" * (GopherURI.MAXIMUM_LENGTH + 10)
    long_uri = GopherURI(f"gopher://example.com/1/{long_selector}")
    assert long_uri.is_too_long
    assert long_uri.bytes_left == 0


def test_gopher_uri_repr() -> None:
    uri = GopherURI("gopher://example.com/1")
    assert repr(uri) == "GopherURI('gopher://example.com/1')"


def test_gopher_uri_equality_edge_cases() -> None:
    uri = GopherURI("gopher://example.com/1")
    assert uri != "not a valid gopher uri ://"
    assert uri != 123
