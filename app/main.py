from fastapi import Depends, FastAPI, HTTPException
from sqlalchemy.orm import Session

from app import crud, schemas
from app.database import Base, engine, get_db

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Travel Planner API")



@app.post("/projects/", response_model=schemas.Project, status_code=201)
async def create_project(data: schemas.ProjectCreate, db: Session = Depends(get_db)):
    try:
        return await crud.create_project(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@app.get("/projects/", response_model=list[schemas.Project])
def list_projects(skip: int = 0, limit: int = 100, db: Session = Depends(get_db)):
    return crud.get_projects(db, skip=skip, limit=limit)


@app.get("/projects/{project_id}", response_model=schemas.Project)
def get_project(project_id: int, db: Session = Depends(get_db)):
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@app.patch("/projects/{project_id}", response_model=schemas.Project)
def update_project(
    project_id: int, data: schemas.ProjectUpdate, db: Session = Depends(get_db)
):
    project = crud.get_project(db, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(project, field, value)
    db.commit()
    db.refresh(project)
    return project


@app.delete("/projects/{project_id}", response_model=schemas.Project)
def delete_project(project_id: int, db: Session = Depends(get_db)):
    try:
        return crud.delete_project(db, project_id)
    except ValueError as exc:
        detail = str(exc)
        status = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status, detail=detail)


@app.post("/projects/{project_id}/places/", response_model=schemas.Place, status_code=201)
async def add_place(
    project_id: int, data: schemas.PlaceCreate, db: Session = Depends(get_db)
):
    try:
        return await crud.add_place_to_project(db, project_id, data)
    except ValueError as exc:
        detail = str(exc)
        status = 404 if "not found" in detail.lower() else 400
        raise HTTPException(status_code=status, detail=detail)


@app.patch("/places/{place_id}", response_model=schemas.Place)
def update_place(
    place_id: int, data: schemas.PlaceUpdate, db: Session = Depends(get_db)
):
    place = crud.get_place(db, place_id)
    if place is None:
        raise HTTPException(status_code=404, detail="Place not found.")
    for field, value in data.model_dump(exclude_none=True).items():
        setattr(place, field, value)
    db.commit()
    db.refresh(place)
    return place
