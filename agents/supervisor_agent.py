import os
import json
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate
from schemas.supervisor import SupervisorResponse
from agents.concierge_agent import ConciergeAgent
from agents.expense_agent import ExpenseAgent
from agents.communicator_agent import CommunicatorAgent
from context.agent_execution_context import AgentExecutionContext

load_dotenv()


class SupervisorAgent:

    def __init__(self):
        self.agents = {
            "ConciergeAgent": ConciergeAgent(),
            "ExpenseAgent": ExpenseAgent(),
        }
        self.communicator = CommunicatorAgent()

        self.last_selected_agent = None

        self.prompt_template = ChatPromptTemplate.from_messages([
            ("system", """
                You are the Supervisor Agent for an AI Financial Assistant.

                Your only responsibility is to determine which specialized
                agent should handle the user's request.

                Available agents:
                - ConciergeAgent
                - ExpenseAgent

                ROUTING RULES:

                1. ConciergeAgent

                Route to ConciergeAgent when the user:
                - Says hello
                - Uses /start
                - Asks what the assistant can do
                - Is confused about how to use the assistant
                - Asks general questions about the application

                2. ExpenseAgent

                Route to ExpenseAgent when the user wants to:
                - Add an expense
                - Record an expense
                - Log spending
                - Ask how much they spent
                - View expenses
                - Search expenses
                - Calculate spending
                - Analyze spending
                - Ask about spending by date
                - Ask about spending today
                - Ask about spending yesterday
                - Ask about spending this week
                - Ask about spending this month
                - Ask about spending by category
                - Find a previous expense
                - Modify an expense
                - Delete an expense

                IMPORTANT:

                Use the conversation memory when interpreting
                follow-up messages such as:
                - "what are those?"
                - "how about yesterday?"
                - "show me the first one"
                - "what about food?"

                Select exactly ONE agent.

                Do not answer the user's request.

                Your only responsibility is routing.

                CRITICAL OUTPUT FORMAT:

                Return ONLY a JSON object with the exact key 'agent'.

                Example:

                {{"agent": "ExpenseAgent"}}

                or:

                {{"agent": "ConciergeAgent"}}
            """),

            ("human", """
                Conversation Memory:
                {memory_context}

                Current User Message:
                {user_message}
            """)
        ])

        ollama_model = ChatOllama(
            model="gemma4:e4b",
            base_url=os.getenv("OLLAMA_BASE_URL")
        ).with_structured_output(SupervisorResponse, method="json_schema")

        gemini_model = ChatGoogleGenerativeAI(
            model="gemini-3.6-flash",
            api_key=os.getenv("GEMINI_API_KEY")
        ).with_structured_output(SupervisorResponse)

        self.runnable_model = ollama_model.with_fallbacks([gemini_model])

        def log_ollama_error(run_obj):
            if run_obj.error:
                print("\n" + "=" * 50)
                print("⚠️ [SUPERVISOR] LOCAL OLLAMA ROUTING FAILED")
                print(f"Details: {run_obj.error}")
                print("🚀 Failing over to Gemini (gemini-3.6-flash)...")
                print("=" * 50 + "\n")

        self.runnable_model = self.runnable_model.with_listeners(on_error=log_ollama_error)
        self.chain = self.prompt_template | self.runnable_model

    def stream(
            self,
            chat_id: int,
            username: str,
            message: str,
            is_first_message: bool,
            memory_context: dict,
            execution_context: AgentExecutionContext
    ):
        memory_context = memory_context or {}

        memory_text = json.dumps(
            memory_context,
            ensure_ascii=False,
            indent=2
        )

        try:

            result = self.chain.invoke({
                "user_message": message,
                "memory_context": memory_text
            })

            if hasattr(result, "agent"):
                raw_agent_name = str(result.agent)
            elif isinstance(result, dict):
                raw_agent_name = str(
                    result.get("agent", "ConciergeAgent")
                )
            else:
                raw_agent_name = "ConciergeAgent"

            clean_name = raw_agent_name.split(".")[-1].lower()

            if "expense" in clean_name:
                chosen_agent_name = "ExpenseAgent"
            elif "concierge" in clean_name:
                chosen_agent_name = "ConciergeAgent"
            else:
                chosen_agent_name = "ConciergeAgent"

            execution_context.selected_agent = chosen_agent_name

        except Exception as e:
            print(
                f"⚠️ Supervisor routing failed ({e}), "
                "defaulting to ConciergeAgent."
            )
            chosen_agent_name = "ConciergeAgent"

        print("\n" + "=" * 50)
        print("🎯 SUPERVISOR ROUTING DECISION")
        print("=" * 50)
        print(f"Chosen Agent: {chosen_agent_name}")
        print("=" * 50 + "\n")

        agent = (
                self.agents.get(chosen_agent_name)
                or self.agents.get("ConciergeAgent")
        )

        if not agent:
            raise RuntimeError(
                "No valid agent found to process request."
            )

        # Concierge can stream directly
        if chosen_agent_name == "ConciergeAgent":

            for chunk in agent.stream(
                    chat_id=chat_id,
                    username=username,
                    message=message,
                    is_first_message=is_first_message,
                    memory_context=memory_text
            ):
                yield chunk

            return

        # ExpenseAgent must finish first
        raw_chunks = []

        for chunk in agent.stream(
                chat_id=chat_id,
                username=username,
                message=message,
                is_first_message=is_first_message,
                memory_context=memory_text
        ):
            raw_chunks.append(str(chunk))

        raw_agent_response = "".join(raw_chunks)

        print("\n" + "=" * 50)
        print("🎨 COMMUNICATOR FORMATTING RESPONSE...")
        print("=" * 50)

        # IMPORTANT:
        # CommunicatorAgent must itself return a stream
        for chunk in self.communicator.format_response(
                user_message=message,
                raw_response=raw_agent_response
        ):
            yield chunk