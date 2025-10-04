"""
Compatibility shim for the removed standard library module 'aifc' on Python 3.13+
This module provides minimal placeholders so packages that import 'aifc'
(e.g., SpeechRecognition) can still import successfully. It does NOT implement
actual AIFF reading. Any attempt to use 'open' will raise NotImplementedError.
"""

class Error(Exception):
    pass

def open(*args, **kwargs):  # noqa: D401
    """Placeholder for aifc.open; not implemented in this shim."""
    raise NotImplementedError(
        "aifc module is not available on Python 3.13+. This project does not "
        "support reading AIFF files."
    )
