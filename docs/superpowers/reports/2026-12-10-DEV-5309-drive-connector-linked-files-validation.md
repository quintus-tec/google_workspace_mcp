# DEV-5309 Google Drive file delivery validation

## 1. Summary

L3 covers the cross-service MCP response contract and request-scoped OAuth identity. The production source pin for mcp-servers is `c9e0b85cbf5a9cc5375bd727a12a566a60a55348`. The additional helper tests in `ec8b438` do not change the packaged source.

Verdict **ready with caveats**. All 14 local HTTP checks passed against the worktree, with Google UserInfo and Drive API responses supplied at the external boundary. The scope included shortcut resolution, copy limits, native export, OAuth subject selection, and a subsequent call without a delivery header. The live dev Google Drive account and image are pending as release validation.

The affected pytest slice covered seven files and passed 244 tests, including 85 in `tests/gdrive/test_drive_download.py`. Ruff lint and format checks passed on all three changed Python files. The frozen environment setup left `uv.lock` untouched. GitHub Actions runs the full suite.

Mutation testing restored the two implementation files from `origin/main`. Twelve link-specific cases then failed and 14 copy and error regression guards passed as expected. The passing guards cover the existing fallback, invalid format, and unsupported native type behavior. The worktree was restored afterward. The only pytest warning was Google API Core's Python 3.11 support notice for October 2027.

An independent general and simplification review reported no findings and reproduced all 85 Drive download tests. The packaged `gdrive` source matches the production pin.

The tool description now omits the size limit so the model can request large linked files. Copy downloads retain their byte limit. The focused tool and provider-fixture suite passed all 85 tests. It emitted the existing Google dependency warning for Python 3.11.

## 2. Affected endpoints

- `POST /mcp` with `tools/call` for `download_drive_file` negotiates a reference when the HTTP delivery header and OAuth subject allow it. The tool resolves the Drive item and can return without fetching media.
- `POST /mcp` with `tools/list` exposes the tool schema consumed by the platform. Validation compared the entire tool entry with `origin/main` under the same passthrough OAuth configuration.
- `GET /health` was the smoke check for the local worktree server.

## 3. Evidence per scenario

The local Uvicorn instance served the worktree with the production Streamable HTTP routing and OAuth passthrough middleware. HTTP JSON-RPC exercised that server with process-local fixture credentials. The Google UserInfo resolution and Drive API client were the only stubbed upstream boundaries. Neither a real Google credential nor a local backing database was needed.

| Check | HTTP request | Observed result | Outcome |
| --- | --- | --- | --- |
| Runtime health | `GET /health` | HTTP 200 | PASS |
| Tool metadata | `POST /mcp`, `tools/list` | HTTP 200. The complete tool entry matched `origin/main` at `28558c02cde1f27a66d753025544529f340fc17f`. `file_id` was required, `export_format` was optional, and no structured output schema was published. | PASS |
| Shared shortcut and large parquet | `tools/call` with `file_id=shortcut` and `X-Quintus-File-Delivery: LiNk` | HTTP 200 with one text block containing `{"linkAsFile":true,"provider":"gdrive","fileId":"target","driveId":"shared","exportMime":null,"name":"report.parquet","mimeType":"application/vnd.apache.parquet","account":"google-account-a"}`. The target declared 200 MiB. The resolver looked up the shortcut and target with shared drive support. Exactly one UserInfo lookup and zero Drive media requests occurred. The unit test also verified the temporary directory stayed empty. | PASS |
| Large copy limit | Same shortcut without the delivery header | HTTP 200 with the existing 200.0 MB size error and the 15 MB limit. Zero media requests. | PASS |
| Native Sheet | `file_id=sheet`, no export format, with the link header and a UserInfo `sub` fixture | HTTP 200 with `name=Budgets.xlsx`, `driveId=null`, and both MIME fields set to XLSX. The account came from `sub`. There was one UserInfo lookup and zero Drive export requests. Targeted pytest also checked DOCX and PPTX mappings. | PASS |
| Later copy | `file_id=small` with the link header and then without it | First call returned `linkAsFile` with zero media requests. The second returned `storeAsFile` and the expected base64 bytes from one media request. | PASS |
| Other header value | `file_id=small`, `X-Quintus-File-Delivery: content` | HTTP 200 with `storeAsFile`. | PASS |
| Missing Google account ID | `file_id=small` with the link header and an authenticated email whose UserInfo supplied no `id` or `sub` | HTTP 200 with `storeAsFile` and a warning that omitted credentials. | PASS |
| Unsupported link export | `file_id=sheet`, `export_format=csv`, with the link header | HTTP 200 with `storeAsFile` and one `text/csv` Drive export request. Targeted pytest also confirmed the Docs PDF, Drawings PNG, and Slides ODP fallbacks. | PASS |
| Invalid native export | `file_id=sheet`, `export_format=docx`, with the link header | HTTP 200 with the existing unsupported format error and zero export requests. | PASS |
| Unsupported native types | `file_id=form` and `file_id=site`, each with and without the link header | HTTP 200 with the existing cannot-be-downloaded error and zero media requests. | PASS |
| Expired OAuth credential | `file_id=target` with the link header and an expired credential fixture | HTTP 401 with `invalid_token`. The request never reached Drive. | PASS |
| Missing Drive item | `file_id=missing` with the link header | HTTP 200 with an MCP tool error reflecting the Drive 404. Zero media requests. The same response and two existing diagnostic error logs reproduced on `origin/main`. | PASS |
| Secret hygiene | All local HTTP calls and server logs | No fixture bearer value appeared in any response or application log. The only new runtime warning was the expected missing account ID warning. | PASS |

## 4. Bugs fixed

None. This story adds a delivery mode. The feature commit adds the new behavior and the regression coverage for the existing copy and error paths.

## 5. Problems needing decision

None. The simulated Drive 404 produced the same error and logging as the default branch. Live Drive checks remain release criteria because they require the published image and an authorized dev connection.

## 6. Pending

The live Google Drive source and the connector-to-agent integration were deferred to the dev release. The worktree could exercise the OAuth and MCP boundaries with fixtures, but the authorized live Google connection and an image containing this SHA were unavailable during validation. No dev records or external Drive files were created or modified.

## 7. Conclusion

The worktree meets the local connector contract. Link requests select the authenticated account and resolved Drive target without downloading media. Copy requests retain the prior results and limits. The published connector still needs the live parquet and XLSX checks.

## 8. Post-merge criteria

- [ ] After mcp-servers publishes the Google image pinned to `c9e0b85cbf5a9cc5375bd727a12a566a60a55348`, use the authorized dev Google connection to call `tools/list` and `download_drive_file` over HTTP. A parquet above 100 MB must return a reference for the resolved Drive target, a native Sheet must reference its XLSX export, and a small file called without the header must still return `storeAsFile`. Run the live linked-file scenarios alongside the agent-service phase 1 checklist.
