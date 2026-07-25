"""Command-line interface entry point for the port70 Gopher client."""

##############################################################################
# Future imports.
from __future__ import annotations

##############################################################################
# Python imports.
import argparse
import asyncio
import sys

##############################################################################
# Local imports.
from .client import DEFAULT_TIMEOUT, Client
from .exceptions import ConnectionError, Port70Error, TimeoutError, URIError
from .uri import GopherURI


##############################################################################
def parse_args() -> argparse.Namespace:
    """Parse command-line arguments.

    Args:
        args: Sequence of command-line argument strings, or None for sys.argv[1:].

    Returns:
        The parsed Namespace object.
    """
    parser = argparse.ArgumentParser(
        prog="port70",
        description="Async Gopher protocol client (RFC 1436 / RFC 4266).",
    )
    parser.add_argument(
        "target",
        nargs="?",
        default="gopher://gopher.floodgap.com/",
        help="Target Gopher URI string (default: gopher://gopher.floodgap.com/).",
    )
    parser.add_argument(
        "-q",
        "--query",
        default=None,
        help="Search query terms for item type 7 (search) requests.",
    )
    parser.add_argument(
        "-p",
        "--port",
        type=int,
        default=None,
        help="Override TCP port number.",
    )
    parser.add_argument(
        "-t",
        "--timeout",
        type=float,
        default=DEFAULT_TIMEOUT,
        help="Network timeout in seconds (default: 30.0).",
    )
    parser.add_argument(
        "-e",
        "--encoding",
        default="utf-8",
        help="Text encoding for response (default: utf-8).",
    )
    parser.add_argument(
        "-r",
        "--raw",
        action="store_true",
        help="Output raw binary response content to stdout.",
    )
    return parser.parse_args()


##############################################################################
async def run_cli(
    target: str,
    query: str | None,
    port: int | None,
    timeout: float,
    encoding: str,
    raw: bool,
) -> int:
    """Execute the Gopher CLI request asynchronously.

    Args:
        target: Target Gopher URI string.
        query: Optional search query string.
        port: Optional TCP port override.
        timeout: Network timeout in seconds.
        encoding: Response text encoding.
        raw: True to output raw binary response.

    Returns:
        Exit code integer (0 for success, 1 for error).
    """
    try:
        uri = GopherURI.from_string(target)
        if query is not None:
            uri = uri.with_query(query)
        if port is not None:
            uri = uri.with_port(port)

        async with Client(timeout=timeout, encoding=encoding) as client:
            response = await client.request(uri)
            if raw:
                sys.stdout.buffer.write(response.content)
            else:
                sys.stdout.write(response.text)
                if response.text and not response.text.endswith("\n"):
                    sys.stdout.write("\n")
            sys.stdout.flush()
            return 0
    except (URIError, ConnectionError, TimeoutError, Port70Error) as e:
        sys.stderr.write(f"port70: error: {e}\n")
        return 1
    except Exception as e:  # noqa: BLE001
        sys.stderr.write(f"port70: unexpected error: {e}\n")
        return 1


##############################################################################
def main() -> None:
    """Main entry point for the port70 command-line client."""
    parsed = parse_args()
    try:
        exit_code = asyncio.run(
            run_cli(
                target=parsed.target,
                query=parsed.query,
                port=parsed.port,
                timeout=parsed.timeout,
                encoding=parsed.encoding,
                raw=parsed.raw,
            )
        )
        sys.exit(exit_code)
    except KeyboardInterrupt:
        sys.stderr.write("\nport70: interrupted\n")
        sys.exit(130)


##############################################################################
if __name__ == "__main__":
    main()

### __main__.py ends here
