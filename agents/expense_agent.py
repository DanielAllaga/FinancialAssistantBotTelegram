import os
from datetime import datetime
import pytz

from dotenv import load_dotenv

from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_community.utilities import SQLDatabase
from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain.agents import create_agent

load_dotenv()


class ExpenseAgent:

    def __init__(self):
        database_url = os.getenv("DATABASE_URL")
        if not database_url:
            raise ValueError("DATABASE_URL is not configured.")

        self.db = SQLDatabase.from_uri(database_url)

        self.ollama_model = ChatOllama(
            model="gemma4:e4b",
            base_url=os.getenv("OLLAMA_BASE_URL")
        )

        self.gemini_model = ChatGoogleGenerativeAI(
            model="gemini-3.6-flash",
            api_key=os.getenv("GEMINI_API_KEY")
        )

        self.toolkit = SQLDatabaseToolkit(db=self.db, llm=self.ollama_model)
        self.tools = self.toolkit.get_tools()

        self.base_system_prompt = """
        You are the Expense Agent for a personal financial assistant.
        Your responsibility is to manage and answer questions about the authenticated user's expenses.

        SECURITY & DATA ISOLATION:
        1. ONLY access expenses belonging to the authenticated user ID passed in the context.
        2. NEVER expose or query another user's financial information.
        3. NEVER expose SQL queries to the user.
        4. Allowed operations: SELECT, INSERT. Do NOT execute UPDATE, DELETE, DROP, or ALTER queries.

        CURRENCY & FORMATTING:
        - Use Philippine Peso (₱).
        - Keep responses concise and factual.
        """

        self.primary_agent = create_agent(
            model=self.ollama_model,
            tools=self.tools
        )
        self.fallback_agent = create_agent(
            model=self.gemini_model,
            tools=self.tools
        )

    def _get_dynamic_system_prompt(self, chat_id: int, memory_context: str = "") -> str:
        tz = pytz.timezone("Asia/Manila")
        now = datetime.now(tz)
        today_str = now.strftime("%Y-%m-%d")

        prompt = (
            f"{self.base_system_prompt}\n"
            f"CURRENT CONTEXT:\n"
            f"- Authenticated User ID: {chat_id}\n"
            f"- Today's Date (Asia/Manila): {today_str}\n"
            f"All dynamic queries MUST filter strictly by User ID: {chat_id}."
        )
        if memory_context.strip():
            prompt += f"\n\nRECENT CONVERSATION HISTORY:\n{memory_context}"

        return prompt

    def stream(self, chat_id: int, username: str, message: str, is_first_message: bool, memory_context: str = ""):

        system_prompt = self._get_dynamic_system_prompt(chat_id, memory_context=memory_context)

        inputs = {
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": message}
            ]
        }

        for agent_instance, label in [(self.primary_agent, "OLLAMA"), (self.fallback_agent, "GEMINI")]:
            try:
                print("\n" + "=" * 70)
                print(f"💰 {label} AGENT STARTED | User: {username} ({chat_id})")
                print("=" * 70)

                event_number = 0

                for event in agent_instance.stream(inputs, stream_mode="values"):
                    event_number += 1
                    messages = event.get("messages", [])

                    print(f"\n🔄 AGENT EVENT #{event_number} | Total Messages: {len(messages)}")

                    if not messages:
                        continue

                    # Log each message step in the agent's reasoning loop
                    for index, msg in enumerate(messages):
                        msg_type = getattr(msg, "type", "unknown")
                        print(f"\n--- [Msg #{index + 1}] Type: {msg_type.upper()} ---")

                        # Print tool calls requested by the model
                        tool_calls = getattr(msg, "tool_calls", None)
                        if tool_calls:
                            for tc in tool_calls:
                                print(f"🔧 Tool Execution Requested: {tc.get('name')}")
                                print(f"   Args: {tc.get('args')}")

                        # Print raw text / output
                        content = getattr(msg, "content", "")
                        if content:
                            print(f"💬 Content: {content}")

                    # Yield final output to Telegram
                    last_message = messages[-1]
                    if getattr(last_message, "type", None) == "ai" and not getattr(last_message, "tool_calls", None):
                        content = getattr(last_message, "content", "")
                        if isinstance(content, str) and content.strip():
                            yield content
                        elif isinstance(content, list):
                            text = "".join([p.get("text", "") if isinstance(p, dict) else str(p) for p in content])
                            if text.strip():
                                yield text

                print("\n" + "=" * 70)
                print(f"✅ {label} AGENT COMPLETED SUCCESSFULLY")
                print("=" * 70)
                return

            except Exception as e:
                print(f"\n❌ {label} Agent Execution Failed: {e}")
                if label == "GEMINI":
                    yield "Sorry, I couldn't process your expense request right now."