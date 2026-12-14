from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Employee, Task, Workflow, WorkflowRun, Workspace
from app.db.session import get_db
from app.schemas.workflow import WorkflowCreate, WorkflowRead, WorkflowRunRead, WorkflowUpdate

router = APIRouter()


def default_workspace(db: Session) -> Workspace:
    workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not initialized")
    return workspace


@router.get("", response_model=list[WorkflowRead])
def list_workflows(db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    return db.scalars(
        select(Workflow).where(Workflow.workspace_id == workspace.id).order_by(Workflow.created_at.desc())
    ).all()


@router.post("", response_model=WorkflowRead, status_code=status.HTTP_201_CREATED)
def create_workflow(payload: WorkflowCreate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    workflow = Workflow(
        workspace_id=workspace.id,
        name=payload.name,
        description=payload.description,
        steps=[step.model_dump() for step in payload.steps],
    )
    db.add(workflow)
    db.commit()
    db.refresh(workflow)
    return workflow


@router.patch("/{workflow_id}", response_model=WorkflowRead)
def update_workflow(workflow_id: str, payload: WorkflowUpdate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    workflow = db.scalar(
        select(Workflow).where(Workflow.id == workflow_id, Workflow.workspace_id == workspace.id)
    )
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    changes = payload.model_dump(exclude_unset=True)
    if "steps" in changes and changes["steps"] is not None:
        changes["steps"] = [step.model_dump() for step in payload.steps or []]
    for key, value in changes.items():
        setattr(workflow, key, value)
    db.commit()
    db.refresh(workflow)
    return workflow


@router.get("/{workflow_id}/runs", response_model=list[WorkflowRunRead])
def list_workflow_runs(workflow_id: str, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    workflow = db.scalar(
        select(Workflow).where(Workflow.id == workflow_id, Workflow.workspace_id == workspace.id)
    )
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    return db.scalars(
        select(WorkflowRun)
        .where(
            WorkflowRun.workflow_id == workflow.id,
            WorkflowRun.workspace_id == workspace.id,
        )
        .order_by(WorkflowRun.started_at.desc())
    ).all()


@router.post("/{workflow_id}/run", response_model=WorkflowRunRead)
def run_workflow(workflow_id: str, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    workflow = db.scalar(
        select(Workflow).where(Workflow.id == workflow_id, Workflow.workspace_id == workspace.id)
    )
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found")
    if workflow.status != "enabled":
        raise HTTPException(status_code=409, detail="Workflow is paused")

    run = WorkflowRun(
        workspace_id=workspace.id,
        workflow_id=workflow.id,
        status="running",
        output={},
    )
    db.add(run)
    db.commit()
    db.refresh(run)
    run_id = run.id

    output = {"created_task_ids": [], "updated_task_ids": []}
    try:
        for step in workflow.steps:
            if step.get("action") == "create_task":
                employee_id = step.get("employee_id")
                if employee_id:
                    employee = db.scalar(
                        select(Employee).where(
                            Employee.id == employee_id,
                            Employee.workspace_id == workspace.id,
                            Employee.status == "active",
                        )
                    )
                    if employee is None:
                        raise ValueError("Workflow references a missing or inactive employee")
                task = Task(
                    workspace_id=workspace.id,
                    employee_id=employee_id,
                    title=step["title"],
                    description=step.get("description", ""),
                    priority=step.get("priority", "normal"),
                )
                db.add(task)
                db.flush()
                output["created_task_ids"].append(task.id)
            elif step.get("action") == "update_task_status":
                task = db.scalar(
                    select(Task).where(
                        Task.id == step["task_id"],
                        Task.workspace_id == workspace.id,
                    )
                )
                if task is None:
                    raise ValueError("Workflow references a task that does not exist")
                if task.status == "awaiting_approval":
                    raise ValueError("Tasks awaiting human approval must be resolved in the approval queue")
                task.status = step["status"]
                output["updated_task_ids"].append(task.id)
            else:
                raise ValueError("Unsupported workflow action")

        run.status = "completed"
        run.output = output
        run.finished_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(run)
        return run
    except Exception as exc:
        db.rollback()
        failed_run = db.get(WorkflowRun, run_id)
        failed_run.status = "failed"
        failed_run.error = str(exc)
        failed_run.output = output
        failed_run.finished_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(status_code=422, detail=f"Workflow execution failed: {exc}") from exc
