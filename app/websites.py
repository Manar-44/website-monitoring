from fastapi import (
    APIRouter, Depends, HTTPException, Response
)

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Website
from app.schemas import WebsiteCreate, WebsiteUpdate, WebsiteRead
from app.url_policy import validate_target


router = APIRouter(
    prefix="/websites",
    tags=["Websites"]
)


@router.post("/", response_model=WebsiteRead, status_code=201)
def create_website(
    data: WebsiteCreate,
    db: Session = Depends(get_db)
):
    url = str(data.url)

    try:
        validate_target(url)
    except ValueError as error:
        raise HTTPException(400, str(error))

    website = Website(
        name=data.name,
        url=url
    )

    db.add(website)

    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Website already exists")

    db.refresh(website)

    return website


@router.get("/", response_model=list[WebsiteRead])
def get_websites(db: Session = Depends(get_db)):
    websites = db.scalars(select(Website)).all()

    return websites


@router.get("/{website_id}", response_model=WebsiteRead)
def get_website(
    website_id: int,
    db: Session = Depends(get_db)
):
    website = db.get(Website, website_id)

    if website is None:
        raise HTTPException(404, "Website not found")

    return website


@router.patch("/{website_id}", response_model=WebsiteRead)
def update_website(
    website_id: int,
    data: WebsiteUpdate,
    db: Session = Depends(get_db)
):
    website = db.get(Website, website_id)

    if website is None:
        raise HTTPException(404, "Website not found")

    website.name = data.name

    db.commit()
    db.refresh(website)

    return website


@router.delete("/{website_id}", status_code=204)
def delete_website(
    website_id: int,
    db: Session = Depends(get_db)
):
    website = db.get(Website, website_id)

    if website is None:
        raise HTTPException(404, "Website not found")

    db.delete(website)
    db.commit()

    return Response(status_code=204)