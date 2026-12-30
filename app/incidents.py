from time import time

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import SessionLocal, get_db
from app.models import Website, CheckResult, Incident
from app.schemas import CheckRead, IncidentRead


router = APIRouter(tags=["Monitoring and Incidents"])


def record_result(
    website_id, status, status_code, response_ms, error
):
    now = time()

    with SessionLocal() as db:

        website = db.get(Website, website_id)

        if website is None:
            return

        result = CheckResult(
            website_id=website_id,
            status=status,
            status_code=status_code,
            response_ms=response_ms,
            checked_at=now,
            error=error
        )

        db.add(result)

        incident = db.scalar(
            select(Incident).where(
                Incident.website_id == website_id,
                Incident.ended_at.is_(None)
            ).limit(1)
        )

        if status == "DOWN" and incident is None:

            if error:
                reason = error
            else:
                reason = f"HTTP {status_code}"

            new_incident = Incident(
                website_id=website_id,
                started_at=now,
                ended_at=None,
                reason=reason
            )

            db.add(new_incident)

        elif status == "UP" and incident is not None:

            incident.ended_at = now

        website.status = status

        db.commit()


@router.get(
    "/incidents",
    response_model=list[IncidentRead]
)
def get_incidents(db: Session = Depends(get_db)):

    incidents = db.scalars(
        select(Incident)
        .order_by(Incident.started_at.desc())
        .limit(100)
    ).all()

    return incidents


@router.get(
    "/websites/{website_id}/checks",
    response_model=list[CheckRead]
)
def get_checks(
    website_id: int,
    db: Session = Depends(get_db)
):
    website = db.get(Website, website_id)

    if website is None:
        raise HTTPException(404, "Website not found")

    checks = db.scalars(
        select(CheckResult)
        .where(CheckResult.website_id == website_id)
        .order_by(CheckResult.checked_at.desc())
        .limit(100)
    ).all()

    return checks