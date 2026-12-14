from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.base import utcnow
from app.db.models import AuditEntry, Issue
from app.repositories import issues as issues_repo
from app.repositories import users as users_repo
from app.services import audit, projects, users
from app.services.context import Actor
from app.services.errors import Invalid, NotFound, ServiceError

PRIORITIES = frozenset({"low", "medium", "high"})


class PreconditionFailed(ServiceError):
    """The caller edited an older (or malformed) version of the issue."""

    status_code = 412
    code = "precondition_failed"


def parse_etag(value: str) -> int | None:
    """Version in a strong ETag such as "3"; None for anything else (empty, W/"3", text)."""
    if len(value) >= 3 and value[0] == '"' and value[-1] == '"':
        digits = value[1:-1]
        if digits.isascii() and digits.isdigit():
            return int(digits)
    return None


def check_version(issue: Issue, if_match: str | None) -> None:
    """No If-Match: allowed. Otherwise it must be the issue's current ETag."""
    if if_match is not None and parse_etag(if_match) != issue.version:
        raise PreconditionFailed("the issue was changed by someone else; reload it and retry")


def _expect(issue: Issue, expected_version: int | None) -> None:
    if expected_version is not None and issue.version != expected_version:
        raise PreconditionFailed("the issue was changed by someone else; reload it and retry")

TRANSITIONS: dict[str, frozenset[str]] = {
    "open": frozenset({"in_progress"}),
    "in_progress": frozenset({"open", "done"}),
    "done": frozenset({"open"}),
}


def _validate(title: object = None, description: object = None, priority: object = None) -> None:
    """Field rules enforced here so every caller (API, board, scripts) gets them."""
    if title is not None and not (isinstance(title, str) and 1 <= len(title.strip()) <= 200):
        raise Invalid("title must be 1 to 200 characters")
    if description is not None and not (
        isinstance(description, str) and len(description) <= 10_000
    ):
        raise Invalid("description must be at most 10,000 characters")
    if priority is not None and priority not in PRIORITIES:
        raise Invalid("priority must be one of: low, medium, high")


def get(session: Session, actor: Actor, issue_id: int) -> Issue:
    issue = issues_repo.get(session, actor.org_id, issue_id)
    if issue is None:
        raise NotFound("issue not found")
    return issue


def list_for_project(
    session: Session, actor: Actor, project_id: int, after: int | None, limit: int
) -> tuple[list[Issue], int | None]:
    project = projects.get(session, actor, project_id)
    return issues_repo.list_for_project(session, actor.org_id, project.id, after, limit)


def search(
    session: Session,
    actor: Actor,
    *,
    status: str | None,
    priority: str | None,
    assignee_id: int | None,
    project_id: int | None,
    q: str | None,
    after: int | None,
    limit: int,
) -> tuple[list[Issue], int | None]:
    # Ids in the query are resolved inside the org first: another org's, archived or missing
    # ids all become NotFound (404), never a 403 or a 422.
    if project_id is not None:
        projects.get(session, actor, project_id)
    if assignee_id is not None:
        users.get(session, actor, assignee_id)
    return issues_repo.search(
        session,
        actor.org_id,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        project_id=project_id,
        q=q,
        after=after,
        limit=limit,
    )


def _check_assignee(session: Session, actor: Actor, assignee_id: int | None) -> None:
    if assignee_id is not None and users_repo.get(session, actor.org_id, assignee_id) is None:
        raise Invalid("assignee must belong to your organization", code="invalid_assignee")


def _touch(issue: Issue) -> None:
    issue.version += 1
    issue.updated_at = utcnow()


def create(
    session: Session,
    actor: Actor,
    project_id: int,
    title: str,
    description: str,
    priority: str,
    assignee_id: int | None,
) -> Issue:
    project = projects.get(session, actor, project_id)
    _validate(title, description, priority)
    _check_assignee(session, actor, assignee_id)
    issue = issues_repo.add(
        session, actor.org_id, project.id, title, description, priority, assignee_id, actor.user_id
    )
    audit.record(session, actor, "issue.create", "issue", issue.id)
    session.commit()
    return issue


def update(
    session: Session,
    actor: Actor,
    issue_id: int,
    changes: dict[str, object],
    expected_version: int | None = None,
) -> Issue:
    issue = get(session, actor, issue_id)
    _expect(issue, expected_version)
    _validate(changes.get("title"), changes.get("description"), changes.get("priority"))
    for field in ("title", "description", "priority"):
        if changes.get(field) is not None:
            setattr(issue, field, changes[field])
    _touch(issue)
    audit.record(session, actor, "issue.update", "issue", issue.id)
    session.commit()
    return issue


def assign(
    session: Session,
    actor: Actor,
    issue_id: int,
    assignee_id: int | None,
    expected_version: int | None = None,
) -> Issue:
    issue = get(session, actor, issue_id)
    _expect(issue, expected_version)
    _check_assignee(session, actor, assignee_id)
    issue.assignee_id = assignee_id
    _touch(issue)
    audit.record(session, actor, "issue.assign", "issue", issue.id)
    session.commit()
    return issue


def transition(
    session: Session,
    actor: Actor,
    issue_id: int,
    status: str,
    expected_version: int | None = None,
) -> Issue:
    issue = get(session, actor, issue_id)
    _expect(issue, expected_version)
    if status not in TRANSITIONS.get(issue.status, frozenset()):
        raise Invalid(
            f"cannot move an issue from {issue.status} to {status}", code="invalid_transition"
        )
    issue.status = status
    _touch(issue)
    audit.record(session, actor, "issue.transition", "issue", issue.id)
    session.commit()
    return issue


def delete(session: Session, actor: Actor, issue_id: int) -> None:
    issue = get(session, actor, issue_id)
    issue.deleted_at = utcnow()
    _touch(issue)
    audit.record(session, actor, "issue.delete", "issue", issue.id)
    session.commit()


def history(
    session: Session, actor: Actor, issue_id: int, after: int | None, limit: int
) -> tuple[list[AuditEntry], int | None]:
    issue = get(session, actor, issue_id)
    return audit.list_for_entity(session, actor, "issue", issue.id, after, limit)
