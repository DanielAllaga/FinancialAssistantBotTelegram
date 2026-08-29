from enum import Enum


class AgentName(str, Enum):
    EXPENSE = "ExpenseAgent"
    BUDGET = "BudgetAgent"
    ANALYTICS = "AnalyticsAgent"
    RECEIPT = "ReceiptAgent"
    CONCIERGE = "ConciergeAgent"