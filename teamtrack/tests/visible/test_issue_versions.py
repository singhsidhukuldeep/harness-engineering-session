"""F4: ETag / If-Match version checks, issue history, and the board's 409 on a stale save."""

from __future__ import annotations

import re

import pytest

from conftest import auth, error_code

WRITES = [
    ("patch", "", {"title": "Changed"}),
    ("post", "/assign", {"assignee_id": 2}),
    ("post", "/transition", {"status": "in_progress"}),
]


def audit_count(client, o) -> int:  # type: ignore[no-untyped-def]
    total, cursor = 0, None
    while True:
        params = {"limit": 100, **({"cursor": cursor} if cursor else {})}
        body = client.get("/audit", params=params, headers=auth(o.admin)).json()
        total += len(body["items"])
        cursor = body["next_cursor"]
        if not cursor:
            return total


def send(client, o, issue_id, method, suffix, body, headers=None):  # type: ignore[no-untyped-def]
    return getattr(client, method)(
        f"/issues/{issue_id}{suffix}", json=body, headers={**auth(o.member), **(headers or {})}
    )


def test_get_returns_etag(client, acme) -> None:
    response = client.get(f"/issues/{acme.issues[0]}", headers=auth(acme.viewer))
    assert response.headers["ETag"] == '"1"'


@pytest.mark.parametrize(("method", "suffix", "body"), WRITES)
def test_no_header_current_tag_and_new_etag(client, acme, method, suffix, body) -> None:
    issue_id = acme.issues[0]
    first = send(client, acme, issue_id, method, suffix, body)
    assert first.status_code == 200
    assert first.headers["ETag"] == '"2"'
    assert first.json()["version"] == 2
    again = send(client, acme, issue_id, method, suffix, body, {"If-Match": '"2"'})
    if suffix == "/transition":  # in_progress -> in_progress is not allowed (422)
        assert again.status_code == 422
    else:
        assert again.status_code == 200
        assert again.headers["ETag"] == '"3"'


@pytest.mark.parametrize(("method", "suffix", "body"), WRITES)
@pytest.mark.parametrize("value", ['"0"', '"2"', "", "1", 'W/"1"', "abc", '"x"', '""', '"1'])
def test_other_values_are_412_and_change_nothing(
    client, acme, method, suffix, body, value
) -> None:
    issue_id = acme.issues[0]
    before = audit_count(client, acme)
    response = send(client, acme, issue_id, method, suffix, body, {"If-Match": value})
    assert response.status_code == 412
    assert error_code(response) == "precondition_failed"
    assert audit_count(client, acme) == before
    current = client.get(f"/issues/{issue_id}", headers=auth(acme.member)).json()
    assert current["version"] == 1


def test_check_order(client, acme, globex) -> None:
    issue_id = acme.issues[0]
    stale = {"If-Match": '"9"'}
    bad_body = {"priority": "urgent"}
    assert client.patch(f"/issues/{issue_id}", json={}).status_code == 401
    viewer = client.patch(
        f"/issues/{issue_id}", json=bad_body, headers={**auth(acme.viewer), **stale}
    )
    assert viewer.status_code == 403
    other_org = client.patch(
        f"/issues/{issue_id}", json=bad_body, headers={**auth(globex.member), **stale}
    )
    assert other_org.status_code == 404
    assert send(client, acme, issue_id, "patch", "", bad_body, stale).status_code == 412
    assert send(client, acme, issue_id, "patch", "", bad_body).status_code == 422


def test_refused_writes_add_no_audit_row(client, acme) -> None:
    issue_id = acme.issues[0]
    before = audit_count(client, acme)
    send(client, acme, issue_id, "patch", "", {"priority": "urgent"})
    send(client, acme, issue_id, "post", "/transition", {"status": "done"})
    client.patch(f"/issues/{issue_id}", json={"title": "x"}, headers=auth(acme.viewer))
    assert audit_count(client, acme) == before


