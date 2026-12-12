"""The error that a command reports as a message instead of a traceback."""


class BlogError(Exception):
    """An expected failure. Its message is for the person who ran the command."""
