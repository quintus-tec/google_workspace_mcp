# DEV-6625 Google Workspace fork lock validation

## 1. Summary

Level P, process verification of the image lock. Ready with caveats. The resolution retains FastMCP 3.x (3.4.18) and updates OpenTelemetry to 1.46.2. Local validation passed for the locked runtime inventory and the affected test slice.

## 2. Affected endpoints

The fork supplies the Google Workspace MCP image. Dependencies used by its authentication, protocol, and PDF processing were updated.

## 3. Evidence per scenario

- Python 3.11 Linux runtime export, selected for amd64 and arm64. pip-audit 2.10.1 inspected 96 package/version pins and reported zero vulnerabilities without suppressions.
- 134 selected tests passed for auth, middleware, Drive download, schemas, and PDF handling.
- The locked environment installed and the CLI help command succeeded. The installed Google API client warns of future Python 3.11 support removal.

## 4. Bugs fixed

Refreshed the flagged runtime pins, including coupled OpenTelemetry packages. The accepted resolution stays on FastMCP 3.x.

## 5. Problems needing decision

None.

## 6. Pending

Authenticated Google Workspace operations against dev are pending the consumer deployment.

## 7. Conclusion

The refreshed lock passes the runtime dependency audit and the compatibility cases exercised locally.

## 8. Post-merge criteria

- [ ] Confirm the consumer image uses the reviewed fork commit, runs the dependency-audit job, and retains its tool schema and authenticated dev behavior.
