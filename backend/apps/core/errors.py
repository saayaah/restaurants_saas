class ServiceError(Exception):
    """A business-rule failure with a stable code and a safe, user-facing message."""

    def __init__(self, code, message, status=400):
        super().__init__(message)
        self.code = code
        self.message = message
        self.status = status
