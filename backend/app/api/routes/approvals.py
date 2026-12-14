from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ApprovalRequest, Task, Workspace
from app.db.session import get_db
from app.schemas.approval import ApprovalDecision, ApprovalRead

router = APIRouter()


def default_workspace(db: Session) -> Workspace:
    workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not initialized")
    return workspace


@router.get("", response_model=list[ApprovalRead])
def list_approvals(status_filter: str | None = "pending", db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    query = select(ApprovalRequest).where(ApprovalRequest.workspace_id == workspace.id)
    if status_filter and status_filter not in {"pending", "approved", "rejected"}:
        raise HTTPException(status_code=422, detail="Invalid approval status filter")
    if status_filter:
        query = query.where(ApprovalRequest.status == status_filter)
    return db.scalars(query.order_by(ApprovalRequest.created_at.desc())).all()


@router.post("/{approval_id}/decision", response_model=ApprovalRead)
def decide_approval(
    approval_id: str,
    payload: ApprovalDecision,
    db: Session = Depends(get_db),
):
    workspace = default_workspace(db)
    approval = db.scalar(
        select(ApprovalRequest).where(
            ApprovalRequest.id == approval_id,
            ApprovalRequest.workspace_id == workspace.id,
        )
    )
    if approval is None:
        raise HTTPException(status_code=404, detail="Approval request not found")
    if approval.status != "pending":
        raise HTTPException(status_code=409, detail="This approval request has already been decided")

    task = db.scalar(
        select(Task).where(
            Task.id == approval.task_id,
            Task.workspace_id == workspace.id,
        )
    )
    if task is None:
        raise HTTPException(status_code=404, detail="Related task not found")

    approval.status = payload.decision
    approval.decision_note = payload.note or None
    approval.decided_at = datetime.now(timezone.utc)

    if payload.decision == "approved":
        task.status = "completed"
        task.error = None
    else:
        task.status = "failed"
        task.error = "AI result rejected during human review."
        if payload.note:
            task.error += f" Reviewer note: {payload.note}"

    db.commit()
    db.refresh(approval)
    return approval
