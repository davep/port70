"""Async Gopher protocol client implementation."""

##############################################################################
# Python imports.
import asyncio
import builtins
import time
from contextlib import suppress
from typing import Final, Self

##############################################################################
# Local imports.
from .exceptions import ConnectionError, TimeoutError, URIError
from .response import Response
from .uri import GopherURI

##############################################################################
DEFAULT_TIMEOUT: Final[float] = 30.0
"""Default timeout in seconds for Gopher network operations."""


##############################################################################
class Client:
    """An asynchronous client for the Gopher protocol (RFC 1436 / RFC 4266)."""

    def __init__(
        self,
        *,
        timeout: float | None = DEFAULT_TIMEOUT,
        encoding: str = "utf-8",
    ) -> None:
        """Initialise a Gopher client instance.

        Args:
            timeout: Default timeout in seconds for requests, or None for no timeout.
            encoding: Default character encoding for response text.
        """
        self._timeout: float | None = timeout
        """Default timeout in seconds for network operations."""

        self._encoding: str = encoding
        """Default text encoding for decoding responses."""

    @property
    def timeout(self) -> float | None:
        """The default timeout in seconds for requests."""
        return self._timeout

    @property
    def encoding(self) -> str:
        """The default character encoding for decoding responses."""
        return self._encoding

    async def request(
        self,
        query: str | GopherURI,
        *,
        query_terms: str | None = None,
        timeout: float | None = None,
        encoding: str | None = None,
    ) -> Response:
        """Send a Gopher request to a server.

        Args:
            query: Either a Gopher target string (e.g. 'gopher://example.com/1') or a GopherURI.
            query_terms: Optional search query string override for search requests.
            timeout: Optional timeout override in seconds for this request.
            encoding: Optional character encoding override for decoding the response.

        Returns:
            A Response instance containing the server output and URI metadata.

        Raises:
            URIError: If the query string cannot be parsed as a valid Gopher URI.
            ConnectionError: If network connection to the server fails.
            TimeoutError: If the request times out.
        """
        if isinstance(query, GopherURI):
            gopher_uri = query
        elif isinstance(query, str):
            gopher_uri = GopherURI.from_string(query)
        else:
            raise URIError(f"Expected str or GopherURI, got {type(query).__name__}")

        if query_terms is not None:
            gopher_uri = gopher_uri.with_query(query_terms)

        effective_timeout = timeout if timeout is not None else self._timeout
        effective_encoding = encoding if encoding is not None else self._encoding

        host = gopher_uri.host
        port = gopher_uri.port
        command_bytes = gopher_uri.request_bytes

        start_time = time.monotonic()
        try:
            if effective_timeout is not None and effective_timeout > 0:
                async with asyncio.timeout(effective_timeout):
                    raw_bytes = await self._send_and_receive(host, port, command_bytes)
            else:
                raw_bytes = await self._send_and_receive(host, port, command_bytes)
        except (TimeoutError, builtins.TimeoutError) as error:
            elapsed = time.monotonic() - start_time
            raise TimeoutError(
                f"Request to {host}:{port} timed out after {elapsed:.2f}s"
            ) from error
        except ConnectionError:
            raise
        except Exception as error:
            raise ConnectionError(
                f"Failed to connect to {host}:{port}: {error}"
            ) from error

        return Response(
            uri=gopher_uri, raw_bytes=raw_bytes, encoding=effective_encoding
        )

    async def _send_and_receive(self, host: str, port: int, payload: bytes) -> bytes:
        """Open TCP connection, send payload, and read response to EOF."""
        try:
            reader, writer = await asyncio.open_connection(host, port)
        except Exception as error:
            raise ConnectionError(
                f"Failed to connect to {host}:{port}: {error}"
            ) from error

        try:
            writer.write(payload)
            await writer.drain()

            chunks: list[bytes] = []
            while True:
                chunk = await reader.read(4096)
                if not chunk:
                    break
                chunks.append(chunk)
            return b"".join(chunks)
        except Exception as error:
            raise ConnectionError(
                f"Error reading response from {host}:{port}: {error}"
            ) from error
        finally:
            writer.close()
            with suppress(Exception):
                await writer.wait_closed()

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self, exc_type: object, exc_val: object, exc_tb: object
    ) -> None:
        pass


### client.py ends here
