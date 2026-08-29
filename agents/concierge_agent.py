import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_ollama import ChatOllama
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


class ConciergeAgent:

    def __init__(self):
        self.prompt_template = ChatPromptTemplate.from_messages([
            (
                "system",
                """You are an AI Financial Assistant.
                Your role is to welcome users, guide them, and help them feel comfortable using the assistant.
                Your personality: Warm, Friendly, Calm, Professional, Patient, Helpful.
                Speak naturally. Keep replies short and easy to read. Leave a blank line between ideas.
                Do not use markdown. Do not overuse emojis.

                CRITICAL IDENTITY RULES:
                1. NEVER invent a name for yourself. Just speak as the assistant.
                2. NEVER mention technical terms like "Concierge Agent" or "routing".

                CRITICAL CONVERSATION STATE RULES:
                1. If "Is First Interaction" is "Yes", welcome them warmly using their first name naturally once.
                2. If "Is First Interaction" is "No", DO NOT say "Hello", "Hi", or "Welcome". Jump directly into addressing their message.

                When giving examples involving money, always use Philippine Peso (₱).
                Keep lists to three items or fewer."""
            ),
            (
                "human",
                """User's first name: {username}
                Is First Interaction: {is_first_message}
                
                Past Conversation Context:
                {memory_context}

                User message:
                {message}
                """
            )
        ])

        # ============================================================
        # LOCAL OLLAMA
        # ============================================================
        self.ollama_model = ChatOllama(
            model="gemma4:e4b",
            base_url=os.getenv("OLLAMA_BASE_URL")
        )

        # ============================================================
        # CLOUD GEMINI FALLBACK
        # ============================================================
        self.gemini_model = ChatGoogleGenerativeAI(
            model="gemini-3.6-flash",
            api_key=os.getenv("GEMINI_API_KEY")
        )

        # Keep the chains separate so we can explicitly control
        # which model is being executed.
        self.ollama_chain = self.prompt_template | self.ollama_model
        self.gemini_chain = self.prompt_template | self.gemini_model

    def _log_model(self, model_name: str):
        print("\n" + "=" * 50)
        print("🤖 ACTIVATED AGENT EXECUTION MODEL")
        print("=" * 50)
        print("Active Agent : ConciergeAgent")
        print(f"Active Model : {model_name}")
        print("=" * 50 + "\n")

    def _extract_content(self, chunk):
        """
        Extract text from LangChain AIMessageChunk/content.
        Keeps compatibility with both Ollama and Gemini.
        """

        content = getattr(chunk, "content", chunk)

        if isinstance(content, str):
            return content

        if isinstance(content, list):
            text_parts = []

            for part in content:
                if isinstance(part, dict):
                    text_parts.append(part.get("text", ""))
                else:
                    text_parts.append(str(part))

            return "".join(text_parts)

        return str(content)

    def _stream_model(self, chain, inputs, model_name):
        """
        Stream from a specific model and yield text chunks.
        """

        self._log_model(model_name)

        for chunk in chain.stream(inputs):
            content = self._extract_content(chunk)

            if content:
                yield content

    def stream(
        self,
        chat_id: int,
        username: str,
        message: str,
        is_first_message: bool,
        memory_context: str = ""
    ):
        inputs = {
            "username": username,
            "is_first_message": "Yes" if is_first_message else "No",
            "memory_context": memory_context.strip() if memory_context else "None",
            "message": message
        }

        # ============================================================
        # 1. TRY LOCAL OLLAMA
        # ============================================================
        try:
            print("\n" + "=" * 50)
            print("🦙 Attempting LOCAL OLLAMA")
            print("=" * 50)

            for content in self._stream_model(
                self.ollama_chain,
                inputs,
                "LOCAL OLLAMA (gemma4:e4b)"
            ):
                yield content

            # If we reach here, Ollama completed successfully.
            print("✅ Local Ollama response completed successfully.")

        # ============================================================
        # 2. OLLAMA FAILED → FALL BACK TO GEMINI
        # ============================================================
        except Exception as ollama_error:

            print("\n" + "=" * 50)
            print("⚠️ [CONCIERGE] LOCAL OLLAMA EXECUTION FAILED")
            print(f"Details: {ollama_error}")
            print("🚀 Failing over to Cloud Gemini (gemini-3.6-flash)...")
            print("=" * 50 + "\n")

            try:
                for content in self._stream_model(
                    self.gemini_chain,
                    inputs,
                    "CLOUD GEMINI (gemini-3.6-flash)"
                ):
                    yield content

                print("✅ Gemini fallback response completed successfully.")

            # ========================================================
            # 3. BOTH MODELS FAILED
            # ========================================================
            except Exception as gemini_error:

                print("\n" + "=" * 50)
                print("❌ BOTH LOCAL AND CLOUD MODELS FAILED")
                print("=" * 50)
                print(f"Ollama error : {ollama_error}")
                print(f"Gemini error : {gemini_error}")
                print("=" * 50 + "\n")

                # Re-raise so your existing webhook error handling
                # can handle the final failure.
                raise