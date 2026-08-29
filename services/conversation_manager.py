from sqlalchemy.orm import Session

from services.conversation_memory import ConversationMemoryService

"""
Its only job is deciding:

/start → new session
normal message → existing session

"""
class ConversationManager:

    def __init__(self, db: Session):
        self.memory = ConversationMemoryService(db)

    def get_session(
        self,
        chat_id: int,
        is_first_message: bool
    ):
        if is_first_message:
            return self.memory.start_new_session(chat_id)

        return self.memory.get_or_create_session(chat_id)