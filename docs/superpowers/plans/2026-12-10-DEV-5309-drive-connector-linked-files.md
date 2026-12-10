# DEV-5309 — Negociar referência de arquivo no Google Workspace MCP

**Execution:** inline — 3 tasks in 2 phases

**Goal:** Permitir que o download do Google Drive entregue uma referência sem baixar os bytes quando a plataforma pedir.

**Architecture:** `download_drive_file` mantém a assinatura atual. A negociação usa o cabeçalho HTTP da chamada e a identidade do middleware OAuth existente. A validação e a persistência do vínculo ficam nos serviços consumidores.

**Tech Stack:** Python, FastMCP 3.4.7, uv, pytest, Ruff.

**Spec:** [Especificação deste repositório](../specs/2026-12-10-DEV-5309-drive-connector-linked-files-spec.md).

## Global Constraints

- Use o fork `quintus-tec/google_workspace_mcp`. A imagem é construída no PR de mcp-servers.
- O parâmetro `X-Quintus-File-Delivery: link` vem do HTTP. A assinatura e a descrição públicas de `download_drive_file` ficam iguais.
- A referência usa `account` da identidade atual já autenticada. A resposta e os logs ficam sem credenciais.
- As fases 1, 2 e 3 consomem o mesmo contrato. A seleção de fase fica na plataforma.

## Required resources

- `uv` — kind `tool`, probe `uv --version`, phases 1, 2.
- External: conexão Google Drive com o parquet de validação e uma planilha de teste — usar a conexão de dev prevista na validação de agent-service. Registrar a verificação após a imagem publicada no relatório §8.

## Review Focus

- Atalho em drive compartilhado e binário acima do limite de cópia. Tarefa 2.
- Docs, Sheets e Slides usam o MIME de exportação canônico. Exportações fora do contrato continuam com o comportamento vigente. Tarefa 2.
- Ausência de identidade OAuth ou de cabeçalho mantém o caminho de cópia. Tarefa 2.
- Nenhuma consulta adicional de identidade ou download no caminho de referência. Tarefas 2 e 3.

## Phase 1: Negociação e payload

### Task 1: Preparar o ambiente

- [x] Execute `uv sync --all-groups --extra test --frozen` no worktree. O grupo dev inclui Ruff e o extra test coincide com o setup do CI. Não altere `uv.lock`.

### Task 2: Entregar referência no download de Drive

Source: https://github.com/quintus-tec/agent-service/blob/ae6115a82f29dd0bd2b73ecb2f7484ed47580598/docs/superpowers/plans/2026-12-09-drive-linked-files-p1-mcp-servers.md#task-1-google-fork--download_drive_file-reference-mode

**Files:** `gdrive/drive_download.py`, `gdrive/drive_tools.py`, `tests/gdrive/test_drive_download.py`.

- [x] Estenda `_call` e `_meta` como na tarefa da fonte. Cubra os testes `test_link_header_returns_reference_without_download`, `test_link_header_native_reports_export_mime`, `test_link_header_value_is_case_insensitive`, `test_other_header_value_keeps_content`, `test_link_header_without_account_falls_back_to_content`, `test_link_header_unservable_export_keeps_content` e `test_link_header_invalid_export_format_still_errors`. Parametrize os três mapeamentos nativos e inclua Forms/Sites já recusados, sem cabeçalho e após uma chamada em modo link.
- [x] Rode `uv run --frozen pytest tests/gdrive/test_drive_download.py -q`. Confirme que as novas expectativas de referência falham antes da mudança.
- [x] Em `gdrive/drive_download.py`, implemente `wants_link_delivery(headers: Mapping[str, str]) -> bool`, `is_linkable(source_mime: str, export_mime: Optional[str]) -> bool` e `build_link_reference(*, file_id: str, drive_id: Optional[str], export_mime: Optional[str], name: str, mime_type: str, account: str) -> str`, com campos e formatos da spec. MCP devolve um item de texto JSON.
- [x] Em `gdrive/drive_tools.py::download_drive_file`, solicite `driveId` nos metadados de `resolve_drive_item`. Depois de validar o formato e construir o nome, consulte o cabeçalho com `get_http_headers(include={FILE_DELIVERY_HEADER})` e use `get_passthrough_access_token().sub` quando existir. Devolva a referência para a combinação elegível antes do limite de tamanho e de `_download_file_to_temp`. Mantenha o caminho existente nos outros casos.
- [x] Repita a suíte seletiva da tarefa e rode `uv run --frozen ruff check gdrive/drive_download.py gdrive/drive_tools.py tests/gdrive/test_drive_download.py` e o mesmo conjunto com `ruff format --check`. Confirme resultado limpo.

## Phase 2: Validar o contrato e entregar o pin

### Task 3: Validar a referência com o MCP

- [x] Com as ferramentas HTTP da validação existentes, rode `tools/list` e `tools/call` para `download_drive_file` autenticado na instância que contém este código. Verifique o schema atual e exercite a mesma requisição com e sem o cabeçalho. Use o parquet acima de 100 MB para referência e a planilha para a exportação XLSX. Uma chamada sem cabeçalho sobre um arquivo pequeno retorna `storeAsFile`. A com cabeçalho retorna os metadados da spec.
  A validação local usou fixtures na fronteira da API do Google. A repetição com a conexão real de dev fica no §8 do relatório.
- [x] Confirme no teste local que a referência não dispara download e que uma chamada sem cabeçalho posterior volta à cópia. Registre os resultados e o SHA do head verificado para o pin de mcp-servers em `docs/superpowers/reports/2026-12-10-DEV-5309-drive-connector-linked-files-validation.md`. A validação com as contas externas pode ser repetida após a imagem de dev em conjunto com agent-service.
