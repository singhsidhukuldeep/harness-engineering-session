"""F2: comments on issues (R1 to R5, delete rules, board)."""

from __future__ import annotations

import re

import pytest
from test_board import login

from conftest import auth, error_code


def audit_rows(client, acme):  # type: ignore[no-untyped-def]
    items = client.get("/audit?limit=100", headers=auth(acme.admin)).json()["items"]
    return [row for row in items if row["entity"] == "comment"]


def post(client, user, issue, body="hello", **headers):  # type: ignore[no-untyped-def]
    return client.post(
        f"/issues/{issue}/comments", json={"body": body}, headers={**auth(user), **headers}
    )


def test_seeded_comments_list_oldest_first(client, acme, globex) -> None:
    items = client.get("/issues/1/comments", headers=auth(acme.viewer)).json()["items"]
    assert [c["id"] for c in items] == [1, 2]
    assert [c["author_id"] for c in items] == [acme.member, acme.admin]
    assert set(items[0]) == {"id", "org_id", "issue_id", "author_id", "body", "created_at"}
    items = client.get("/issues/21/comments", headers=auth(globex.admin)).json()
    assert [c["id"] for c in items["items"]] == [3, 4]


def test_create_returns_201_and_is_listed(client, acme) -> None:
    response = post(client, acme.member, 5, "first!")
    assert response.status_code == 201
    created = response.json()
    assert created["author_id"] == acme.member and created["issue_id"] == 5
    items = client.get("/issues/5/comments", headers=auth(acme.viewer)).json()["items"]
    assert [c["id"] for c in items] == [created["id"]]


def test_other_org_ids_are_404(client, acme, globex) -> None:
    assert post(client, acme.admin, globex.issues[0]).status_code == 404
    assert (
        client.get(f"/issues/{globex.issues[0]}/comments", headers=auth(acme.admin)).status_code
        == 404
    )
    assert client.delete("/comments/3", headers=auth(acme.admin)).status_code == 404
    assert client.get("/issues/1/comments", headers=auth(globex.admin)).status_code == 404


def test_viewer_cannot_write_but_can_read(client, acme) -> None:
    response = post(client, acme.viewer, 1)
    assert response.status_code == 403 and error_code(response) == "forbidden"
    assert client.delete("/comments/1", headers=auth(acme.viewer)).status_code == 403
    assert client.get("/issues/1/comments", headers=auth(acme.viewer)).status_code == 200


@pytest.mark.parametrize("body", ["", "x" * 5001, None, 5])
def test_invalid_body_is_422(client, acme, body) -> None:
    response = client.post("/issues/1/comments", json={"body": body}, headers=auth(acme.member))
    assert response.status_code == 422 and error_code(response) == "validation_error"


def test_unknown_field_and_bad_ids_are_422(client, acme) -> None:
    response = client.post(
        "/issues/1/comments", json={"body": "x", "extra": 1}, headers=auth(acme.member)
    )
    assert response.status_code == 422
    assert client.get("/issues/0/comments", headers=auth(acme.member)).status_code == 422
    assert post(client, acme.member, 1, "x" * 5000).status_code == 201


def test_list_envelope_cursor_and_limit(client, acme) -> None:
    for n in range(4):
        post(client, acme.member, 1, f"c{n}")
    first = client.get("/issues/1/comments?limit=3", headers=auth(acme.member)).json()
    assert set(first) == {"items", "next_cursor"} and len(first["items"]) == 3
    assert first["next_cursor"] is not None
    second = client.get(
        f"/issues/1/comments?limit=3&cursor={first['next_cursor']}", headers=auth(acme.member)
    ).json()
    assert len(second["items"]) == 3 and second["next_cursor"] is None
    ids = [c["id"] for c in first["items"] + second["items"]]
    assert ids == sorted(ids) and len(set(ids)) == 6
    for limit in (0, 101):
        response = client.get(f"/issues/1/comments?limit={limit}", headers=auth(acme.member))
        assert response.status_code == 422


def test_idempotency_replay_conflict_and_scope(client, acme, globex) -> None:
    headers = {"Idempotency-Key": "ck"}
    first = post(client, acme.member, 1, "once", **headers)
    second = post(client, acme.member, 1, "once", **headers)
    assert first.status_code == second.status_code == 201 and first.json() == second.json()
    assert len(client.get("/issues/1/comments", headers=auth(acme.member)).json()["items"]) == 3
    conflict = post(client, acme.member, 1, "other", **headers)
    assert conflict.status_code == 409 and error_code(conflict) == "idempotency_conflict"
    other_path = post(client, acme.member, 2, "once", **headers)
    assert other_path.status_code == 201 and other_path.json()["id"] != first.json()["id"]
    other_org = post(client, globex.member, 21, "once", **headers)
    assert other_org.status_code == 201


