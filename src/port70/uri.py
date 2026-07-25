"""Gopher URI representation and parsing."""

##############################################################################
# Future imports.
from __future__ import annotations

##############################################################################
# Python imports.
from functools import cached_property
from pathlib import Path
from typing import Final, Self
from urllib.parse import (
    quote,
    unquote,
    urljoin,
    urlparse,
    uses_fragment,
    uses_netloc,
    uses_params,
    uses_query,
    uses_relative,
)

##############################################################################
# Local imports.
from .exceptions import URIError

##############################################################################
GOPHER_SCHEME: Final[str] = "gopher"
"""The default URL scheme for the Gopher protocol."""
GOPHER_PREFIX: Final[str] = f"{GOPHER_SCHEME}://"
"""The standard prefix for Gopher URIs."""
GOPHER_DEFAULT_PORT: Final[int] = 70
"""The default TCP network port for the Gopher protocol."""
DEFAULT_ITEM_TYPE: Final[str] = "1"
"""The default Gopher item type (directory/gophermap)."""


##############################################################################
def _normalise_scheme(uri: str) -> str:
    """Normalise the scheme portion of a URI to lowercase."""
    scheme, separator, rest = uri.partition("://")
    return f"{scheme.lower()}{separator}{rest}" if separator else uri


##############################################################################
class _UnsetType:
    """Sentinel class to distinguish between omitted arguments and None."""


_UNSET: Final[_UnsetType] = _UnsetType()
"""Sentinel value to indicate that an argument has not been provided."""


