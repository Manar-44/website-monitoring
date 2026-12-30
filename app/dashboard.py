from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select, func
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Website, CheckResult, Incident

router = APIRouter(tags=["Dashboard"])


@router.get("/websites/{website_id}/stats")
def get_stats(
    website_id: int,
    db: Session = Depends(get_db)
):
    website = db.get(Website, website_id)

    if website is None:
        raise HTTPException(404, "Website not found")

    query = select(func.count()).select_from(CheckResult).where(
        CheckResult.website_id == website_id
    )

    total = db.scalar(
        query.where(CheckResult.status.in_(["UP", "DOWN"]))
    )

    successful = db.scalar(
        query.where(CheckResult.status == "UP")
    )

    uptime = None

    if total > 0:
        uptime = round(successful / total * 100, 2)

    latest = db.scalar(
        select(CheckResult)
        .where(CheckResult.website_id == website_id)
        .order_by(CheckResult.checked_at.desc())
        .limit(1)
    )

    return {
        "total_checks": total,
        "successful_checks": successful,
        "uptime_pct": uptime,
        "last_response_ms": latest.response_ms if latest else None
    }


@router.get("/notifications")
def get_notifications(db: Session = Depends(get_db)):

    rows = db.execute(
        select(Incident, Website)
        .join(Website, Incident.website_id == Website.id)
        .order_by(Incident.started_at.desc())
        .limit(100)
    ).all()

    notifications = []

    for incident, website in rows:

        notifications.append({
            "id": f"{incident.id}-down",
            "message": f"{website.name} is down",
            "timestamp": incident.started_at,
            "type": "DOWN"
        })

        if incident.ended_at is not None:
            notifications.append({
                "id": f"{incident.id}-up",
                "message": f"{website.name} recovered",
                "timestamp": incident.ended_at,
                "type": "UP"
            })

    notifications.sort(
        key=lambda item: item["timestamp"],
        reverse=True
    )

    return notifications[:100]