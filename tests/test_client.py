"""Tests for port70 Client and network requests."""

import asyncio
from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from port70.client import Client
from port70.exceptions import ConnectionError, TimeoutError


@pytest_asyncio.fixture
async def mock_gopher_server() -> AsyncGenerator[tuple[str, int, list[bytes]], None]:
    """Spin up a dummy in-memory TCP Gopher server for testing."""
    received_requests: list[bytes] = []

    async def handle_client(
        reader: asyncio.StreamReader, writer: asyncio.StreamWriter
    ) -> None:
        data = await reader.readuntil(b"\n")
        received_requests.append(data)

        if b"slow" in data:
            await asyncio.sleep(0.5)

        writer.write(b"iWelcome to test gopher server\tfake\t(NULL)\t0\r\n.\r\n")
        await writer.drain()
        writer.close()
        await writer.wait_closed()

    server = await asyncio.start_server(handle_client, "127.0.0.1", 0)
    host, port = server.sockets[0].getsockname()

    yield host, port, received_requests

    server.close()
    await server.wait_closed()


@pytest.mark.asyncio
async def test_client_request_success(
    mock_gopher_server: tuple[str, int, list[bytes]],
) -> None:
    host, port, received = mock_gopher_server
    url = f"gopher://{host}:{port}/1"

    async with Client() as client:
        res = await client.request(url)

    assert res.item_type == "1"
    assert len(res.lines) == 1
    assert "iWelcome to test gopher server" in res.lines[0]
    assert received == [b"\r\n"]


@pytest.mark.asyncio
async def test_client_request_with_query(
    mock_gopher_server: tuple[str, int, list[bytes]],
) -> None:
    host, port, received = mock_gopher_server
    url = f"gopher://{host}:{port}/7/search"

    async with Client() as client:
        res = await client.request(url, query_terms="python")
    assert res.is_text
    assert received == [b"/search\tpython\r\n"]


@pytest.mark.asyncio
async def test_client_connection_error() -> None:
    url = "gopher://127.0.0.1:59999/0/test"
    async with Client(timeout=2.0) as client:
        with pytest.raises(ConnectionError):
            await client.request(url)


@pytest.mark.asyncio
async def test_client_timeout_error(
    mock_gopher_server: tuple[str, int, list[bytes]],
) -> None:
    host, port, _ = mock_gopher_server
    url = f"gopher://{host}:{port}/0/slow"

    async with Client(timeout=0.05) as client:
        with pytest.raises(TimeoutError):
            await client.request(url)
