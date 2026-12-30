from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app.database import Base
from app.models import Website, Incident, CheckResult
from app import incidents


def test_outage_and_recovery(tmp_path, monkeypatch):

    engine = create_engine(
        f"sqlite:///{tmp_path / 'test.db'}"
    )

    Base.metadata.create_all(engine)

    TestSession = sessionmaker(bind=engine)

    monkeypatch.setattr(
        incidents, "SessionLocal", TestSession
    )

    with TestSession.begin() as db:

        website = Website(
            name="Test Website",
            url="https://example.com"
        )

        db.add(website)
        db.flush()

        website_id = website.id

    # First failed check
    incidents.record_result(
        website_id, "DOWN", 503, 100, None
    )

    # Second failed check
    incidents.record_result(
        website_id, "DOWN", 503, 120, None
    )

    # Website recovers
    incidents.record_result(
        website_id, "UP", 200, 80, None
    )

    with TestSession() as db:

        history = db.scalars(select(Incident)).all()
        checks = db.scalars(select(CheckResult)).all()

        assert len(history) == 1
        assert history[0].ended_at is not None
        assert len(checks) == 3
        assert db.get(Website, website_id).status == "UP"