# 💰 AI Financial Assistant Bot

> A production-oriented AI financial assistant built with Python, Flask, LangChain, PostgreSQL, Telegram, and LLMs.

The **AI Financial Assistant Bot** is a Telegram-based personal finance assistant that allows users to manage and understand their expenses using natural language.

Instead of relying on a single AI agent, the system uses a **Supervisor + Specialized Agents architecture**. Each agent is responsible for a specific financial capability, while the Supervisor determines which capability should handle a user's request.

The project focuses on combining **AI capabilities with traditional backend engineering**, including database design, validation, authentication, containerization, and reliable data handling.

---

# 📌 Current Capabilities

The bot currently focuses on:

* 💸 Recording expenses
* 🔎 Querying expenses using natural language
* 📊 Spending summaries and breakdowns
* 🧠 Conversational follow-up questions
* 🧾 Receipt image processing
* 🔤 OCR-based receipt extraction
* 🤖 Supervisor-based agent routing
* 📝 LLM-generated conversational responses
* 🗄️ PostgreSQL persistence
* 🐳 Docker-based deployment
* 📱 Telegram integration

Example:

```text
User:
How much did I spend today?

Bot:
Your total spending for today is ₱3,250.00. 📊
```

The user can continue naturally:

```text
User:
What are those?

Bot:
Here is the breakdown of your spending for August 28:
...
```

The system is designed to preserve conversational context so follow-up questions can be understood without requiring the user to repeat the original request.

---

# 🏗️ Architecture

The application follows a **Supervisor + Specialized Agents** architecture.

```text
                    Telegram User
                          │
                          ▼
                  Telegram Bot API
                          │
                          ▼
                    Flask Backend
                          │
                          ▼
                 ┌─────────────────┐
                 │ Supervisor Agent│
                 └────────┬────────┘
                          │
             ┌────────────┼────────────┐
             ▼            ▼            ▼
        Expense Agent  Budget Agent  Receipt Agent
             │            │            │
             └────────────┼────────────┘
                          ▼
                  Application Services
                          │
                          ▼
                     PostgreSQL
                          │
                          ▼
                 Structured Result
                          │
                          ▼
                    Validation
                          │
                          ▼
                    Writer LLM
                          │
                          ▼
                Telegram Formatter
                          │
                          ▼
                    Telegram User
```

The architecture separates:

* Request handling
* Authentication
* Agent routing
* Business logic
* Data access
* Validation
* Response generation
* Telegram presentation

---

# 🧠 Supervisor Agent

The Supervisor is responsible for determining which specialized agent should handle a request.

It acts as the **orchestration layer** between the user request and the application's financial capabilities.

For example:

```text
User:
How much did I spend on food this month?
```

The Supervisor routes the request to:

```text
ExpenseAgent
```

For a request requiring multiple capabilities:

```text
User:
Analyze my spending and tell me where I can save money.
```

The Supervisor can coordinate the required financial capabilities.

The Supervisor itself does not directly query the database.

---

# 🤖 Specialized Agents

## Expense Agent

The Expense Agent handles the core expense functionality.

Responsibilities include:

* Creating expenses
* Retrieving expenses
* Searching expenses
* Expense categorization
* Spending summaries
* Date-based expense queries
* Category-based expense queries

Example requests:

```text
How much did I spend this week?

Show me my food expenses.

How much did I spend yesterday?

How much did I spend on transportation this month?
```

### Financial Record Safety

The Expense Agent intentionally does **not** expose destructive database operations.

It cannot:

* ❌ Delete financial records
* ❌ Arbitrarily update database records
* ❌ Execute raw SQL
* ❌ Access records outside the authenticated user's scope

This protects financial history from accidental or unintended changes caused by incorrect intent detection, hallucinations, or malformed requests.

Financial records are treated as an important source of truth and are not exposed to unrestricted LLM-driven modification.

---

## 🧾 Receipt Agent

The Receipt Agent processes receipt images and extracts structured financial information.

