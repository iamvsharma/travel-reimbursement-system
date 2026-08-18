from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from app.agents.nodes.intake.node import IntakeNode
#from app.agents.state.reimbursement import TravelReimbursementState
from app.agents.workflows.reimbursement import build_reimbursement_graph
from app.repositories.claim import ClaimRepository
from app.repositories.employee import EmployeeRepository


def create_reimbursement_graph(
    *,
    claim_repository: ClaimRepository,
    employee_repository: EmployeeRepository,
    checkpointer: AsyncPostgresSaver
):
    intake_node = IntakeNode(claim_repository=claim_repository,employee_repository=employee_repository)

    return build_reimbursement_graph(intake_node=intake_node, checkpointer=checkpointer)