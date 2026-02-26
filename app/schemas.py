from datetime import date
from typing import List, Optional

from pydantic import BaseModel, field_validator, model_validator


class PlaceCreate(BaseModel):
    external_id: str
    notes: Optional[str] = None
    is_visited: bool = False


class Place(BaseModel):
    id: int
    project_id: int
    external_id: str
    notes: Optional[str] = None
    is_visited: bool

    model_config = {"from_attributes": True}


class ProjectCreate(BaseModel):
    name: str
    description: Optional[str] = None
    start_date: Optional[date] = None
    places: Optional[List[PlaceCreate]] = None

    @field_validator("places")
    @classmethod
    def places_max_ten(cls, v):
        if v is not None and len(v) > 10:
            raise ValueError("A project cannot have more than 10 places on creation.")
        return v


class ProjectUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    start_date: Optional[date] = None


class PlaceUpdate(BaseModel):
    notes: Optional[str] = None
    is_visited: Optional[bool] = None


class Project(BaseModel):
    id: int
    name: str
    description: Optional[str] = None
    start_date: Optional[date] = None
    places: List[Place] = []
    is_complete: bool = False

    @model_validator(mode="after")
    def compute_is_complete(self) -> "Project":
        self.is_complete = bool(self.places) and all(p.is_visited for p in self.places)
        return self

    model_config = {"from_attributes": True}