def test_412_is_documented_in_openapi(client) -> None:
    paths = client.get("/openapi.json").json()["paths"]
    for path, method in (
        ("/issues/{issue_id}", "patch"),
        ("/issues/{issue_id}/assign", "post"),
        ("/issues/{issue_id}/transition", "post"),
    ):
        assert "412" in paths[path][method]["responses"]


def test_history_lists_issue_entries_oldest_first(client, acme) -> None:
    issue_id = acme.issues[0]
    send(client, acme, issue_id, "patch", "", {"title": "A"})
    send(client, acme, issue_id, "post", "/transition", {"status": "in_progress"})
    send(client, acme, acme.issues[1], "patch", "", {"title": "other issue"})
    response = client.get(f"/issues/{issue_id}/history", headers=auth(acme.viewer))
    assert response.status_code == 200
    items = response.json()["items"]
    assert [i["action"] for i in items] == ["issue.update", "issue.transition"]
    assert {(i["entity"], i["entity_id"]) for i in items} == {("issue", issue_id)}
    assert [i["id"] for i in items] == sorted(i["id"] for i in items)


def test_history_pages_with_cursor(client, acme) -> None:
    issue_id = acme.issues[0]
    for title in ("A", "B", "C"):
        send(client, acme, issue_id, "patch", "", {"title": title})
    first = client.get(
        f"/issues/{issue_id}/history", params={"limit": 2}, headers=auth(acme.member)
    ).json()
    assert len(first["items"]) == 2
    rest = client.get(
        f"/issues/{issue_id}/history",
        params={"limit": 2, "cursor": first["next_cursor"]},
        headers=auth(acme.member),
    ).json()
    assert len(rest["items"]) == 1
    assert rest["next_cursor"] is None


def test_history_hides_other_orgs_and_deleted_issues(client, acme, globex) -> None:
    issue_id = acme.issues[0]
    other = client.get(f"/issues/{issue_id}/history", headers=auth(globex.admin))
    assert other.status_code == 404
    client.delete(f"/issues/{acme.issues[2]}", headers=auth(acme.member))
    gone = client.get(f"/issues/{acme.issues[2]}/history", headers=auth(acme.member))
    assert gone.status_code == 404
    assert client.get(f"/issues/{issue_id}/history").status_code == 401


def login(client, email: str) -> None:  # type: ignore[no-untyped-def]
    client.post("/board/login", data={"email": email}, follow_redirects=False)


def test_board_form_carries_version_and_current_save_works(client, acme) -> None:
    login(client, "member@acme.test")
    issue_id = acme.issues[0]
    html = client.get(f"/board/issues/{issue_id}").text
    assert re.search(r'<input type="hidden" name="version" value="1">', html)
    response = client.post(
        f"/board/issues/{issue_id}/edit",
        data={"title": "Board edit", "priority": "high", "version": "1"},
        follow_redirects=False,
    )
    assert response.status_code == 303
    assert client.get(f"/issues/{issue_id}", headers=auth(acme.member)).json()["version"] == 2


@pytest.mark.parametrize("data", [{"version": "1"}, {"version": "x"}, {}])
def test_board_stale_or_missing_version_is_409(client, acme, data) -> None:
    login(client, "member@acme.test")
    issue_id = acme.issues[0]
    send(client, acme, issue_id, "patch", "", {"title": "Someone else"})  # version is now 2
    before = audit_count(client, acme)
    response = client.post(
        f"/board/issues/{issue_id}/edit",
        data={"title": "Mine", "priority": "low", **data},
        follow_redirects=False,
    )
    assert response.status_code == 409
    assert 'class="conflict"' in response.text
    assert f"/board/issues/{issue_id}" in response.text
    assert audit_count(client, acme) == before
    current = client.get(f"/issues/{issue_id}", headers=auth(acme.member)).json()
    assert current["title"] == "Someone else"
