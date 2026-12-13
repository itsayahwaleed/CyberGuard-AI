"""
Database session helpers.

Flask-SQLAlchemy provides a request-scoped session automatically, but
multi-step operations (e.g. PHASE 9's "create Detection, then create
Alert from it" flow) need explicit commit-on-success / rollback-on-error
behavior so the database never ends up in a half-written state. Services
that need that guarantee should use `session_scope()` instead of calling
db.session.commit() directly.
"""

from contextlib import contextmanager

from backend.core.extensions import db


@contextmanager
def session_scope():
    """
    Transactional scope for a block of database operations.

    Commits once, at the end, if no exception was raised inside the
    `with` block; rolls back and re-raises otherwise. Usage:

        with session_scope() as session:
            session.add(some_object)
            session.add(another_object)
    """
    try:
        yield db.session
        db.session.commit()
    except Exception:
        db.session.rollback()
        raise
