"""Activations and the leads credited to them."""

from collections.abc import Callable

from fastapi.testclient import TestClient

from commerceflow.models import Role
from tests.conftest import Headers

FAIR = {
    "name": "Winter fair",
    "channel": "event",
    "starts_on": "2026-12-20",
    "ends_on": "2026-12-26",
    "budget": "20000.00",
}


def test_results_come_from_leads_and_tasks(
    client: TestClient, sign_in: Callable[[Role], Headers]
) -> None:
    headers = sign_in(Role.MANAGER)
    fair = client.post("/api/v1/activations", json=FAIR, headers=headers).json()["data"]
    link = {"activation_id": fair["id"]}
    for value in ("5000.00", "7000.00"):
        lead = {"title": "Tea sets", "source": "event", "estimated_value": value, **link}
        created = client.post("/api/v1/leads", json=lead, headers=headers).json()["data"]
    client.patch(f"/api/v1/leads/{created['id']}", json={"stage": "won"}, headers=headers)
    task = {"title": "Print leaflets", "due_at": "2026-12-19T10:00:00+06:00", **link}
    client.post("/api/v1/tasks", json=task, headers=headers)

    url = f"/api/v1/activations/{fair['id']}"
    changes = {"stage": "running", "spent": "1500.00"}
    result = client.patch(url, json=changes, headers=headers).json()["data"]
    assert (result["leads"], result["won_leads"], result["won_value"]) == (2, 1, "7000.00")
    assert (result["open_tasks"], result["stage"], result["spent"]) == (1, "running", "1500.00")


def test_last_day_cannot_come_first(client: TestClient, sign_in: Callable[[Role], Headers]) -> None:
    headers = sign_in(Role.MANAGER)
    wrong = FAIR | {"ends_on": "2026-12-01"}
    assert client.post("/api/v1/activations", json=wrong, headers=headers).status_code == 422


def test_agents_may_look_but_not_plan(
    client: TestClient, sign_in: Callable[[Role], Headers]
) -> None:
    headers = sign_in(Role.AGENT)
    assert client.get("/api/v1/activations", headers=headers).status_code == 200
    assert client.post("/api/v1/activations", json=FAIR, headers=headers).status_code == 403
