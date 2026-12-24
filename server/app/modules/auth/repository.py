import uuid
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.modules.auth.models import LoginSession


class SessionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add(self, session: LoginSession) -> LoginSession:
        self.db.add(session)
        self.db.flush()
        return session

    def get(
        self, session_id: uuid.UUID, *, for_update: bool = False
    ) -> LoginSession | None:
        query = select(LoginSession).where(LoginSession.id == session_id)
        if for_update:
            # Two refreshes of the same session must run one after the other.
            query = query.with_for_update().execution_options(populate_existing=True)
        return self.db.scalar(query)

    def is_active(self, session_id: uuid.UUID, now: datetime) -> bool:
        query = select(LoginSession.id).where(
            LoginSession.id == session_id,
            LoginSession.revoked_at.is_(None),
            LoginSession.expires_at > now,
        )
        return self.db.scalar(query) is not None

    def revoke(self, session_id: uuid.UUID, now: datetime) -> None:
        self.db.execute(
            update(LoginSession)
            .where(LoginSession.id == session_id, LoginSession.revoked_at.is_(None))
            .values(revoked_at=now)
        )

    def revoke_all(
        self, user_id: uuid.UUID, now: datetime, *, except_id: uuid.UUID | None = None
    ) -> None:
        query = update(LoginSession).where(
            LoginSession.user_id == user_id, LoginSession.revoked_at.is_(None)
        )
        if except_id is not None:
            query = query.where(LoginSession.id != except_id)
        self.db.execute(query.values(revoked_at=now))
