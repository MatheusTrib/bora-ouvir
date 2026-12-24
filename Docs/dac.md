# 🏛️ DAC — Documento de Arquitetura de Software e Decisões (`Bora Ouvir`)

| Item | Descrição |
| :--- | :--- |
| **Produto** | Bora Ouvir — Estúdio Recifense de Audiolivros |
| **Paradigma** | Aplicação Desktop Orientada a Eventos (`PySide6`) + Worker Assíncrono (`QThread` / `asyncio`) |
| **Persistência Local** | JSON de configuração (`~/.bora_ouvir_config.json`) + Cache local de mídia e metadados |
| **Principais Integrações** | Google Gemini (`google-genai`), Microsoft Edge TTS (`edge-tts`), Freesound API v2 (`urllib`), FFmpeg (`pydub`) |

---

## 1. Visão Geral e Objetivos Arquiteturais

O **Bora Ouvir** converte documentos textuais em audiobooks dramatizados em MP3. A arquitetura foi desenhada para atender a 5 requisitos não-funcionais centrais:

1. **Responsividade da Interface:** Toda operação de I/O, IA, rede e processamento de áudio executa fora da *Main Thread* do Qt (via `AudiobookWorker(QThread)`), evitando travamentos e permitindo cancelamento cooperativo.
2. **Resiliência e Degradação Graciosa (*Graceful Degradation*):**
   - Falha ou ausência de `FREESOUND_API_KEY` não impede a produção: o sistema prioriza a pasta local e recorre a pausas silenciosas (`700 ms`).
   - Falha na obtenção da trilha de fundo (`piano`, `epico`, `orquestra`) reverte automaticamente para o modo `"nenhum"`.
3. **Compatibilidade Corporativa (SSL/TLS):** Construção dinâmica de `ssl.SSLContext` usando `truststore` / repositório de certificados do Windows (`ROOT` e `CA`), com *fallback* configurável (`ignorar_ssl`).
4. **Qualidade de Mixagem:** Normalização relativa de *loudness* (`dBFS`) entre narração e trilha de fundo, evitando que a música encubra as vozes.
5. **Portabilidade de Ambiente:** Descoberta automática do FFmpeg no `PATH`, pacotes do `WinGet`, pastas padrão do Windows e pacote `static-ffmpeg`.

---

## 2. Arquitetura em Camadas e Módulos (`bora_ouvir.py`)

| Camada | Seção no Código | Responsabilidades |
| :--- | :--- | :--- |
| **Configuração & Tema** | Seções 1 e 2 | Constantes de vozes/efeitos, folha de estilo `QSS_RECIFE_PASTEL` e dicionários de tema. |
| **Infraestrutura & SSL** | Seção 3 | `garantir_ffmpeg()`, `criar_contexto_ssl()`, `carregar_config()`, `salvar_config()`. |
| **Ingestão de Texto** | Seção 4 | `extrair_texto_de_arquivo()` (`.txt`, `.pdf`, `.docx`) e `dividir_texto_em_blocos()`. |
| **Orquestração IA** | Seção 5 | `gerar_roteiro_com_gemini()` com saída estruturada JSON, manutenção de elenco entre blocos e tradução de efeitos (`efeitos_ingles`). |
| **Curadoria de Áudio** | Seção 6 | `encontrar_arquivo_efeito_local()`, `pesquisar_efeito()`, `filtrar_cc0()`, `obter_ou_baixar_efeito()`, `obter_ou_baixar_som_fundo()`. |
| **Síntese & Mixagem** | Seção 7 | `construir_audiobook_multivoz()`, `obter_efeito_sonoro()`, `aplicar_som_fundo()`. |
| **Worker & Sinais** | Seção 8 | `AudiobookWorker(QThread)` coordenando as 5 etapas e emitindo sinais para a UI. |
| **Apresentação (GUI)** | Seção 9 | `MainWindow`, `EtapasResponsivas`, `EtapaCard`, abas com `QScrollArea`, `QSplitter` adaptativo e player `QMediaPlayer`. |

---

## 3. Diagrama de Contexto (C4 — Nível 1)

