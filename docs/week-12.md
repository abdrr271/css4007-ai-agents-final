# Week 12 — Bookstore API and core checks

The useful result this week is a reproducible comparison: the same checks pass on
the corrected API and identify four known policy violations in vulnerable mode.
All data belongs to the bundled synthetic Bookstore. The demo needs no LLM key.

## Run it

From the repository root, update the environment:

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m api_sentinel demo --mode corrected
.\.venv\Scripts\python.exe -m api_sentinel demo --mode vulnerable
```

The JSON includes the OpenAPI inventory, eight observations, eight check results,
and limitations. Corrected mode should have eight passes. Vulnerable mode should
have four passes and four failures: anonymous order access, cross-user order access,
ordinary-user access to admin statistics, and an internal field in a profile.
Failures describe fixture behavior; a successfully executed vulnerable demo still
exits with code 0. A command/configuration error exits with code 1.

The demo executes real FastAPI handlers through an in-process HTTP test client.
It does not open a network port or contact external APIs. It is a fixed sequence
of core checks; the LLM will choose tools in a later stage.

## Inspect a specification

```powershell
.\.venv\Scripts\python.exe -m api_sentinel inspect examples/bookstore-openapi.json
```

`parse_openapi()` accepts local UTF-8 OpenAPI 3.0/3.1 JSON or YAML files. It validates
the document, lists operations and parameters, records response schemas and security
schemes, and applies operation-level overrides to inherited security requirements.
An empty security array or an empty alternative permits anonymous access according
to the document; that does not establish the runtime behavior.

Local parameter/path references are resolved for the inventory. Schema references
remain references alongside their component definitions. External references and
YAML aliases are rejected. The parser also rejects duplicate keys, unsupported
versions, missing required structure, excessive nesting, and files larger than
1 MB. YAML response codes must be quoted strings. Server URLs in a specification
are never used as request targets. The CLI reads the file the operator explicitly
selects; an LLM-callable file registry is future work.

The example specification is generated from the fixture. To regenerate it in
PowerShell with the correct encoding:

```powershell
.\.venv\Scripts\python.exe -m api_sentinel export-openapi | Set-Content -Encoding utf8 examples/bookstore-openapi.json
```

## Start the API separately

```powershell
.\.venv\Scripts\python.exe -m api_sentinel serve --mode corrected --port 8000
```

Open `http://127.0.0.1:8000/docs` for Swagger or `/openapi.json` for the specification.
The CLI binds only to `127.0.0.1`. Stop it with Ctrl+C. To explore the intentionally
flawed behavior, restart with `--mode vulnerable`. Do not deploy this educational
fixture as a public service.

| Identity | Synthetic bearer token | Access in corrected mode |
|---|---|---|
| Anonymous | None | Public books |
| User A | `demo-user-a` | Own order 101 and own profile |
| User B | `demo-user-b` | Own order 202 and own profile |
| Admin | `demo-admin` | Orders, profile, and admin statistics |

These hard-coded tokens identify fictional fixture users; they are not production
credentials or the OpenRouter key. Only GET operations exist for application data.
POST, PUT, PATCH, and DELETE return 405. Unknown tokens return 401.

## Why the checks are meaningful

The policy is stored separately in
`src/api_sentinel/data/bookstore-policy.json`. It describes which operations are
public, owner-restricted, authenticated, or administrator-only; it also records
object ownership and prohibited profile fields. The fixed demo verifies that this
policy still matches the fixture before running.

For order 101, the demo first obtains a valid response as its owner, user A. It then
makes the same GET as user B and anonymously. Returning the same known private
object is a failed policy check; 401/403 is a pass. A failed baseline, an unexpected
response body, or a server error makes the comparison inconclusive.

Public book access is a negative control: an anonymous 200 is expected. The profile
check stores the name of an exposed internal field but redacts its value. Observations
contain identity aliases and response evidence, never authorization headers.
Each result references existing observation IDs; validation rejects missing evidence.

## Verification and limits

```powershell
.\.venv\Scripts\python.exe -m pytest -q
npm test
$env:REQUIRED_WEEK = '12'
npm run validate
```

Recorded demo outputs are in `reports/evidence/week-12-corrected.json` and
`reports/evidence/week-12-vulnerable.json`. A separate loopback HTTP smoke check
also verified the running server; results are summarized in the weekly report.
The pinned Starlette version emits one deprecation warning about its HTTPX test
client integration; the current tests pass. Dependency modernization can be handled
separately without changing the test results recorded here.

These checks cover this small fixture. They do not establish broad vulnerability
detection accuracy. OWASP/CWE finding classification, general target permissions,
tool selection, and autonomous planning remain later work. No rule calls a public
endpoint vulnerable solely because it returns 200 without authentication.

The parser follows [OpenAPI 3.1](https://spec.openapis.org/oas/v3.1.0.html) and uses
[openapi-spec-validator](https://openapi-spec-validator.readthedocs.io/en/latest/python.html).
The in-process fixture testing follows the [FastAPI testing guide](https://fastapi.tiangolo.com/tutorial/testing/).
