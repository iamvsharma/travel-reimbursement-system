from __future__ import annotations

from app.agents.errors import ClaimNotFoundError, EmployeeNotFoundError
from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.state.status import WorkflowStatus
from app.application.mappers.claim import claim_model_to_schema
from app.application.mappers.employee import employee_model_to_schema
from app.repositories.claim import ClaimRepository
from app.repositories.employee import EmployeeRepository
from app.agents.lifecycle import transition_status


class IntakeNode:
    """
    Loads all information required to start reimbursement processing.

    Responsibilities:

    1. Load claim.
    2. Validate claim existence.
    3. Load employee.
    4. Validate employee existence.
    5. Convert persistence models to domain schemas.
    6. Extract expenses.
    7. Initialize workflow metadata.

    This node is deterministic.
    No LLM is used.
    """

    name = "intake"

    def __init__(self, claim_repository: ClaimRepository, employee_repository: EmployeeRepository) -> None:
        self.claim_repository = claim_repository
        self.employee_repository = employee_repository

    async def __call__(self, state: TravelReimbursementState) -> dict:
        claim_id = state["claim_id"]
        try :
            claim_model = await self.claim_repository.get_by_id(claim_id=claim_id)

            if claim_model is None:
                raise ClaimNotFoundError(claim_id)

            employee_model = await self.employee_repository.get_by_id(employee_id=claim_model.employee_id)

            if employee_model is None:
                raise EmployeeNotFoundError(claim_model.employee_id)

            claim = claim_model_to_schema(claim_model)
            employee = employee_model_to_schema(employee_model)

            expenses = list(claim.expenses)
            completed_nodes = list(state.get("completed_nodes", []))

            if self.name not in completed_nodes:
                completed_nodes.append(self.name)
                
            new_status = transition_status(state, WorkflowStatus.RUNNING)

            return {
                "claim": claim,
                "employee": employee,
                "expenses": expenses,
                "employee_id": employee.id,
                "status": new_status,
                "current_node": self.name,
                "completed_nodes": completed_nodes,
            }
        except ClaimNotFoundError as exc :
            new_status = transition_status(
                state,
                WorkflowStatus.FAILED,
            )
            return {
                "status": new_status,
                "current_node": self.name,
                "errors": [str(exc)]
            }
        except EmployeeNotFoundError as exc:
            new_status = transition_status(
                state,
                WorkflowStatus.FAILED,
            )
            return {
                "status": new_status,
                "current_node": self.name,
                "errors": [str(exc)],
            }
        