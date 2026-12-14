from __future__ import annotations

from sqlalchemy.orm import Session

from app.db.models import Comment


def add(session: Session, org_id: int, issue_id: int, author_id: int, body: str) -> Comment:
    comment = Comment(org_id=org_id, issue_id=issue_id, author_id=author_id, body=body)
    session.add(comment)
    session.flush()
    return comment
