from pydantic import BaseModel

class ResearchProblem(BaseModel):
    question: str
    objective: str
    area: str