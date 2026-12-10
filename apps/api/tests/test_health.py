from datetime import UTC, datetime, timedelta

from sqlalchemy import create_engine

from tests.conftest import make_client
from tests.contract import assert_matches_contract


def test_health_ok_with_real_database(client):
    before = datetime.now(UTC).replace(microsecond=0)
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert_matches_contract(response, operation_id="getHealth")
    body = response.json()
    assert body["status"] == "ok"
    assert body["db"] == "ok"
    # UTC with Z suffix, second precision (contract convention).
    assert body["server_time"].endswith("Z")
    server_time = datetime.strptime(body["server_time"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=UTC)
    assert before <= server_time <= datetime.now(UTC) + timedelta(seconds=1)


def test_health_503_problem_when_database_unreachable():
    unreachable = create_engine(
        "postgresql+psycopg://nobody:nothing@127.0.0.1:1/none", connect_args={"connect_timeout": 1}
    )
    response = make_client(unreachable).get("/api/v1/health")

    assert response.status_code == 503
    assert response.headers["content-type"].startswith("application/problem+json")
    assert_matches_contract(response, operation_id="getHealth")
    body = response.json()
    assert body["code"] == "db_unavailable"
    assert body["status"] == 503
    assert "nothing" not in response.text  # no credentials leak into the error
