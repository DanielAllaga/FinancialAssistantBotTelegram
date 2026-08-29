from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from database.models import (
    ConversationMessage,
    ConversationSession,
)


class ConversationMemoryService:

    def __init__(self, db_session: Session):
        self.db = db_session

    def get_active_session(
        self,
        user_id: int
    ) -> ConversationSession | None:

        statement = (
            select(ConversationSession)
            .where(
                ConversationSession.user_id == user_id,
                ConversationSession.is_active.is_(True)
            )
            .order_by(ConversationSession.id.desc())
            .limit(1)
        )

        return self.db.scalar(statement)

    def create_session(
        self,
        user_id: int
    ) -> ConversationSession:

        session = ConversationSession(
            user_id=user_id,
            is_active=True,
            memory_context={},
            started_at=datetime.now(timezone.utc),
            updated_at=datetime.now(timezone.utc)
        )

        self.db.add(session)
        self.db.flush()

        return session

    def get_or_create_session(
        self,
        user_id: int
    ) -> ConversationSession:

        session = self.get_active_session(user_id)

        if session:
            return session

        return self.create_session(user_id)

    def start_new_session(
        self,
        user_id: int
    ) -> ConversationSession:

        now = datetime.now(timezone.utc)

        self.db.execute(
            update(ConversationSession)
            .where(
                ConversationSession.user_id == user_id,
                ConversationSession.is_active.is_(True)
            )
            .values(
                is_active=False,
                ended_at=now,
                updated_at=now
            )
        )

        return self.create_session(user_id)

    def get_memory(
        self,
        session: ConversationSession
    ) -> dict:

        return session.memory_context or {}

    def update_memory(
        self,
        session: ConversationSession,
        memory_context: dict
    ) -> None:

        session.memory_context = memory_context
        session.updated_at = datetime.now(timezone.utc)

    def update_conversation_memory(
            self,
            session: ConversationSession,
            user_message: str,
            assistant_response: str,
            agent: str
    ) -> None:
        memory_context = {
            "last_agent": agent,
            "last_user_message": user_message,
            "last_response": assistant_response,
        }

        self.update_memory(
            session=session,
            memory_context=memory_context
        )

    def save_message(
        self,
        session: ConversationSession,
        role: str,
        content: str,
        agent: str | None = None
    ) -> None:

        message = ConversationMessage(
            session_id=session.id,
            role=role,
            content=content,
            agent=agent
        )

        self.db.add(message)