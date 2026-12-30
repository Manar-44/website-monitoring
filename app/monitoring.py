import asyncio
import logging
import httpx

from time import perf_counter
from sqlalchemy import select

from app.database import SessionLocal
from app.models import Website
from app.incidents import record_result
from app.url_policy import validate_target, validate_public_dns


logger = logging.getLogger(__name__)


def check_website(url):

    start = perf_counter()

    try:
        validate_target(url)
        validate_public_dns(url)

        with httpx.Client(
            timeout=5.0,
            follow_redirects=False,
            trust_env=False
        ) as client:

            with client.stream("GET", url) as response:

                end = perf_counter()
                response_ms = round((end - start) * 1000, 2)

                code = response.status_code

                if 200 <= code < 400:
                    status = "UP"
                else:
                    status = "DOWN"

                return status, code, response_ms, None

    except ValueError:
        return "UNKNOWN", None, None, "Target blocked"

    except (httpx.RequestError, OSError) as error:

        end = perf_counter()
        response_ms = round((end - start) * 1000, 2)

        return (
            "DOWN",
            None,
            response_ms,
            type(error).__name__
        )


def monitor_all_websites():

    with SessionLocal() as db:
        websites = db.execute(
            select(Website.id, Website.url)
        ).all()

    for website_id, url in websites:

        try:
            result = check_website(url)

            record_result(website_id, *result)

        except Exception:
            logger.exception(
                "Check failed for website %s",
                website_id
            )


async def monitoring_loop(stop_event):

    while not stop_event.is_set():

        try:
            await asyncio.to_thread(monitor_all_websites)

        except Exception:
            logger.exception("Monitoring cycle failed")

        try:
            await asyncio.wait_for(
                stop_event.wait(),
                timeout=30
            )

        except TimeoutError:
            pass