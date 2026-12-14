from sqlalchemy import select

from app.db.base import Base
from app.db.models import Workspace
from app.db.session import SessionLocal, engine


def initialize_database() -> None:
    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        workspace = db.scalar(select(Workspace).where(Workspace.slug == "default"))
        if workspace is None:
            db.add(Workspace(name="My Workspace", slug="default"))
            db.commit()
