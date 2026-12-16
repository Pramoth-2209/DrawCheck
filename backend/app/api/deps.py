"""Shared FastAPI dependencies.

Auth will be added here in a later module; routers already depend on this
module so the change stays in one place.
"""

from app.db.session import get_db

__all__ = ["get_db"]
