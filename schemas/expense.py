from pydantic import BaseModel, Field
from typing import Optional


class ExpenseRequest(BaseModel):
    amount: float = Field(
        description="Expense amount in Philippine Peso."
    )

    category: str = Field(
        description="Expense category."
    )

    description: Optional[str] = Field(
        default=None,
        description="Short description of the expense."
    )

    expense_date: Optional[str] = Field(
        default=None,
        description="Date the expense occurred, preferably YYYY-MM-DD."
    )