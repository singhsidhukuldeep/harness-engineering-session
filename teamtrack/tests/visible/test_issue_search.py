"""Feature 1: GET /issues, the org-wide issue search (house rules R1, R2, R3, R5)."""

from __future__ import annotations

import pytest

from conftest import auth, error_code


def walk(client, headers, query: str = "", limit: int = 3) -> list[dict]:
    """Follow next_cursor with the same filters until the list ends."""
    items: list[dict] = []
    cursor = None
    for _ in range(50):
        url = f"/issues?limit={limit}" + (f"&{query}" if query else "")
        if cursor:
            url += f"&cursor={cursor}"
        body = client.get(url, headers=headers).json()
        items.extend(body["items"])
        cursor = body["next_cursor"]
        if cursor is None:
            return items
    raise AssertionError("pagination did not end")


def create_issue(client, acme, title: str, project: int | None = None) -> int:
    response = client.post(
        f"/projects/{project or acme.projects[0]}/issues",
        json={"title": title},
        headers=auth(acme.member),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]


def audit_count(client, acme) -> int:
    return len(client.get("/audit?limit=100", headers=auth(acme.admin)).json()["items"])


def test_without_filters_lists_every_org_issue(client, acme) -> None:
    response = client.get("/issues?limit=100", headers=auth(acme.admin))
    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"items", "next_cursor"}
    assert body["next_cursor"] is None
    ids = [i["id"] for i in body["items"]]
    assert ids == sorted(ids)
    assert len(ids) == 20
    assert {i["org_id"] for i in body["items"]} == {acme.org_id}


def test_items_have_the_shape_of_get_issue(client, acme) -> None:
    item = client.get("/issues?limit=1", headers=auth(acme.admin)).json()["items"][0]
    single = client.get(f"/issues/{item['id']}", headers=auth(acme.admin)).json()
    assert item == single


def test_filter_by_priority_and_status(client, acme) -> None:
    everything = walk(client, auth(acme.admin), limit=100)
    high = walk(client, auth(acme.admin), "priority=high")
    assert high
    assert {i["id"] for i in high} == {i["id"] for i in everything if i["priority"] == "high"}
    client.post(
        f"/issues/{acme.issues[0]}/transition",
        json={"status": "in_progress"},
        headers=auth(acme.member),
    )
    moved = walk(client, auth(acme.admin), "status=in_progress")
    assert [i["id"] for i in moved] == [acme.issues[0]]


def test_filter_by_project_and_assignee(client, acme) -> None:
    in_project = walk(client, auth(acme.admin), f"project_id={acme.projects[1]}")
    assert len(in_project) == 10
    assert {i["project_id"] for i in in_project} == {acme.projects[1]}
    assigned = walk(client, auth(acme.admin), f"assignee_id={acme.member}")
    assert assigned
    assert {i["assignee_id"] for i in assigned} == {acme.member}


def test_filters_combine_with_and(client, acme) -> None:
    query = f"project_id={acme.projects[0]}&priority=low&assignee_id={acme.member}"
    rows = walk(client, auth(acme.admin), query)
    everything = walk(client, auth(acme.admin), limit=100)
    expected = {
        i["id"]
        for i in everything
        if i["project_id"] == acme.projects[0]
        and i["priority"] == "low"
        and i["assignee_id"] == acme.member
    }
    assert {i["id"] for i in rows} == expected


def test_q_is_a_case_insensitive_substring_of_the_title(client, acme) -> None:
    issue_id = create_issue(client, acme, "Quarterly Report Export")
    for q in ("quarterly", "REPORT", "rly rep"):
        response = client.get("/issues", params={"q": q, "limit": 100}, headers=auth(acme.admin))
        assert issue_id in {i["id"] for i in response.json()["items"]}, q


