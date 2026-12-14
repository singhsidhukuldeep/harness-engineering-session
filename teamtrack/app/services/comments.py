from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import Comment
from app.repositories import comments as comments_repo
from app.services import audit, issues, projects
from app.services.context import Actor
from app.services.errors import Forbidden, Invalid, NotFound

MAX_BODY = 5000


def _visible_issue(session: Session, actor: Actor, issue_id: int) -> int:
    """404 for another org's, deleted, or archived-project issues."""
    issue = issues.get(session, actor, issue_id)
    projects.get(session, actor, issue.project_id)
    return issue.id


def list_for_issue(
    session: Session, actor: Actor, issue_id: int, after: int | None, limit: int
) -> tuple[list[Comment], int | None]:
    issue_id = _visible_issue(session, actor, issue_id)
    return comments_repo.list_for_issue(session, actor.org_id, issue_id, after, limit)


def create(
    session: Session, actor: Actor, issue_id: int, body: str, *, commit: bool = True
) -> Comment:
    issue_id = _visible_issue(session, actor, issue_id)
    if not (isinstance(body, str) and 1 <= len(body) <= MAX_BODY):
        raise Invalid("body must be 1 to 5000 characters")
    comment = comments_repo.add(session, actor.org_id, issue_id, actor.user_id, body)
    audit.record(session, actor, "comment.create", "comment", comment.id)
    if commit:
        session.commit()
    return comment


def delete(session: Session, actor: Actor, comment_id: int) -> None:
    comment = comments_repo.get(session, actor.org_id, comment_id)
    if comment is None:
        raise NotFound("comment not found")
    _visible_issue(session, actor, comment.issue_id)
    if comment.author_id != actor.user_id and not actor.is_admin:
        raise Forbidden("only the author or an admin can delete a comment")
    comment_pk = comment.id
    comments_repo.delete(session, comment)
    audit.record(session, actor, "comment.delete", "comment", comment_pk)
    session.commit()
