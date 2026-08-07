"""An async-first, fully-typed client library for the Gopher protocol (RFC 1436 / RFC 4266)."""

##############################################################################
# Python imports.
from importlib.metadata import version

##############################################################################
# Main library information.
__author__ = "Dave Pearson"
__copyright__ = "Copyright 2026, Dave Pearson"
__credits__ = ["Dave Pearson"]
__maintainer__ = "Dave Pearson"
__email__ = "davep@davep.org"
__version__: str = version("port70")
__licence__ = "MIT"

##############################################################################
# Local imports.
from .client import DEFAULT_TIMEOUT, Client
from .exceptions import (
    ConnectionError,
    Port70Error,
    ProtocolError,
    ResponseError,
    TimeoutError,
    URIError,
)
from .response import Response
from .uri import (
    DEFAULT_ITEM_TYPE,
    GOPHER_DEFAULT_PORT,
    GOPHER_PREFIX,
    GOPHER_SCHEME,
    GopherURI,
)

##############################################################################
# Exports.
__all__ = [
    "DEFAULT_ITEM_TYPE",
    "DEFAULT_TIMEOUT",
    "GOPHER_DEFAULT_PORT",
    "GOPHER_PREFIX",
    "GOPHER_SCHEME",
    "Client",
    "ConnectionError",
    "GopherURI",
    "Port70Error",
    "ProtocolError",
    "Response",
    "ResponseError",
    "TimeoutError",
    "URIError",
]


### __init__.py ends here
