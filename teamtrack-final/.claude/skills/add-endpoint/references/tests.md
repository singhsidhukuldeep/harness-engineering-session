# Tests for an endpoint

Add them to a new file in `tests/visible/`. Use the fixtures from `tests/visible/conftest.py`
(`client`, `acme`, `globex`) and import `auth` and `error_code` from the conftest, the way
`tests/visible/test_lists.py` and `tests/visible/test_tenant_isolation.py` do. Take ids from the
`acme` and `globex` fixtures, never literal numbers.

## Every endpoint

| Test | What it asserts | Rule |
|---|---|---|
| happy path | as the Acme member, the expected rows or the expected change | the ticket |
| other org's id | a Globex id in the path or the query gives 404 and `error_code` is `not_found` | R1.2 |
| body id from another org | a Globex id in the body gives 422 (`invalid_assignee`, `invalid_user`) | R1.4, CV-25 |
| no token | 401 `unauthorized` | R2 |

## Lists

| Test | What it asserts | Rule |
|---|---|---|
| only my org | every item belongs to Acme, even across several projects | R1.5 |
| envelope | the body has exactly `items` and `next_cursor` | R3.1 |
| cursor walk | a small `limit` visits every row once, ascending id, ending with `next_cursor` null | R3.2 |
| limit bounds | `limit` of 0 or 101 gives 422 `validation_error` | R3.2, R3.5 |
| bad cursor | an undecodable `cursor` gives 400 `invalid_cursor` | R3.7 |
| hidden rows | soft-deleted issues and archived projects never appear | CV-06, CV-07 |
| no audit row | `GET /audit` as the admin shows the same count before and after | R5.2 |

## Writes

| Test | What it asserts | Rule |
|---|---|---|
| viewer | `auth(acme.viewer)` gets 403 `forbidden` | R2.1 |
| one audit row | the audit count goes up by exactly one, with the right action name | R5.1 |
| refused write | a 403, 404 or 422 adds no audit row | R5.1 |
| status code | 201 for a create, 204 for a delete, 200 otherwise | R3.6 |
| retry | a create with the same `Idempotency-Key` twice leaves one record | R4.2 |
