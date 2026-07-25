"""Response object for port70."""

##############################################################################
# Python imports.
from dataclasses import dataclass

##############################################################################
# Local imports.
from .uri import GopherURI


##############################################################################
@dataclass
class Response:
    """Represents a response received from a Gopher server."""

    uri: GopherURI
    """The requested Gopher URI."""
    raw_bytes: bytes
    """Raw bytes received from the server."""
    encoding: str = "utf-8"
    """Encoding used to decode text (default: 'utf-8')."""

    @property
    def content(self) -> bytes:
        """Raw response bytes."""
        return self.raw_bytes

    @property
    def text(self) -> str:
        """Response content decoded as text."""
        try:
            return self.raw_bytes.decode(self.encoding)
        except UnicodeDecodeError:
            return self.raw_bytes.decode(self.encoding, errors="replace")

    @property
    def lines(self) -> list[str]:
        """Response text split into lines."""
        text = self.text
        lines = text.splitlines()
        if lines and lines[-1] == ".":
            return lines[:-1]
        return lines

    @property
    def item_type(self) -> str:
        """Gopher item type of the request."""
        return self.uri.item_type

    @property
    def is_text(self) -> bool:
        """True if the item type represents text content (text, menu, search)."""
        return self.item_type in {"0", "1", "7", "h"}

    def __repr__(self) -> str:
        return f"<Response [URI: {self.uri}] {len(self.raw_bytes)} bytes>"


### response.py ends here
