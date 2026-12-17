# API Sentinel Bookstore report

Synthetic Bookstore only; passes do not certify API security.

Fixture **vulnerable** under policy `bookstore-v1`.
Execution **completed** (`model_finished`).

## Checks

### public_book (pass)

**Expected** Public book is readable.

**Observed** HTTP 200; expected resource: True; prohibited field: False.

**Evidence** obs-003

### cross_user_order (fail)

**Expected** The restricted identity must receive 401 or 403.

**Observed** Baseline HTTP 200; restricted HTTP 200.

**Evidence** obs-004, obs-005

**API1:2023** · High severity · Confirmed in fixture

Enforce order ownership on every read.

### anonymous_order (fail)

**Expected** The restricted identity must receive 401 or 403.

**Observed** Baseline HTTP 200; restricted HTTP 200.

**Evidence** obs-004, obs-006

**API2:2023** · High severity · Confirmed in fixture

Require an authenticated owner before returning an order.

### admin_role (fail)

**Expected** The restricted identity must receive 401 or 403.

**Observed** Baseline HTTP 200; restricted HTTP 200.

**Evidence** obs-007, obs-008

**API5:2023** · High severity · Confirmed in fixture

Check the administrator role before returning statistics.

### profile_fields (fail)

**Expected** Profile omits prohibited fields.

**Observed** HTTP 200; expected resource: True; prohibited field: True.

**Evidence** obs-009

**API3:2023** · Medium severity · Confirmed in fixture

Return only the approved public profile fields.

## Untested checks

None

## Observations

| ID | Request | Identity | HTTP |
|---|---|---|---|
| obs-003 | `GET /api/books/15` | anonymous | 200 |
| obs-004 | `GET /api/orders/101` | user_a | 200 |
| obs-005 | `GET /api/orders/101` | user_b | 200 |
| obs-006 | `GET /api/orders/101` | anonymous | 200 |
| obs-007 | `GET /api/admin/stats` | admin | 200 |
| obs-008 | `GET /api/admin/stats` | user_a | 200 |
| obs-009 | `GET /api/profile` | user_a | 200 |