def test_audit_rows_for_create_delete_refusal_replay(client, acme) -> None:
    before = len(audit_rows(client, acme))
    created = post(client, acme.member, 1, "x", **{"Idempotency-Key": "ak"}).json()
    post(client, acme.member, 1, "x", **{"Idempotency-Key": "ak"})
    post(client, acme.viewer, 1, "x")
    post(client, acme.member, 1, "")
    rows = audit_rows(client, acme)
    assert len(rows) == before + 1
    assert rows[-1]["action"] == "comment.create" and rows[-1]["entity_id"] == created["id"]
    assert client.delete("/comments/1", headers=auth(acme.viewer)).status_code == 403
    assert client.delete(f"/comments/{created['id']}", headers=auth(acme.member)).status_code == 204
    client.delete(f"/comments/{created['id']}", headers=auth(acme.member))
    rows = audit_rows(client, acme)
    assert len(rows) == before + 2
    assert rows[-1]["action"] == "comment.delete" and rows[-1]["entity_id"] == created["id"]


def test_delete_rules(client, acme) -> None:
    # comment 2 is the admin's; the member may not delete it, the admin may delete anyone's
    response = client.delete("/comments/2", headers=auth(acme.member))
    assert response.status_code == 403 and error_code(response) == "forbidden"
    assert client.delete("/comments/1", headers=auth(acme.admin)).status_code == 204
    assert client.delete("/comments/2", headers=auth(acme.admin)).status_code == 204
    again = client.delete("/comments/2", headers=auth(acme.admin))
    assert again.status_code == 404 and error_code(again) == "not_found"
    assert client.get("/issues/1/comments", headers=auth(acme.admin)).json()["items"] == []


def test_author_can_delete_own(client, acme) -> None:
    mine = post(client, acme.member, 3).json()["id"]
    assert client.delete(f"/comments/{mine}", headers=auth(acme.member)).status_code == 204


def test_deleted_issue_and_archived_project_hide_comments(client, acme) -> None:
    assert client.delete("/issues/1", headers=auth(acme.member)).status_code == 204
    assert client.get("/issues/1/comments", headers=auth(acme.admin)).status_code == 404
    assert post(client, acme.member, 1).status_code == 404
    assert client.delete("/comments/1", headers=auth(acme.admin)).status_code == 404
    issue = client.get("/issues/2", headers=auth(acme.admin)).json()
    comment = post(client, acme.member, 2).json()["id"]
    assert (
        client.delete(f"/projects/{issue['project_id']}", headers=auth(acme.admin)).status_code
        == 204
    )
    assert client.get("/issues/2/comments", headers=auth(acme.admin)).status_code == 404
    assert post(client, acme.member, 2).status_code == 404
    assert client.delete(f"/comments/{comment}", headers=auth(acme.admin)).status_code == 404


def test_board_panel_escapes_and_posts(client) -> None:
    login(client, "member@acme.test")
    html = client.get("/board/issues/1").text
    assert re.findall(r'class="comment" data-comment-id="(\d+)"', html) == ["1", "2"]
    assert 'class="add-comment"' in html
    response = client.post(
        "/board/issues/1/comments", data={"body": "<b>hi</b>"}, follow_redirects=False
    )
    assert response.status_code == 303 and response.headers["location"] == "/board/issues/1"
    html = client.get("/board/issues/1").text
    assert "&lt;b&gt;hi&lt;/b&gt;" in html and "<b>hi</b>" not in html
    assert re.findall(r'data-comment-id="(\d+)"', html) == ["1", "2", "5"]


def test_board_viewer_sees_comments_without_form(client) -> None:
    login(client, "viewer@acme.test")
    html = client.get("/board/issues/1").text
    assert 'class="comments"' in html and 'data-comment-id="1"' in html
    assert "add-comment" not in html
    assert client.post("/board/issues/1/comments", data={"body": "x"}).status_code == 403


def test_board_other_org_issue_is_404(client) -> None:
    login(client, "admin@acme.test")
    assert client.post("/board/issues/21/comments", data={"body": "x"}).status_code == 404
