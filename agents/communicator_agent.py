import os
from dotenv import load_dotenv
from langchain_ollama import ChatOllama
from langchain_google_genai import ChatGoogleGenerativeAI
from langchain_core.prompts import ChatPromptTemplate

load_dotenv()


class CommunicatorAgent:

    def __init__(self):
        # Local Ollama model
        self.llm = ChatOllama(
            model="gemma4:e4b",
            base_url=os.getenv("OLLAMA_BASE_URL")
        )

        # Fallback cloud model
        self.fallback_llm = ChatGoogleGenerativeAI(
            model="gemini-3.6-flash",
            api_key=os.getenv("GEMINI_API_KEY")
        )

        self.system_prompt = """
        You are the Communicator Agent for a personal financial assistant.
        
        YOUR GOAL:
        Take raw, robotic expense report text or database operation confirmations, 
        and rewrite them into a friendly, natural, concise, and highly readable human message.
        
        RULES:
        1. PRESERVE ACCURACY: Never change numbers, amounts, dates, categories, or merchants.
        2. CURRENCY: Ensure Philippine Peso (₱) is formatted correctly (e.g., ₱250, ₱3,420.50).
        3. EMOJI USAGE: Use emojis sparingly—a maximum of 1 or 2 per response (e.g., 🍔, 📊). Never over-use them.
        4. NO ASTERISK BULLETS: Do NOT use asterisks (*) for bullet points or lists. Use plain text or standard bullet symbols (•) instead.
        5. TONAL STYLE: Conversational, warm, concise, and direct. 
        6. NO FLUFF: Keep it brief—avoid long greetings or filler conversational intros.
        
        Example Input: "Inserted 1 record. Amount 250, Merchant Jollibee, Date 2026-08-20."
        Example Output: "Got it! I've logged ₱250 spent at Jollibee for today. 🍔"
        
        Example Input: "Total sum for user 12345 in category food for current month is 3420.50."
        Example Output: "Here is your spending summary for this month:
        
        • Food & Dining: ₱3,420.50
        
        Looks like you're tracking well!"
        """

        self.prompt = ChatPromptTemplate.from_messages([
            ("system", self.system_prompt),
            ("user", "User's Original Request: {user_message}\nRaw System Output: {raw_response}")
        ])

        self.chain = self.prompt | self.llm
        self.fallback_chain = self.prompt | self.fallback_llm

    def format_response(self, user_message: str, raw_response: str) -> str:
        """Transforms a robotic expense output into a warm, clear human response."""

        # -------------------------------------------------------------
        # ACTIVATION LOGS
        # -------------------------------------------------------------
        print("\n" + "=" * 70)
        print("🎨 COMMUNICATOR AGENT ACTIVATED")
        print("=" * 70)
        print("📥 RAW INPUT FROM AGENT:")
        print("-" * 70)
        print(raw_response)
        print("-" * 70)

        if not raw_response or not raw_response.strip():
            print("⚠️ Raw response was empty. Skipping refinement.")
            print("=" * 70 + "\n")
            return "All set!"

        try:
            response = self.chain.invoke({
                "user_message": user_message,
                "raw_response": raw_response
            })
            formatted_text = response.content

            print("\n📤 FORMATTED OUTPUT FOR TELEGRAM:")
            print("-" * 70)
            print(formatted_text)
            print("=" * 70 + "\n")

            return formatted_text

        except Exception as e:
            print(f"\n⚠️ Primary Communicator (Ollama) failed: {e}")
            print("🚀 Failing over to Gemini Communicator...")

            try:
                response = self.fallback_chain.invoke({
                    "user_message": user_message,
                    "raw_response": raw_response
                })
                formatted_text = response.content

                print("\n📤 FORMATTED OUTPUT VIA GEMINI FALLBACK:")
                print("-" * 70)
                print(formatted_text)
                print("=" * 70 + "\n")

                return formatted_text

            except Exception as fallback_err:
                print(f"❌ Fallback Communicator failed: {fallback_err}")
                print("⚠️ Returning raw response as fallback.")
                print("=" * 70 + "\n")
                return raw_response