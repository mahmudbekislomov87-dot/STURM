from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import ApprovalRequest, Employee, Task, Workspace
from app.db.session import get_db
from app.schemas.task import TaskCreate, TaskRead, TaskUpdate
from app.services.ai_gateway import GatewayError, chat_completion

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
        allowed = {"pending", "in_progress", "awaiting_approval", "completed", "failed", "cancelled"}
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
    if task.status == "awaiting_approval" and "status" in changes:
        raise HTTPException(status_code=409, detail="Resolve this task through the approval queue")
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


@router.post("/{task_id}/run", response_model=TaskRead)
async def run_task(task_id: str, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    task = db.scalar(select(Task).where(Task.id == task_id, Task.workspace_id == workspace.id))
    if task is None:
        raise HTTPException(status_code=404, detail="Task not found")
    if task.status not in {"pending", "failed"}:
        raise HTTPException(status_code=409, detail=f"Task cannot run from status '{task.status}'")
    if not task.employee_id:
        raise HTTPException(status_code=409, detail="Assign an AI employee before running this task")

    employee = db.scalar(
        select(Employee).where(
            Employee.id == task.employee_id,
            Employee.workspace_id == workspace.id,
        )
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Assigned employee not found")
    if employee.status != "active":
        raise HTTPException(status_code=409, detail="Assigned employee is paused")

    task.status = "in_progress"
    task.error = None
    db.commit()

    system_prompt = employee.instructions.strip() or (
        f"You are {employee.name}, an AI employee specializing in {employee.role}. "
        f"{employee.description}".strip()
    )
    messages = [
        {
            "role": "system",
            "content": (
                system_prompt
                + "\nWork only on the task described. Be accurate, state assumptions, "
                "and never claim to have performed external actions."
            ),
        },
        {
            "role": "user",
            "content": f"Task: {task.title}\n\nContext and requirements:\n{task.description or 'No additional context.'}",
        },
    ]

    try:
        result = await chat_completion(
            messages=messages,
            db=db,
            provider_name=employee.provider_name,
            model_name=employee.model_name,
            temperature=0.4,
            max_tokens=2_000,
        )
        content = result["message"].get("content", "")
        task.result = content if isinstance(content, str) else str(content)
        task.error = None
        if employee.requires_approval:
            task.status = "awaiting_approval"
            db.add(
                ApprovalRequest(
                    workspace_id=workspace.id,
                    task_id=task.id,
                    title=f"Review AI result: {task.title}",
                    result_snapshot=task.result,
                )
            )
        else:
            task.status = "completed"
        db.commit()
        db.refresh(task)
        return task
    except GatewayError as exc:
        task.status = "failed"
        task.error = str(exc)
        db.commit()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except Exception:
        task.status = "failed"
        task.error = "Unexpected execution error. Check the backend logs."
        db.commit()
        raise HTTPException(status_code=500, detail=task.error)
