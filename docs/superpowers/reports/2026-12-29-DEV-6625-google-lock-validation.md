# DEV-6625 Google Workspace fork lock validation

## 1. Summary

Level L3 (the dependency bump reaches authentication and the MCP transport, and the request limit is a contract agent-service relies on). Ready with caveats. The resolution retains FastMCP 3.x (3.4.18), moves the MCP library from 1.28.1 to 1.30.0 and updates OpenTelemetry to 1.46.2.

Behaviour changes, compared with main:

- **Request body limit on `/mcp`: 36 MiB, explicit.** main had none; mcp 1.30.0 added a 4 MiB default that FastMCP neither sets nor exposes, which made inline uploads above about 3 MiB fail with `413 Request body too large`. The server now sets 36 MiB. This fits a 25 MB Gmail attachment (33.4 MiB in base64). Inline Drive uploads above about 26 MiB are now refused with 413, although the code declares 100 MB inline and main accepted it: the pod limit of 768Mi cannot hold it (a 100 MiB file peaked at 882 MiB RSS). Larger files go through `fileUrl`.
- **Sessions idle for 30 minutes now expire** and their ID answers 404; the client must initialize again. mcp-service drops idle sessions after 900 s and handles the 404.
- **At most 10,000 concurrent sessions**; a request that would open another one gets 503.
- **PDF text:** pypdf 7.4.2 stops a page above its parsing limit. That page is now replaced by `[Page N skipped: too large to extract text]` and the other pages are kept.
- Tool schemas are unchanged.

Feedback applied: the body limit, these behaviour changes in the report, the per-page PDF error and the full test suite. Other review findings were left out of scope.

## 2. Affected endpoints

- `POST /mcp`, every tool (direct): body limit and session defaults. Inline uploads (`create_drive_file`, `import_to_google_*`, `draft_gmail_message`, `send_gmail_message`) are the ones large enough to reach the limit.
- Drive file content reading, PDF path (direct): per-page error handling.
- Authentication, protocol and telemetry used by the image (indirect): dependency updates.

## 3. Evidence per scenario

- Python 3.11 Linux runtime export, selected for amd64 and arm64. pip-audit 2.10.1 inspected 96 package/version pins and reported zero vulnerabilities without suppressions.
- The locked environment installed and the CLI help command succeeded. The installed Google API client warns of future Python 3.11 support removal.
- Regression tests through the real HTTP app: a 25 MB attachment reaches the tool; a body above 36 MiB gets 413 and the tool does not run. Before the fix the first failed with 413. PASS.
- `main.py --transport streamable-http` booted as in the image, stateful session, `create_drive_file` and `draft_gmail_message` over TCP. No Google credential was used, so each tool that was reached answered with its authentication refusal (also on main, the source of the tracebacks in the log). PASS.

| Inline file | main | this branch |
| --- | --- | --- |
| 3.1 MiB | 200, tool reached | 200, tool reached (4 MiB default refused it) |
| 25 MiB | 200, tool reached | 200, tool reached |
| 27 MiB | 200, tool reached | 413 |

- Peak RSS of one server process, Google API calls stubbed, both tools succeeding (baseline 146 MiB):

| Upload | 1 request | 2 concurrent | 3 concurrent |
| --- | --- | --- | --- |
| Drive 25 MiB | 306 MiB | 441 MiB | 565 MiB |
| Gmail 25 MiB | 433 MiB | 689 MiB | 885 MiB |

- Drive with the limit raised only for measurement: 50 MiB peaked at 498 MiB, 75 MiB at 690 MiB, 100 MiB at 882 MiB.
- PDF: a 3-page file whose page 2 really exceeds pypdf's token limit returns pages 1 and 3 and the skip notice. PASS.
- Full suite on the code commit: 2509 passed, 2 skipped on the clean run. Three of four runs had one failure each, none in touched code: `tests/auth/test_port_resolver.py::test_raises_when_all_ports_held` twice (`Address already in use`) and `tests/gmail/test_gmail_batch_retry.py::test_message_retry_uses_three_backoffs` once (passes alone, 3 runs of its file). main gave 2506 passed, 2 skipped in one run.

## 4. Bugs fixed

- Inline uploads above about 3 MiB refused with 413. Cause: the new mcp default. Fix in `core/server.py`; test `tests/core/test_request_body_limit.py`.
- One dense PDF page dropped the text of the whole file. Cause: the pypdf limit error escaped the page loop. Fix in `core/utils.py`; test in `tests/core/test_pdf_image_utils.py`.

## 5. Problems needing decision

None blocking. Assumption: 36 MiB is the largest safe bound for the current pod, set by the costlier path (Gmail), since the limit covers the whole endpoint.

Caveat: the limit is per request and nothing limits concurrency. About three simultaneous 25 MB Gmail drafts exceed 768Mi. main had the same exposure, with no size limit at all.

## 6. Pending

Authenticated Google Workspace operations against dev are pending the consumer deployment. The PR has no CI runs.

## 7. Conclusion

The lock passes the runtime dependency audit. Inline uploads work up to the new limit; Drive inline uploads above about 26 MiB are the one capability lost against main.

## 8. Post-merge criteria

- [ ] Confirm the consumer image uses the reviewed fork commit, runs the dependency-audit job, and retains its tool schema and authenticated dev behavior.
- [ ] In dev, `draft_gmail_message` with a 4 MB inline attachment succeeds through the deployed `mcp-google`.
