# DEV-6625 Google Workspace fork lock remediation

**Execution:** inline

## Phase 1: Refresh and verify the deployable lock

### Task 1: Resolve vulnerable runtime dependencies

- [x] Retain FastMCP 3.x and refresh vulnerable pins and their coupled dependencies.
- [x] Audit the Linux Python 3.11 runtime inventory used by the MCP image without suppressions.
- [x] Check tool schema, auth, middleware, Drive download and PDF compatibility. Provide the immutable fork commit for the consumer image.
