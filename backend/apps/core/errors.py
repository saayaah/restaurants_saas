class ServiceError(Exception):
    """A business-rule failure with a stable code and a safe, user-facing message.

    Optional details are returned to the caller (for example, a list of cart problems).
    Never put secrets or personal data in details.
    """

    def __init__(self, code, message, status=400, details=None):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
        self.details = details