Typical information includes:

```text
Merchant
Date
Total Amount
Items
Tax
Category
Currency
```

The current OCR implementation uses **PaddleOCR** for text extraction.

Example workflow:

```text
Receipt Image
      │
      ▼
   PaddleOCR
      │
      ▼
 Extracted Text
      │
      ▼
Structured Receipt Data
      │
      ▼
   Validation
      │
      ▼
 Expense Creation
```

The goal is to make receipt-based expense recording as accurate and automated as possible.

---

## 💰 Budget Agent

The Budget Agent handles budget-related functionality.

Responsibilities include:

* Budget creation
* Budget tracking
* Remaining budget
* Spending against budget
* Budget utilization
* Budget alerts

A key objective is to make the Budget Agent **financially aware rather than simply returning a static budget value**.

For example:

```text
Your Food budget is ₱8,000.

You've spent ₱5,200 so far.

Remaining budget: ₱2,800.

You've used 65% of your Food budget.
```

The Budget Agent can use expense information to provide meaningful context around remaining budgets and spending behavior.

---

# 🧠 Conversational Memory

The bot supports conversational interactions instead of treating every message as an isolated request.

Example:

```text
User:
How much did I spend today?

Bot:
You spent ₱3,250 today.

User:
What are those?

Bot:
Here's the breakdown of your ₱3,250 spending...
```

This allows the assistant to understand follow-up questions using relevant context from previous interactions.

Conversational memory is particularly important for natural financial conversations where users commonly ask short follow-up questions.

---

# 📝 Structured Agent Results

Specialized agents do not generate the final user-facing response.

Instead, they return structured results.

Example:

```json
{
    "status": "success",
    "intent": "expense_summary",
    "data": {
        "total_expense": 12450,
        "currency": "PHP",
        "top_category": "Food",
        "transactions": []
    }
}
```

This creates a clear separation between:

```text
Financial Data
      │
      ▼
Validation
      │
      ▼
Natural Language
```

The LLM is therefore not responsible for inventing or calculating the underlying financial facts.

---

# ✍️ Writer LLM

The Writer LLM converts validated structured results into natural conversational responses.

It does **not** perform the underlying financial calculations.

For example:

```json
{
    "total_expense": 12450,
    "currency": "PHP",
    "top_category": "Food"
}
```

can become:

> You spent **₱12,450** this month.
>
> Your highest spending category was **Food**.

The Writer is responsible for:

* Natural language generation
* Conversational tone
* Concise explanations
* Formatting
* Follow-up responses
* Telegram-friendly responses

The Writer should preserve the facts provided by the application and should not invent financial information.

---

# 🗄️ Data Storage

## PostgreSQL

PostgreSQL is the primary persistent database.

It stores application data such as:

* Users
* Expenses
* Categories
* Budgets
* Transactions
* Related financial records

Database operations are handled through the application's service/repository layer.

LLMs and agents do not receive unrestricted database access.

---

# 🔐 User Data Isolation

Financial information is user-specific.

Agent operations must operate within the authenticated user's context.

Example:

```text
Telegram User
      │
      ▼
Authenticated User ID
      │
      ▼
Supervisor
      │
      ▼
Specialized Agent
      │
      ▼
Service / Repository
      │
      ▼
User-Scoped Database Query
```

An agent must never be allowed to freely access another user's financial information.

---

# 🐳 Deployment

The application is containerized using Docker.

The deployment environment currently uses components such as:

```text
Docker Compose
      │
      ├── Flask Application
      ├── PostgreSQL
      ├── Nginx
      └── Cloudflare Tunnel
```

This allows the application to be developed locally while maintaining a deployment architecture close to the production environment.

---
# 🔄 Request Flow

## Expense Query

```text
Telegram
   │
   ▼
Flask
   │
   ▼
Supervisor
   │
   ▼
ExpenseAgent
   │
   ▼
Service / Repository
   │
   ▼
PostgreSQL
   │
   ▼
Structured Result
   │
   ▼
Validation
   │
   ▼
Writer LLM
   │
   ▼
Telegram Formatter
   │
   ▼
Telegram
```

