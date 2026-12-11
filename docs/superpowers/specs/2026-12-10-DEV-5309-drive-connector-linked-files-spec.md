# DEV-5309 — referências de arquivo no conector Google Drive

## Source

- [Spec original, §§5 e 13](https://github.com/quintus-tec/agent-service/blob/ae6115a82f29dd0bd2b73ecb2f7484ed47580598/docs/superpowers/specs/2026-12-09-drive-connector-linked-files-design.md#5-the-connector-tool-returns-a-reference)
- [Plano original, fase 1, tarefa 1](https://github.com/quintus-tec/agent-service/blob/ae6115a82f29dd0bd2b73ecb2f7484ed47580598/docs/superpowers/plans/2026-12-09-drive-linked-files-p1-mcp-servers.md#task-1-google-fork--download_drive_file-reference-mode)

## Delta

A decisão A no DEV-5309 coloca a mudança da ferramenta em `quintus-tec/google_workspace_mcp`, cujo `main` parte do commit `28558c02` usado pela imagem atual. O PR de `mcp-servers` troca `GOOGLE_MCP_REPO` para esse repositório e fixa `GOOGLE_MCP_SHA` no commit final desta entrega. O mesmo contrato de resposta serve chat e sandbox na fase 1, execuções agendadas, publicadas e delegadas na fase 2 e conectores emprestados na fase 3. A seleção de quais chamadas podem pedir referências cabe à plataforma em cada fase.

## Acceptance criteria

- [ ] Com `X-Quintus-File-Delivery: link` (valor normalizado por espaços e caixa), `download_drive_file` devolve um item de texto JSON com `linkAsFile: true`, `provider: "gdrive"`, `fileId`, `driveId`, `exportMime`, `name`, `mimeType` e `account`. `fileId` identifica o alvo após resolver atalhos. `driveId` é o identificador do drive compartilhado ou `null`. Para binários, `exportMime` é `null`. A conta é o `permissionId` do Drive (`about.user.permissionId`), lido com o token da chamada e guardado em memória por token por até uma hora; é o mesmo identificador que o sso-service grava como `account_id` da concessão. Sem token, com falha ou com resposta vazia, a ferramenta devolve o conteúdo (cópia) e registra um aviso.
- [ ] Um binário de 200 MiB num drive compartilhado gera referência sem chamar o download, sem materializar arquivo temporário e sem consulta adicional de identidade. Docs, Sheets e Slides em seus formatos padrão devolvem respectivamente DOCX, XLSX e PPTX em `exportMime` e `mimeType`, com a extensão no nome.
- [ ] Sem cabeçalho, com valor diferente de `link` ou sem conta no contexto OAuth atual, a ferramenta mantém o payload `storeAsFile`, o limite atual de 15 MiB por padrão e os erros de tamanho existentes. Exportações suportadas pela ferramenta que o file-service não serve, como Docs em PDF e Sheets em CSV, mantêm a cópia. Tipos já recusados por `resolve_export`, como Forms e Sites, continuam recusados, inclusive sob o cabeçalho.
- [ ] O schema da ferramenta e sua docstring pública permanecem iguais. O cabeçalho e a identidade vêm da chamada autenticada atual. Uma chamada subsequente sem cabeçalho mantém a cópia. O JSON e os logs não incluem o token OAuth.
- [ ] Os testes seletivos de `tests/gdrive/test_drive_download.py` passam e o Ruff passa nos arquivos Python alterados. A validação integrada da fase 1 verifica um parquet vinculado e a exportação XLSX pelo conector publicado.

## Architecture

`gdrive/drive_tools.py::download_drive_file` mantém a autorização e o tratamento de erros atuais. `gdrive/drive_helpers.py::resolve_drive_item` resolve o alvo e fornece os metadados. Os helpers de formato e serialização ficam em `gdrive/drive_download.py`, seguindo a separação de `CONTRIBUTING.md`. A ferramenta usa os cabeçalhos da requisição do FastMCP já fixado em `uv.lock` e o `WorkspaceAccessToken` que `auth/passthrough_token_provider.py::PassthroughAuthMiddleware` isolou no contexto dessa chamada. A lista de exportações vinculáveis espelha `NATIVE_EXPORTS` do file-service. A validação da conta de destino, o vínculo persistido e o acesso posterior são responsabilidades do file-service e do SSO.

## UI impact

None

## Decisions to confirm

None

## Inherited security debt

None

## Spec review

Independent review on 2026-12-10. Seven findings across the ticket.

No change requested for this repository. Verified the approved organization fork and the link/copy tool contract.
