from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Employee, Task, Workspace
from app.db.session import get_db
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate

router = APIRouter()


def default_workspace(db: Session) -> Workspace:
    workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not initialized")
    return workspace


@router.get("", response_model=list[TaskRead])
def list_tasks(status_filter: str | None = None, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    query = select(Task).where(Task.workspace_id == workspace.id)
    if status_filter:
        allowed = {"pending", "in_progress", "completed", "failed", "cancelled"}
        if status_filter not in allowed:
            raise HTTPException(status_code=422, detail="Invalid task status filter")
        query = query.where(Task.status == status_filter)
    return db.scalars(query.order_by(Task.created_at.desc())).all()


@router.post("", response_model=TaskRead, status_code=status.HTTP_201_CREATED)
def create_task(payload: TaskCreate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    if payload.employee_id:
        employee = db.scalar(
            select(Employee).where(
                Employee.id == payload.employee_id,
                Employee.workspace_id == workspace.id,
            )
        )
        if employee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found")
    task = Task(workspace_id=workspace.id, **payload.model_dump())
    db.add(task)
    db.commit()
    db.refresh(task)
    return task


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(task_id: str, payload: TaskUpdate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    task = db.scalar(select(Task).where(Task.id == task_id, Task.workspace_id == workspace.id))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("employee_id"):
        employee = db.scalar(
            select(Employee).where(
                Employee.id == changes["employee_id"],
                Employee.workspace_id == workspace.id,
            )
        )
        if employee is None:
            raise HTTPException(status_code=404, detail="Assigned employee not found")
    for key, value in changes.items():
        setattr(task, key, value)
    db.commit()
    db.refresh(task)
    return task
