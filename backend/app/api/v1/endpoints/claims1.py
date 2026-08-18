# from fastapi import APIRouter, BackgroundTasks, HTTPException, Path, Depends
# from sqlalchemy.ext.asyncio import AsyncSession
# from app.infrastructure.database import get_db_session, AsyncSessionLocal
# from app.domain.schemas import Claim, Decision, PolicyEvidence, ClaimStatus, DecisionType
# from app.repositories.claim import ClaimRepository
# from app.repositories.employee import EmployeeRepository
# from app.repositories.audit import AuditRepository
# from app.graph.graph import graph
# from typing import Any, Dict, List
# import structlog

# logger = structlog.get_logger()
# router = APIRouter()


# # async def run_workflow_in_background(claim_id: str):
# #     """Runs the LangGraph agent workflow asynchronously in the background."""
# #     async with AsyncSessionLocal() as session:
# #         claim_repo = ClaimRepository(session)
# #         employee_repo = EmployeeRepository(session)

# #         # 1. Fetch claim records
# #         claim_model = await claim_repo.get_by_id(claim_id)
# #         if not claim_model:
# #             logger.error("Claim not found for background runner", claim_id=claim_id)
# #             return

# #         # 2. Update claim status to PROCESSING
# #         claim_model.status = ClaimStatus.PROCESSING
# #         await session.commit()

# #         # 3. Resolve employee grade
# #         employee = await employee_repo.get_employee_by_id(claim_model.employee_id)
# #         grade = employee.grade if employee else "ASSOCIATE"

# #         # 4. Map DB claim to Pydantic Claim schema
# #         claim_pydantic = Claim.from_orm(claim_model)

# #         initial_state = {
# #             "claim_id": claim_id,
# #             "employee_id": claim_model.employee_id,
# #             "employee_grade": grade,
# #             "claim": claim_pydantic,
# #             "policy_evidence": [],
# #             "receipt_evidence": [],
# #             "validation_results": [],
# #             "duplicate_result": None,
# #             "decision": None,
# #             "audit_events": [],
# #             "next_step": "receipt"
# #         }

# #         config = {"configurable": {"thread_id": claim_id}}
# #         try:
# #             # 5. Invoke graph execution loop
# #             final_state = await graph.ainvoke(initial_state, config=config)

# #             # 6. Check if paused at human review node checkpoint
# #             state_snapshot = await graph.aget_state(config)
# #             if "human_review" in state_snapshot.next:
# #                 logger.info("Claim workflow suspended at human review checkpoint", claim_id=claim_id)
# #                 claim_model.status = ClaimStatus.MANUAL_REVIEW_PENDING
# #                 # Save intermediate decision mapping
# #                 if final_state.get("decision"):
# #                     await claim_repo.save_decision(final_state["decision"])
# #                 await session.commit()
# #                 return

# #             # 7. Workflow completed successfully without overrides
# #             decision = final_state.get("decision")
# #             if decision:
# #                 await claim_repo.save_decision(decision)
# #                 if decision.decision == DecisionType.APPROVE:
# #                     claim_model.status = ClaimStatus.APPROVED
# #                 elif decision.decision == DecisionType.PARTIALLY_APPROVE:
# #                     claim_model.status = ClaimStatus.APPROVED
# #                 else:
# #                     claim_model.status = ClaimStatus.REJECTED
# #             else:
# #                 claim_model.status = ClaimStatus.REJECTED

# #             await session.commit()
# #             logger.info("Claim workflow completed successfully", claim_id=claim_id, status=claim_model.status)
# #         except Exception as e:
# #             logger.error("Claim workflow failed during background execution", claim_id=claim_id, error=str(e))
# #             claim_model.status = ClaimStatus.REJECTED
# #             await session.commit()


# # @router.post("/", response_model=Claim, status_code=201)
# # async def create_claim(claim: Claim, db: AsyncSession = Depends(get_db_session)):
# #     """Submits a new travel reimbursement claim along with receipt list."""
# #     claim_repo = ClaimRepository(db)
# #     # Check if employee exists, if not create default employee metadata
# #     employee_repo = EmployeeRepository(db)
# #     employee = await employee_repo.get_employee_by_id(claim.employee_id)
# #     if not employee:
# #         await employee_repo.create_employee(
# #             employee_id=claim.employee_id,
# #             name="Default Employee",
# #             grade="ASSOCIATE"
# #         )
    
# #     created_claim = await claim_repo.create(claim)
# #     return Claim.from_orm(created_claim)

# # @router.get("/", response_model=List[Claim])
# # async def list_claims(db: AsyncSession = Depends(get_db_session)):
# #     """Lists all travel claims submitted to the system."""
# #     from app.domain.models import ClaimModel
# #     from sqlalchemy import select
# #     from sqlalchemy.orm import selectinload
# #     result = await db.execute(
# #         select(ClaimModel).options(selectinload(ClaimModel.expenses))
# #     )
# #     claims = result.scalars().all()
# #     return [Claim.from_orm(c) for c in claims]


# # @router.get("/{claim_id}", response_model=Claim)
# # async def get_claim(claim_id: str = Path(..., description="Target claim UUID"), db: AsyncSession = Depends(get_db_session)):
# #     """Retrieves metadata for a specific claim."""
# #     claim_repo = ClaimRepository(db)
# #     claim = await claim_repo.get_by_id(claim_id)
# #     if not claim:
# #         raise HTTPException(status_code=404, detail="Claim not found")
# #     return Claim.from_orm(claim)


# # @router.post("/{claim_id}/process", status_code=202)
# # async def process_claim(claim_id: str, background_tasks: BackgroundTasks, db: AsyncSession = Depends(get_db_session)):
# #     """Triggers the LangGraph workflow agent system asynchronously in the background."""
# #     claim_repo = ClaimRepository(db)
# #     claim = await claim_repo.get_by_id(claim_id)
# #     if not claim:
# #         raise HTTPException(status_code=404, detail="Claim not found")
    
# #     # Enqueue background task to run agent workflow
# #     background_tasks.add_task(run_workflow_in_background, claim_id)
# #     return {"message": "Processing started", "claim_id": claim_id}


# # @router.get("/{claim_id}/decision", response_model=Decision)
# # async def get_claim_decision(claim_id: str, db: AsyncSession = Depends(get_db_session)):
# #     """Retrieves decision calculations, approved totals, and policy evidence citations."""
# #     claim_repo = ClaimRepository(db)
# #     decision = await claim_repo.get_decision(claim_id)
# #     if not decision:
# #         raise HTTPException(status_code=404, detail="Decision not calculated yet or claim not processed")
# #     return decision


# # @router.get("/{claim_id}/trace", response_model=List[Dict[str, Any]])
# # async def get_claim_trace(claim_id: str, db: AsyncSession = Depends(get_db_session)):
# #     """Retrieves structural traces detailing agent states, tools executed, and duration times."""
# #     audit_repo = AuditRepository(db)
# #     events = await audit_repo.get_by_claim_id(claim_id)
# #     return [
# #         {
# #             "id": event.id,
# #             "claim_id": event.claim_id,
# #             "agent": event.agent,
# #             "tool": event.tool,
# #             "duration_ms": event.duration_ms,
# #             "status": event.status,
# #             "timestamp": event.timestamp.isoformat()
# #         }
# #         for event in events
# #     ]
