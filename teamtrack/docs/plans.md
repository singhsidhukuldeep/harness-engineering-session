# Plans

## 20. Roadmap

| Item | Status |
|---|---|
| Idempotency keys for issue creation (R4.6) | planned |
| Remove the legacy /v1 API (CV-03) | planned; waiting for the reporting client to move |
| Split this file into smaller documents | proposed |

None of these items is part of a feature ticket unless the ticket says so.

Known gaps, so nobody is surprised:

- The legacy /v1 API breaks R1 and R3 (section 14). It stays until the reporting client moves.
- Issue creation does not accept `Idempotency-Key` (R4.6).
- `services.legacy` and `repositories.issues.list_all_legacy` exist only for the legacy endpoint.
- The demo token is not secure (CV-22); there is no real login.
- This file is too long, and parts of it repeat each other. See the meeting notes in section 17.
