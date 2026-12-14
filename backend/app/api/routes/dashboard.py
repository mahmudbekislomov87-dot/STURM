from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import ApprovalRequest, Employee, Task, Workspace
from app.db.session import get_db

router = APIRouter()


@router.get("/summary")
def dashboard_summary(db: Session = Depends(get_db)) -> dict[str, int]:
    workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not initialized")

    employee_count = db.scalar(
        select(func.count(Employee.id)).where(
            Employee.workspace_id == workspace.id,
            Employee.status == "active",
        )
    ) or 0
    pending_tasks = db.scalar(
        select(func.count(Task.id)).where(
            Task.workspace_id == workspace.id,
            Task.status == "pending",
        )
    ) or 0
    active_tasks = db.scalar(
        select(func.count(Task.id)).where(
            Task.workspace_id == workspace.id,
            Task.status == "in_progress",
        )
    ) or 0
    pending_approvals = db.scalar(
        select(func.count(ApprovalRequest.id)).where(
            ApprovalRequest.workspace_id == workspace.id,
            ApprovalRequest.status == "pending",
        )
    ) or 0
    completed_tasks = db.scalar(
        select(func.count(Task.id)).where(
            Task.workspace_id == workspace.id,
            Task.status == "completed",
        )
    ) or 0

    return {
        "active_employees": employee_count,
        "pending_tasks": pending_tasks,
        "active_tasks": active_tasks,
        "completed_tasks": completed_tasks,
        "pending_approvals": pending_approvals,
    }
