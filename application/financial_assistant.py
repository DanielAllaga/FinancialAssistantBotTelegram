from database.connection import SessionLocal
from services.conversation_memory import ConversationMemoryService
from agents.supervisor_agent import SupervisorAgent
from context.agent_execution_context import AgentExecutionContext


class FinancialAssistant:

    def __init__(self):
        self.supervisor = SupervisorAgent()

    def process(
        self,
        chat_id: int,
        username: str,
        message: str,
        is_first_message: bool,
    ):
        db = SessionLocal()

        try:
            memory_service = ConversationMemoryService(db)

            if is_first_message:
                session = memory_service.start_new_session(chat_id)
            else:
                session = memory_service.get_or_create_session(chat_id)

            memory_context = memory_service.get_memory(session)
            execution_context = AgentExecutionContext()

            db.commit()

            print("\n" + "=" * 50)
            print("🧠 CONVERSATION SESSION")
            print("=" * 50)
            print(f"Chat ID     : {chat_id}")
            print(f"Session ID  : {session.id}")
            print(f"New Session : {is_first_message}")
            print(f"Memory      : {memory_context}")
            print("=" * 50 + "\n")

            raw_chunks = []

            for chunk in self.supervisor.stream(
                chat_id=chat_id,
                username=username,
                message=message,
                is_first_message=is_first_message,
                memory_context=memory_context,
                execution_context=execution_context
            ):
                raw_chunks.append(str(chunk))

                # Continue streaming to Telegram
                yield chunk

            assistant_response = "".join(raw_chunks)


            print("\n" + "=" * 50)
            print("💾 SAVING CONVERSATION MEMORY")
            print("=" * 50)
            print(f"🤖 Agent Used: {execution_context.selected_agent}")
            print(f"User      : {message}")
            print(f"Assistant : {assistant_response}")
            print("=" * 50 + "\n")

            memory_service.save_message(
                session=session,
                role="user",
                content=message
            )

            memory_service.save_message(
                session=session,
                role="assistant",
                content=assistant_response
            )

            memory_service.update_conversation_memory(
                session=session,
                user_message=message,
                assistant_response=assistant_response,
                agent=execution_context.selected_agent
            )

            db.commit()

        except Exception:
            db.rollback()
            raise

        finally:
            db.close()