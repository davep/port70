"""Exception hierarchy for the port70 Gopher client library."""


##############################################################################
class Port70Error(Exception):
    """Base exception class for all port70 errors."""


##############################################################################
class URIError(Port70Error):
    """Exception raised when a Gopher URI is invalid or parsing fails."""


##############################################################################
class ConnectionError(Port70Error):
    """Exception raised when a network connection to a Gopher server fails."""


##############################################################################
class TimeoutError(Port70Error):
    """Exception raised when a network operation times out."""


##############################################################################
class ProtocolError(Port70Error):
    """Exception raised when a Gopher protocol error occurs."""


##############################################################################
class ResponseError(Port70Error):
    """Exception raised when processing a Gopher response fails."""


### exceptions.py ends here
