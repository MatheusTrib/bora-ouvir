# Changelog

Todas as mudanças notáveis do projeto **Bora Ouvir** são documentadas neste arquivo.

## [1.4.0] - 2026-12-23
### Adicionado
- Flag de **Som de Fundo na Narração** (`usar_som_fundo`) e seletor de tema (`Automático`, `Piano`, `Épico`, `Orquestra`, `Nenhum`) na tela principal.
- Análise de clima narrativo no prompt do Gemini (`som_fundo`), com fallback seguro para `"nenhum"`.
- Mixagem automática de trilha de fundo com nivelamento relativo por `dBFS` (`aplicar_som_fundo`), loop com *crossfade* e ajuste de atenuação (`reducao_db_fundo`).
- Tradução automática de efeitos pelo Gemini (`efeitos_ingles`) e busca progressiva no Freesound (`gerar_variacoes_termo`).

### Alterado
- Endpoint do Freesound atualizado para `/apiv2/search/text/` com `filter='license:"Creative Commons 0"'`, campos expandidos (`tags`, `type`, `num_downloads`, `avg_rating`, `gen_ai_preference`) e fallback de preview (`preview-hq-mp3` → `preview-lq-mp3`).

## [1.3.0] - 2026-12-22
### Adicionado
- Suporte a pasta local personalizada para sons ambientes (`.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a`, `.aac`) com correspondência normalizada de nomes.
- Suporte a certificados corporativos do Windows (`ssl.enum_certificates` + `truststore`) e opção de modo SSL flexível (`ignorar_ssl`) para redes com proxy.
- Correção do filtro CC0 do Freesound (`"Creative Commons 0"`).

## [1.2.0] - 2026-12-21
### Adicionado
- Layout responsivo com `QScrollArea`, `EtapasResponsivas` (5/3/2 colunas) e `QSplitter` adaptativo (horizontal/vertical).
- Detecção inteligente de FFmpeg (PATH, WinGet, pastas padrão do Windows e `static-ffmpeg`).

## [1.1.0] - 2026-12-20
### Adicionado
- Interface desktop completa em `PySide6` com estética recifense em tons terrosos pastéis.
- Aba de cadastro de chaves de API, ambiente de processo em 5 etapas com `QThread` e player de áudio integrado (`QMediaPlayer`).
- Divisão inteligente de textos longos em blocos com preservação de elenco.