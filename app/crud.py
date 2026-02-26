from sqlalchemy.orm import Session

from app import models, schemas
from app.services import get_artwork

MAX_PLACES_PER_PROJECT = 10



def get_project(db: Session, project_id: int) -> models.Project | None:
    return db.query(models.Project).filter(models.Project.id == project_id).first()


def get_projects(db: Session, skip: int = 0, limit: int = 100) -> list[models.Project]:
    return db.query(models.Project).offset(skip).limit(limit).all()


def is_project_complete(project: models.Project) -> bool:
    return bool(project.places) and all(p.is_visited for p in project.places)


async def create_project(db: Session, data: schemas.ProjectCreate) -> models.Project:
    project = models.Project(
        name=data.name,
        description=data.description,
        start_date=data.start_date,
    )
    db.add(project)
    db.flush()

    if data.places:
        for place_data in data.places:
            try:
                artwork_id = int(place_data.external_id)
            except (ValueError, TypeError):
                db.rollback()
                raise ValueError(
                    f"external_id must be a numeric artwork ID, got '{place_data.external_id}'."
                )
            artwork = await get_artwork(artwork_id)
            if artwork is False:
                db.rollback()
                raise ValueError(
                    f"Artwork '{place_data.external_id}' not found in the Chicago API."
                )
            place = models.Place(
                project_id=project.id,
                external_id=place_data.external_id,
                notes=place_data.notes,
                is_visited=place_data.is_visited,
            )
            db.add(place)

    db.commit()
    db.refresh(project)
    return project


def delete_project(db: Session, project_id: int) -> models.Project:
    project = get_project(db, project_id)
    if project is None:
        raise ValueError("Project not found.")
    if any(p.is_visited for p in project.places):
        raise ValueError("Cannot delete a project that has visited places.")
    db.delete(project)
    db.commit()
    return project



def get_place(db: Session, place_id: int) -> models.Place | None:
    return db.query(models.Place).filter(models.Place.id == place_id).first()


def get_places_for_project(db: Session, project_id: int) -> list[models.Place]:
    return db.query(models.Place).filter(models.Place.project_id == project_id).all()


async def add_place_to_project(
    db: Session, project_id: int, data: schemas.PlaceCreate
) -> models.Place:
    project = get_project(db, project_id)
    if project is None:
        raise ValueError("Project not found.")

    if len(project.places) >= MAX_PLACES_PER_PROJECT:
        raise ValueError(f"A project cannot have more than {MAX_PLACES_PER_PROJECT} places.")

    already_added = any(p.external_id == data.external_id for p in project.places)
    if already_added:
        raise ValueError(f"Place '{data.external_id}' is already in this project.")

    try:
        artwork_id = int(data.external_id)
    except (ValueError, TypeError):
        raise ValueError(f"external_id must be a numeric artwork ID, got '{data.external_id}'.")
    artwork = await get_artwork(artwork_id)
    if artwork is False:
        raise ValueError(f"Artwork '{data.external_id}' not found in the Chicago API.")

    place = models.Place(
        project_id=project_id,
        external_id=data.external_id,
        notes=data.notes,
        is_visited=data.is_visited,
    )
    db.add(place)
    db.commit()
    db.refresh(place)
    return place
