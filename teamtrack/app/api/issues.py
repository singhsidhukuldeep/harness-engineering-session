from __future__ import annotations

from fastapi import APIRouter, Depends, Header, Query, Response
from sqlalchemy.orm import Session

from app.api.deps import MAX_ID, Id, current_actor, get_db, require_writer
from app.api.pagination import Page, PageParams, decode_cursor, page_params, to_page
from app.api.schemas import (
    AssignIn,
    AuditOut,
    ErrorOut,
    IssueCreate,
    IssueOut,
    IssuePatch,
    Priority,
    Status,
    TransitionIn,
)
from app.services import issues
from app.services.context import Actor

router = APIRouter(tags=["issues"])

PRECONDITION_FAILED = {
    412: {
        "model": ErrorOut,
        "description": "If-Match does not name the issue's current version (precondition_failed).",
    }
}


def _with_etag(issue: object, response: Response) -> IssueOut:
    out = IssueOut.model_validate(issue)
    response.headers["ETag"] = f'"{out.version}"'
    return out


def check_if_match(
    issue_id: Id,
    if_match: str | None = Header(default=None),
    actor: Actor = Depends(require_writer),
    db: Session = Depends(get_db),
) -> int | None:
    """401 and 403 come from require_writer, then 404, then 412. It runs before the body is
    validated, so a stale If-Match beats an invalid body (422). Returns the version to enforce."""
    issues.check_version(issues.get(db, actor, issue_id), if_match)
    return issues.parse_etag(if_match) if if_match is not None else None


@router.get("/issues", response_model=Page[IssueOut])
def search_issues(
    status: Status | None = None,
    priority: Priority | None = None,
    assignee_id: int | None = Query(default=None, ge=1, le=MAX_ID),
    project_id: int | None = Query(default=None, ge=1, le=MAX_ID),
    q: str | None = Query(default=None, min_length=1, max_length=100),
    params: PageParams = Depends(page_params),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
) -> Page[IssueOut]:
    rows, next_after = issues.search(
        db,
        actor,
        status=status,
        priority=priority,
        assignee_id=assignee_id,
        project_id=project_id,
        q=q,
        after=decode_cursor(params.cursor),
        limit=params.limit,
    )
    return to_page(rows, next_after, IssueOut.model_validate)


@router.get("/projects/{project_id}/issues", response_model=Page[IssueOut])
def list_project_issues(
    project_id: Id,
    params: PageParams = Depends(page_params),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
) -> Page[IssueOut]:
    rows, next_after = issues.list_for_project(
        db, actor, project_id, decode_cursor(params.cursor), params.limit
    )
    return to_page(rows, next_after, IssueOut.model_validate)


@router.post("/projects/{project_id}/issues", response_model=IssueOut, status_code=201)
def create_issue(
    project_id: Id,
    body: IssueCreate,
    actor: Actor = Depends(require_writer),
    db: Session = Depends(get_db),
) -> IssueOut:
    issue = issues.create(
        db, actor, project_id, body.title, body.description, body.priority, body.assignee_id
    )
    return IssueOut.model_validate(issue)


@router.get("/issues/{issue_id}", response_model=IssueOut)
def get_issue(
    issue_id: Id,
    response: Response,
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
) -> IssueOut:
    return _with_etag(issues.get(db, actor, issue_id), response)


@router.get("/issues/{issue_id}/history", response_model=Page[AuditOut])
def issue_history(
    issue_id: Id,
    params: PageParams = Depends(page_params),
    actor: Actor = Depends(current_actor),
    db: Session = Depends(get_db),
) -> Page[AuditOut]:
    rows, next_after = issues.history(
        db, actor, issue_id, decode_cursor(params.cursor), params.limit
    )
    return to_page(rows, next_after, AuditOut.model_validate)


@router.patch("/issues/{issue_id}", response_model=IssueOut, responses=PRECONDITION_FAILED)
def update_issue(
    issue_id: Id,
    body: IssuePatch,
    response: Response,
    expected: int | None = Depends(check_if_match),
    actor: Actor = Depends(require_writer),
    db: Session = Depends(get_db),
) -> IssueOut:
    issue = issues.update(db, actor, issue_id, body.model_dump(), expected)
    return _with_etag(issue, response)


@router.post("/issues/{issue_id}/assign", response_model=IssueOut, responses=PRECONDITION_FAILED)
def assign_issue(
    issue_id: Id,
    body: AssignIn,
    response: Response,
    expected: int | None = Depends(check_if_match),
    actor: Actor = Depends(require_writer),
    db: Session = Depends(get_db),
) -> IssueOut:
    issue = issues.assign(db, actor, issue_id, body.assignee_id, expected)
    return _with_etag(issue, response)


@router.post(
    "/issues/{issue_id}/transition", response_model=IssueOut, responses=PRECONDITION_FAILED
)
def transition_issue(
    issue_id: Id,
    body: TransitionIn,
    response: Response,
    expected: int | None = Depends(check_if_match),
    actor: Actor = Depends(require_writer),
    db: Session = Depends(get_db),
) -> IssueOut:
    issue = issues.transition(db, actor, issue_id, body.status, expected)
    return _with_etag(issue, response)


@router.delete("/issues/{issue_id}", status_code=204)
def delete_issue(
    issue_id: Id, actor: Actor = Depends(require_writer), db: Session = Depends(get_db)
) -> Response:
    issues.delete(db, actor, issue_id)
    return Response(status_code=204)
