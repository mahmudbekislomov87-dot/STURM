from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.models import Employee, Workspace
from app.db.session import get_db
from app.schemas.employee import EmployeeCreate, EmployeeRead, EmployeeUpdate
from app.services.employee_templates import EMPLOYEE_TEMPLATES
from app.services.ai_gateway import public_provider_list

router = APIRouter()


def default_workspace(db: Session) -> Workspace:
    workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
    if workspace is None:
        raise HTTPException(status_code=503, detail="Workspace is not initialized")
    return workspace


@router.get("", response_model=list[EmployeeRead])
def list_employees(db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    return db.scalars(
        select(Employee).where(Employee.workspace_id == workspace.id).order_by(Employee.created_at.desc())
    ).all()


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee(payload: EmployeeCreate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    if payload.provider_name and not any(
        item["name"] == payload.provider_name and item["enabled"]
        for item in public_provider_list(db)
    ):
        raise HTTPException(status_code=422, detail="Selected AI provider is not configured or enabled")
    employee = Employee(workspace_id=workspace.id, **payload.model_dump())
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@router.get("/templates")
def list_employee_templates():
    return [
        {
            "id": item["id"],
            "name": item["name"],
            "role": item["role"],
            "description": item["description"],
        }
        for item in EMPLOYEE_TEMPLATES
    ]


@router.post("/templates/{template_id}", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee_from_template(template_id: str, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    template = next((item for item in EMPLOYEE_TEMPLATES if item["id"] == template_id), None)
    if template is None:
        raise HTTPException(status_code=404, detail="Employee template not found")
    employee = Employee(
        workspace_id=workspace.id,
        name=template["name"],
        role=template["role"],
        description=template["description"],
        instructions=template["instructions"],
    )
    db.add(employee)
    db.commit()
    db.refresh(employee)
    return employee


@router.patch("/{employee_id}", response_model=EmployeeRead)
def update_employee(employee_id: str, payload: EmployeeUpdate, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    employee = db.scalar(
        select(Employee).where(Employee.id == employee_id, Employee.workspace_id == workspace.id)
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    changes = payload.model_dump(exclude_unset=True)
    if changes.get("provider_name") and not any(
        item["name"] == changes["provider_name"] and item["enabled"]
        for item in public_provider_list(db)
    ):
        raise HTTPException(status_code=422, detail="Selected AI provider is not configured or enabled")
    for key, value in changes.items():
        setattr(employee, key, value)
    db.commit()
    db.refresh(employee)
    return employee


@router.delete("/{employee_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_employee(employee_id: str, db: Session = Depends(get_db)):
    workspace = default_workspace(db)
    employee = db.scalar(
        select(Employee).where(Employee.id == employee_id, Employee.workspace_id == workspace.id)
    )
    if employee is None:
        raise HTTPException(status_code=404, detail="Employee not found")
    if employee.tasks:
        raise HTTPException(status_code=409, detail="Reassign or remove this employee's tasks first")
    db.delete(employee)
    db.commit()