```mermaid
flowchart LR
    Usuario(["👤 Usuário\n(Escritor / Ouvinte)"])
    App["☀️ Bora Ouvir\n(Desktop PySide6)"]
    FS_Local[("📁 Arquivos Locais\nTXT/PDF/DOCX, Sons,\nConfig JSON & MP3")]
    Gemini["🧠 Google Gemini API\n(Roteiro, Elenco & Clima)"]
    EdgeTTS["🗣️ Microsoft Edge TTS\n(Síntese Neural pt-BR)"]
    Freesound["🔊 Freesound API v2\n(Efeitos & Trilhas CC0)"]

    Usuario -->|Seleciona texto, flags e ouve MP3| App
    App <-->|Lê documentos/sons e exporta MP3| FS_Local
    App -->|Envia blocos de texto| Gemini
    Gemini -->|Retorna roteiro JSON| App
    App -->|Envia falas + voz| EdgeTTS
    EdgeTTS -->|Retorna áudio MP3| App
    App -->|Busca query CC0| Freesound
    Freesound -->|Retorna previews MP3 + metadados| App
```

---

## 4. Decisões Arquiteturais (ADRs Resumidos)

### ADR-01: Comunicação Direta com Freesound API v2 via `urllib.request`
- **Decisão:** Manter chamadas HTTP diretas com `urllib.request` em vez de adotar `freesound-python` ou `requests`.
- **Justificativa:** Evita dependências extras e permite injetar diretamente `criar_contexto_ssl_urllib(ignorar_ssl=...)` para ambientes com proxy corporativo, mantendo controle de *retries* e validação binária de assinatura MP3 (`ID3` / frame sync `0xFFE0`).
- **Ajuste Crítico:** A API v2 retorna `license` como string literal (`"Creative Commons 0"`), e não como URL. O filtro combina `filter='license:"Creative Commons 0"'` no servidor com validação dupla em `filtrar_cc0()`.

### ADR-02: Tradução de Efeitos pelo Gemini + Relaxamento Progressivo de Busca
- **Decisão:** Solicitar ao Gemini o campo `efeitos_ingles` (1–2 palavras em inglês) além da lista `BIBLIOTECA_EFEITOS`, e aplicar `gerar_variacoes_termo()`.
- **Justificativa:** O catálogo do Freesound é majoritariamente indexado em inglês e o endpoint `/apiv2/search/text/` aplica `AND` implícito entre palavras. Termos longos ou em português zeravam os resultados.

### ADR-03: Divisão de Texto em Blocos com Preservação de Elenco
- **Decisão:** Dividir textos maiores que `7.000` caracteres respeitando parágrafos (`dividir_texto_em_blocos`) e reenviar `mapeamento_consolidado` no prompt das partes seguintes.
- **Justificativa:** Evita truncamento silencioso de livros longos e garante que o mesmo personagem mantenha a mesma voz neural do início ao fim.

### ADR-04: Nivelamento Relativo por `dBFS` para Som de Fundo
- **Decisão:** Calcular `alvo_dbfs = audio_base.dBFS - reducao_db_fundo` em vez de apenas subtrair um ganho fixo do arquivo musical.
- **Justificativa:** Trilhas externas possuem volumes nativos muito distintos. O ajuste relativo garante que o som de fundo permaneça sempre perceptível, porém subordinado à inteligibilidade da fala.

### ADR-05: Conector `aiohttp.TCPConnector` Compartilhado no `edge-tts`
- **Decisão:** Instanciar um único `aiohttp.TCPConnector(ssl=...)` por renderização e passá-lo via `edge_tts.Communicate(..., connector=connector)`.
- **Justificativa:** Permite injetar certificados do repositório do Windows (`ssl.enum_certificates`) ou desativar a verificação em redes corporativas sem alterar o código-fonte da biblioteca `edge-tts`.

---

## 5. Segurança e Privacidade

- **Armazenamento de Credenciais:** As chaves `GOOGLE_API_KEY` e `FREESOUND_API_KEY` são armazenadas exclusivamente no diretório do usuário (`~/.bora_ouvir_config.json`) e mascaradas na interface (`QLineEdit.EchoMode.Password`).
- **Autenticação Freesound:** Realizada via cabeçalho `Authorization: Token <CHAVE>`, evitando exposição da credencial na URL de consulta.
- **Licenciamento de Mídia:** Somente arquivos sob domínio público (`Creative Commons 0`) são baixados do Freesound, acompanhados de arquivo `.json` de rastreabilidade (`id`, `autor`, `licenca`, `origem`, `gen_ai_preference`).
