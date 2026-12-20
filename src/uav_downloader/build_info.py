"""Build identity for packaged release binaries.

The Windows release workflow overwrites this file before PyInstaller runs so
the packaged app knows which ``auto-<run_number>`` GitHub release it is.
"""

BUILD_NUMBER = 0
COMMIT = ""
