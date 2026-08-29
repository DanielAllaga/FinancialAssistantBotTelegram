from pydantic import BaseModel, Field
from pydantic import BaseModel

from enums.agent_name import AgentName


class SupervisorResponse(BaseModel):
    """
    Response returned by the Supervisor LLM.
    """
    agent: AgentName = Field(
        description="The agent responsible for handling the user's request."
    )