##############################################################################
class GopherURI:
    """Represents a validated Gopher protocol URI following RFC 4266 / RFC 1436."""

    MAXIMUM_LENGTH: Final[int] = 1024
    """The maximum length of a Gopher URI string."""

    def __init__(self, uri: str | GopherURI) -> None:
        """Initialise and validate a Gopher URI.

        Args:
            uri: The raw URI string or an existing GopherURI to clone.

        Raises:
            URIError: If the URI is empty, the scheme is missing or is not 'gopher',
                the host is missing or invalid, or if parsing of the URI fails.
        """
        self._scheme: str
        """The scheme portion of the URI (always 'gopher')."""
        self._host: str
        """The target hostname or IP address."""
        self._port: int
        """The target port number, defaulting to 70."""
        self._item_type: str
        """The Gopher item type character (e.g. '0', '1', '7')."""
        self._selector: str
        """The Gopher selector string."""
        self._query: str | None
        """The search query string, or None."""
        self._path: str
        """The path portion of the URI."""

        if isinstance(uri, GopherURI):
            self._scheme = uri.scheme
            self._host = uri.host
            self._port = uri.port
            self._item_type = uri.item_type
            self._selector = uri.selector
            self._query = uri.query
            self._path = uri.path
            return

        if not uri or not uri.strip():
            raise URIError("URI cannot be empty")

        cleaned = _normalise_scheme(uri.strip())
        to_parse = (
            "https://" + cleaned.removeprefix(GOPHER_PREFIX)
            if cleaned.startswith(GOPHER_PREFIX)
            else cleaned
        )

        try:
            parsed = urlparse(to_parse)
            scheme = parsed.scheme.lower()
            if scheme == "https" and cleaned.startswith(GOPHER_PREFIX):
                scheme = GOPHER_SCHEME

            if not scheme:
                raise URIError("URI scheme is missing")
            if scheme != GOPHER_SCHEME:
                raise URIError(
                    f"Invalid URI scheme: '{scheme}'. Expected '{GOPHER_SCHEME}'"
                )

            if not parsed.hostname:
                raise URIError("URI host is missing or invalid")

            self._scheme = scheme
            self._host = parsed.hostname
            self._port = parsed.port if parsed.port is not None else GOPHER_DEFAULT_PORT

            raw_path = unquote(parsed.path)
            query_str = parsed.query if parsed.query else None

            if not raw_path or raw_path == "/":
                item_type = DEFAULT_ITEM_TYPE
                selector = ""
            else:
                path_body = raw_path.removeprefix("/")
                if not path_body:
                    item_type = DEFAULT_ITEM_TYPE
                    selector = ""
                else:
                    item_type = path_body[0]
                    selector = path_body[1:]

                    if "\t" in selector and query_str is None:
                        selector, query_str = selector.split("\t", 1)

            self._item_type = item_type
            self._selector = selector
            self._query = query_str
            self._path = f"/{self._item_type}{self._selector}"
        except URIError:
            raise
        except Exception as e:
            raise URIError(f"Failed to parse URI: {e}") from e

    _KNOWN_SCHEMES: Final[set[str]] = {
        scheme
        for scheme in (
            GOPHER_SCHEME,
            *uses_netloc,
            *uses_params,
            *uses_relative,
            *uses_query,
            *uses_fragment,
        )
        if scheme
    }
    """Set of known URI schemes for validation."""

    @classmethod
    def with_default_scheme(cls, uri: str) -> Self:
        """Add the Gopher scheme to a URI if it is missing.

        Args:
            uri: The URI string to check and potentially modify.

        Returns:
            A new GopherURI instance with the scheme added if it was missing.

        Raises:
            URIError: If the URI is invalid or missing required components.
        """
        cleaned = uri.strip()
        if cleaned and not cleaned.startswith(GOPHER_PREFIX) and "://" not in cleaned:
            cleaned = f"{GOPHER_PREFIX}{cleaned}"
        return cls(cleaned)

    @classmethod
    def from_string(cls, target: str) -> Self:
        """Create a GopherURI from a target string or URI.

        Args:
            target: The target string or Gopher URI.

        Returns:
            A new GopherURI instance.

        Raises:
            URIError: If parsing fails or required host is missing.
        """
        if not target or not target.strip():
            raise URIError("URI cannot be empty")
        return cls.with_default_scheme(target)

    @property
    def scheme(self) -> str:
        """The URI scheme (always 'gopher')."""
        return self._scheme

    @property
    def host(self) -> str:
        """The target hostname or IP address."""
        return self._host

    @property
    def port(self) -> int:
        """The target port (defaults to `GOPHER_DEFAULT_PORT`)."""
        return self._port

    @property
    def item_type(self) -> str:
        """The Gopher item type character."""
        return self._item_type

    @property
    def selector(self) -> str:
        """The Gopher selector string."""
        return self._selector

    @property
    def path(self) -> str:
        """The resource path portion of the URI (e.g. '/1' or '/0/file.txt')."""
        return self._path

    @property
    def query(self) -> str | None:
        """The query string or None."""
        return self._query

    @property
    def is_search(self) -> bool:
        """True if the item type is search ('7') or a search query is provided."""
        return self._item_type == "7" or self._query is not None

    @property
    def request_string(self) -> str:
        """Return the selector payload string sent over TCP to the Gopher server."""
        if self._query is not None:
            return f"{self._selector}\t{self._query}\r\n"
        return f"{self._selector}\r\n"

    @property
    def request_bytes(self) -> bytes:
        """Return selector payload bytes sent over TCP to the Gopher server."""
        return self.request_string.encode("utf-8")

    def replace(
        self,
        *,
        host: str | _UnsetType = _UNSET,
        port: int | _UnsetType = _UNSET,
        item_type: str | _UnsetType = _UNSET,
        selector: str | _UnsetType = _UNSET,
        query: str | None | _UnsetType = _UNSET,
    ) -> Self:
        """Create a new GopherURI by replacing specific parts of this URI.

        Args:
            host: The new hostname, or _UNSET to keep current host.
            port: The new port number, or _UNSET to keep current port.
            item_type: The new item type character, or _UNSET to keep current.
            selector: The new selector, or _UNSET to keep current.
            query: The new query string, None to clear, or _UNSET to keep current.

        Returns:
            A new GopherURI instance with updated components.

        Raises:
            URIError: If the resulting URI is invalid.
        """
        new_host = self._host if isinstance(host, _UnsetType) else host
        new_port = self._port if isinstance(port, _UnsetType) else port
        new_item_type = (
            self._item_type if isinstance(item_type, _UnsetType) else item_type
        )
        new_selector = self._selector if isinstance(selector, _UnsetType) else selector

        if isinstance(query, _UnsetType):
            new_query = self._query
        else:
            new_query = quote(query, safe="~()*!.'") if query is not None else None

        port_str = f":{new_port}" if new_port != GOPHER_DEFAULT_PORT else ""
        query_str = f"?{new_query}" if new_query is not None else ""
        selector_str = quote(new_selector)
        new_uri_str = f"{GOPHER_PREFIX}{new_host}{port_str}/{new_item_type}{selector_str}{query_str}"
        return self.__class__(new_uri_str)

    def with_host(self, host: str) -> Self:
        """Return a new GopherURI with the host replaced."""
        return self.replace(host=host)

    def with_port(self, port: int) -> Self:
        """Return a new GopherURI with the port replaced."""
        return self.replace(port=port)

    def with_item_type(self, item_type: str) -> Self:
        """Return a new GopherURI with the item type replaced."""
        return self.replace(item_type=item_type)

    def with_selector(self, selector: str) -> Self:
        """Return a new GopherURI with the selector replaced."""
        return self.replace(selector=selector)

    def with_query(self, query: str | None) -> Self:
        """Return a new GopherURI with the query parameter replaced or cleared."""
        return self.replace(query=query)

    @property
    def without_query(self) -> Self:
        """Return a new GopherURI with the query parameter removed."""
        return self.with_query(None)

    @property
    def parent(self) -> Self:
        """Return a GopherURI representing the parent directory of this URI's selector path."""
        parent_path = str(Path(self._selector).parent)
        new_selector = "" if parent_path == "." else parent_path
        return self.without_query.with_selector(new_selector)

    @property
    def root(self) -> Self:
        """Return a GopherURI representing the root directory of this URI's host."""
        return self.without_query.with_item_type(DEFAULT_ITEM_TYPE).with_selector("")

    def resolve(self, relative_uri: str) -> Self:
        """Resolve a relative URI string against this URI as a base.

        Args:
            relative_uri: The relative or absolute target URI string.

        Returns:
            A new GopherURI representing the resolved target.

        Raises:
            URIError: If resolution fails or target is invalid.
        """
        base_str = str(self)
        base_http = base_str.replace(GOPHER_PREFIX, "https://", 1)

        relative_cleaned = _normalise_scheme(relative_uri.strip())
        relative_http = relative_cleaned
        if relative_cleaned.startswith(GOPHER_PREFIX):
            relative_http = "https://" + relative_cleaned.removeprefix(GOPHER_PREFIX)

        try:
            resolved_http = urljoin(base_http, relative_http)
            resolved_gopher = resolved_http.replace("https://", GOPHER_PREFIX, 1)
            return self.__class__(resolved_gopher)
        except Exception as e:
            raise URIError(
                f"Failed to resolve relative URI '{relative_uri}' against base '{base_str}': {e}"
            ) from e

    @cached_property
    def bytes_left(self) -> int:
        """The number of bytes left before reaching the maximum URI length."""
        return max(0, self.MAXIMUM_LENGTH - len(self))

    @cached_property
    def is_too_long(self) -> bool:
        """Is the URI too long to be valid?"""
        return len(self) > self.MAXIMUM_LENGTH

    def __str__(self) -> str:
        port_str = f":{self._port}" if self._port != GOPHER_DEFAULT_PORT else ""
        query_str = f"?{quote(self._query)}" if self._query is not None else ""
        selector_quoted = quote(self._selector)
        return f"{GOPHER_PREFIX}{self._host}{port_str}/{self._item_type}{selector_quoted}{query_str}"

    def __repr__(self) -> str:
        return f"{self.__class__.__name__}('{self}')"

    def __eq__(self, other: object) -> bool:
        if isinstance(other, str):
            try:
                other = GopherURI(other)
            except URIError:
                return False
        if not isinstance(other, GopherURI):
            return NotImplemented
        return (
            self.scheme == other.scheme
            and self.host == other.host
            and self.port == other.port
            and self.item_type == other.item_type
            and self.selector == other.selector
            and self.query == other.query
        )

    def __hash__(self) -> int:
        return hash(
            (
                self._scheme,
                self._host,
                self._port,
                self._item_type,
                self._selector,
                self._query,
            )
        )

    def __len__(self) -> int:
        return len(str(self))


### uri.py ends here
