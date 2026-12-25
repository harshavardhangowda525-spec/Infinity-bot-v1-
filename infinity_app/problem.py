class Problem(Exception):
    """An error with a message the user can read."""

    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status