## Receipt Workflow

```text
Telegram Receipt
      │
      ▼
Flask
      │
      ▼
Supervisor
      │
      ▼
ReceiptAgent
      │
      ▼
PaddleOCR
      │
      ▼
Receipt Extraction
      │
      ▼
Validation
      │
      ▼
Expense Creation
      │
      ▼
PostgreSQL
      │
      ▼
Writer LLM
      │
      ▼
Telegram
```

---

# 🛠️ Technology Stack

| Layer              | Technology                      |
| ------------------ | ------------------------------- |
| Language           | Python                          |
| Backend            | Flask                           |
| AI Framework       | LangChain                       |
| Agent Architecture | Supervisor + Specialized Agents |
| LLM                | Ollama / Gemini                 |
| Messaging          | Telegram Bot API                |
| Database           | PostgreSQL                      |
| ORM / Data Layer   | SQLAlchemy                      |
| Validation         | Pydantic                        |
| OCR                | PaddleOCR                       |
| Containerization   | Docker                          |
| Reverse Proxy      | Nginx                           |
| Tunnel             | Cloudflare Tunnel               |
| Development        | PyCharm / VS Code               |

> LangGraph is not currently listed as a core technology because the current implementation uses a Supervisor-based orchestration approach rather than a LangGraph workflow.

---

# 🎯 Design Principles

## Separation of Concerns

Each component has a clearly defined responsibility.

## Single Responsibility

Specialized agents focus on specific financial capabilities.

## Structured Communication

Agents communicate through structured data rather than uncontrolled natural-language responses.

## LLMs Are Not the Source of Truth

Financial calculations and database results come from application logic and persistent data.

## Validation Before Presentation

Data is validated before being converted into a user-facing response.

## User-Scoped Data Access

Financial data is always handled within the authenticated user's context.

## Non-Destructive Financial Records

The Expense Agent does not expose destructive database operations such as deleting financial records or arbitrary database updates.

## Conversational UX

The system should understand natural follow-up questions instead of forcing users to repeat context.

## Extensibility

New financial capabilities can be added as specialized agents without redesigning the entire application.

---

# 🚀 Roadmap

The project is being developed incrementally.

## Completed

* [x] Flask backend
* [x] Telegram integration
* [x] Supervisor Agent
* [x] Expense Agent
* [x] PostgreSQL integration
* [x] Structured agent responses
* [x] Validation layer
* [x] Writer LLM
* [x] Conversational follow-up handling
* [x] Docker deployment
* [x] Receipt processing
* [x] PaddleOCR integration

## In Progress

* [ ] Budget Agent
* [ ] Intelligent remaining-budget calculations
* [ ] Budget utilization analysis
* [ ] Improved receipt extraction and validation
* [ ] More comprehensive automated testing

## Future

Potential future capabilities include:

* Advanced spending analytics
* Financial recommendations
* Savings goals
* Bill reminders
* Scheduled financial reports
* Voice input
* Multi-language support
* Additional financial data integrations
* More advanced conversational memory

Future features will be introduced only when they provide clear value and fit the application's architecture.

---

# 📊 Project Goal

This project is not intended to be just another chatbot.

The goal is to demonstrate how an AI-powered financial application can combine:

```text
LLMs
+
Agentic Workflows
+
Traditional Backend Engineering
+
Database Systems
+
OCR
+
Validation
+
Conversational UX
+
Containerized Deployment
```

into a system that is **modular, secure, testable, and capable of evolving toward production use**.

The project follows an important principle:

> **AI should assist the application, not replace sound software engineering.**

Financial facts should come from reliable application logic and persistent data, while AI is used for intent understanding, orchestration, extraction, and natural-language interaction.

---

# 📜 License

This project is intended as a portfolio and learning project demonstrating the design and implementation of an AI-powered financial assistant.