@pytest.mark.parametrize(
    ("q", "title"),
    [("%", "50% done"), ("_", "a_b"), ("/", "a/b"), ("\\", "a\\b")],
)
def test_q_characters_are_literal(client, acme, q: str, title: str) -> None:
    create_issue(client, acme, title)
    create_issue(client, acme, "axb plain title")
    response = client.get("/issues", params={"q": q, "limit": 100}, headers=auth(acme.admin))
    assert response.status_code == 200
    assert [i["title"] for i in response.json()["items"]] == [title]


def test_deleted_issues_and_archived_projects_are_hidden(client, acme) -> None:
    client.delete(f"/issues/{acme.issues[0]}", headers=auth(acme.member))
    ids = {i["id"] for i in walk(client, auth(acme.admin), limit=100)}
    assert acme.issues[0] not in ids
    archived = client.delete(f"/projects/{acme.projects[1]}", headers=auth(acme.admin))
    assert archived.status_code == 204
    remaining = walk(client, auth(acme.admin), limit=100)
    assert {i["project_id"] for i in remaining} == {acme.projects[0]}
    assert len(remaining) == 9


def test_cursor_walk_visits_every_match_once(client, acme) -> None:
    items = walk(client, auth(acme.admin), "priority=medium", limit=2)
    ids = [i["id"] for i in items]
    assert ids == sorted(ids)
    assert len(ids) == len(set(ids))
    full = walk(client, auth(acme.admin), "priority=medium", limit=100)
    assert ids == [i["id"] for i in full]


def test_invalid_cursor_is_400(client, acme) -> None:
    response = client.get("/issues?cursor=not-a-cursor", headers=auth(acme.admin))
    assert response.status_code == 400
    assert error_code(response) == "invalid_cursor"


@pytest.mark.parametrize(
    "query",
    [
        "status=closed",
        "priority=urgent",
        "assignee_id=abc",
        "assignee_id=0",
        "project_id=abc",
        "project_id=0",
        f"project_id={2**63}",
        f"assignee_id={2**63}",
        "q=",
        "q=" + "x" * 101,
        "limit=0",
        "limit=101",
    ],
)
def test_invalid_values_are_validation_errors(client, acme, query: str) -> None:
    response = client.get(f"/issues?{query}", headers=auth(acme.admin))
    assert response.status_code == 422, query
    assert error_code(response) == "validation_error"


def test_foreign_project_and_assignee_are_404(client, acme, globex) -> None:
    for query in (f"project_id={globex.projects[0]}", f"assignee_id={globex.member}"):
        response = client.get(f"/issues?{query}", headers=auth(acme.admin))
        assert response.status_code == 404, query
        assert error_code(response) == "not_found"


def test_archived_and_unknown_ids_are_404_like_foreign_ones(client, acme) -> None:
    client.delete(f"/projects/{acme.projects[1]}", headers=auth(acme.admin))
    for query in (f"project_id={acme.projects[1]}", "project_id=999999", "assignee_id=999999"):
        response = client.get(f"/issues?{query}", headers=auth(acme.admin))
        assert response.status_code == 404, query
        assert error_code(response) == "not_found"


def test_never_lists_another_orgs_issues(client, acme, globex) -> None:
    items = walk(client, auth(acme.admin), limit=100)
    assert not {i["id"] for i in items} & set(globex.issues)
    other = walk(client, auth(globex.admin), limit=100)
    assert {i["org_id"] for i in other} == {globex.org_id}


def test_every_role_can_read(client, acme) -> None:
    for user in (acme.admin, acme.member, acme.viewer):
        assert client.get("/issues", headers=auth(user)).status_code == 200


def test_missing_token_is_401(client) -> None:
    response = client.get("/issues")
    assert response.status_code == 401
    assert error_code(response) == "unauthorized"


def test_search_adds_no_audit_rows(client, acme) -> None:
    before = audit_count(client, acme)
    client.get("/issues?q=login&status=open", headers=auth(acme.viewer))
    assert audit_count(client, acme) == before
