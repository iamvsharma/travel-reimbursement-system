from enum import StrEnum

class WorkflowStatus(StrEnum):
    CREATED = "created"
    RUNNING = "running"
    WAITING = "waiting"
    COMPLETED = "completed"
    FAILED = "failed"
    HUMAN_REVIEW = "human_review"