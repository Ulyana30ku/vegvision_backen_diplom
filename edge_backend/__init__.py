"""Edge backend package (minimal MVP).

This module contains lightweight components for edge capture and reliable delivery
to the central backend. For now it reuses some integration helpers from `app.integrations`.
"""

__all__ = ["run", "worker", "queue", "storage", "sender"]
