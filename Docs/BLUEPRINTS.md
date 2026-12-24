# 📐 Blueprints do Sistema — Bora Ouvir

Este documento reúne os **blueprints operacionais, estruturais e visuais** da aplicação.

---

## 1. Blueprint do Pipeline de Produção (5 Etapas)

```mermaid
flowchart TD
    Inicio([🚀 Usuário clica em 'Vumbora!']) --> CheckFF{FFmpeg disponível?}
    CheckFF -->|Não| ErrFF([❌ Erro orientando\nstatic-ffmpeg ou WinGet])
    CheckFF -->|Sim| E1

    subgraph E1 [Etapa 1: Leitura do Texto]
        L1[Identifica extensão .txt / .pdf / .docx] --> L2[extrair_texto_de_arquivo]
        L2 --> L3[dividir_texto_em_blocos <= 7000 chars]
    end

    E1 --> E2

    subgraph E2 [Etapa 2: Roteirização IA - Gemini]
        G1[Envia bloco + vozes disponíveis + elenco anterior] --> G2[Recebe JSON: som_fundo, mapeamento_vozes, efeitos_ingles, roteiro]
        G2 --> G3{Mais blocos?}
        G3 -->|Sim| G1
        G3 -->|Não| G4[Consolida elenco, falas e tema predominante]
    end

    E2 --> FlagFundo{Flag 'usar_som_fundo'\n& tema escolhido}
    FlagFundo -->|Desativado / 'nenhum'| TemaNenhum[tema_final = 'nenhum']
    FlagFundo -->|Tema manual| TemaManual[tema_final = tema do usuário]
    FlagFundo -->|Automático| TemaIA[tema_final = som_fundo do Gemini]

    TemaNenhum --> E3
    TemaManual --> E3
    TemaIA --> E3

    subgraph E3 [Etapa 3: Curadoria de Efeitos & Trilha]
        F1[Para tema_final != 'nenhum':\nobter_ou_baixar_som_fundo] --> F2[Para cada efeito único:\nobter_ou_baixar_efeito]
        F2 --> F3{Existe na pasta local?}
        F3 -->|Sim| F4[Usa arquivo local]
        F3 -->|Não, com chave Freesound| F5[Busca CC0 em /search/text/ + fallback]
        F3 -->|Não, sem chave ou falha| F6[Fallback: pausa 700ms / sem fundo]
    end

    E3 --> E4

    subgraph E4 [Etapa 4: Síntese Neural & Mixagem]
        M1[Para cada bloco do roteiro] --> M2[+ efeito_antes trim/fade/-8dB]
        M2 --> M3[+ fala via edge-tts PT-BR]
        M3 --> M4[+ efeito_depois trim/fade/-8dB]
        M4 --> M5[+ silêncio 400ms]
        M5 --> M6{Próximo bloco?}
        M6 -->|Sim| M1
        M6 -->|Não| M7{Tem trilha de fundo?}
        M7 -->|Sim| M8[aplicar_som_fundo:\nloop crossfade + dBFS - 16dB + overlay]
        M7 -->|Não| E5
        M8 --> E5
    end

    subgraph E5 [Etapa 5: Exportação & Player]
        P1[Exporta MP3 192kbps] --> P2[Carrega QMediaPlayer com QUrl.fromLocalFile]
    end
```

---

## 2. Blueprint de Sequência (UI ↔ Worker ↔ Serviços Externos)

```mermaid
sequenceDiagram
    actor U as Usuário
    participant UI as MainWindow (GUI Thread)
    participant W as AudiobookWorker (QThread)
    participant G as Google Gemini
    participant F as Freesound API v2
    participant E as Edge-TTS (aiohttp)

    U->>UI: Clica em "Vumbora! Gerar Audiolivro"
    UI->>UI: Sincroniza flag/tema de fundo e salva config
    UI->>W: worker.start()

    W-->>UI: etapa_atualizada(0, "ativo")
    W->>W: extrair_texto_de_arquivo()
    W-->>UI: etapa_atualizada(0, "concluido")

    W-->>UI: etapa_atualizada(1, "ativo")
    loop Para cada bloco de texto (7000 chars)
        W->>G: generate_content(response_mime_type="application/json")
        G-->>W: JSON (som_fundo, mapeamento_vozes, efeitos_ingles, roteiro)
    end
    W-->>UI: elenco_definido(mapeamento, total_falas, efeitos, desc_fundo)
    W-->>UI: etapa_atualizada(1, "concluido")

    W-->>UI: etapa_atualizada(2, "ativo")
    opt Se tema_final != "nenhum" e não existir localmente
        W->>F: GET /apiv2/search/text/ (CC0, duration:[15 TO 300])
        F-->>W: Lista de previews CC0
        W->>F: Download preview-hq-mp3 + salva JSON
    end
    loop Para cada efeito único não encontrado localmente
        W->>F: GET /apiv2/search/text/ (variações do termo em inglês)
        F-->>W: Preview MP3 CC0 + metadados
    end
    W-->>UI: etapa_atualizada(2, "concluido")

    W-->>UI: etapa_atualizada(3, "ativo")
    loop Para cada fala do roteiro
        W->>E: Communicate(texto, voz, connector=TCPConnector)
        E-->>W: MP3 da fala
        W-->>UI: progresso_atualizado(pct, personagem)
    end
    W->>W: Mixa efeitos + trilha de fundo (overlay dBFS)
    W-->>UI: etapa_atualizada(3, "concluido")

    W-->>UI: etapa_atualizada(4, "ativo")
    W->>W: Exporta MP3 final (192k)
    W-->>UI: concluido(caminho_mp3)
    UI->>UI: Habilita Player Integrado e notifica usuário
```

---

## 3. Blueprint de Mixagem de Áudio (Timeline)

```text
Camada 1 (Narração + Efeitos):
|--[efeito_antes]--|--[Fala 1: Narrador]--|--[efeito_depois]--|--[400ms]--|--[Fala 2: Personagem]--|
   max 3.5s, -8dB       0 dB referência       max 3.5s, -8dB     silêncio        0 dB referência
   fade 250/600ms                             fade 250/600ms

Camada 2 (Som de Fundo — opcional: piano | epico | orquestra):
|=================[ Trilha Musical em Loop com Crossfade (800ms) ]==================================|
  fade-in 1.5s      Volume nivelado: (dBFS da Camada 1 - 16 dB)                        fade-out 2.5s

Resultado Final (.overlay -> MP3 192 kbps):
|--[ Mixagem Unificada: Voz em primeiro plano + Efeitos de transição + Trilha suave contínua ]-------|
```

---

## 4. Blueprint do Contrato JSON (Resposta do Gemini)

```json
{
  "som_fundo": "piano | epico | orquestra | nenhum",
  "mapeamento_vozes": {
    "Narrador": "pt-BR-AntonioNeural",
    "Protagonista": "pt-BR-FranciscaNeural"
  },
  "efeitos_ingles": {
    "som_ambiente_rio": "river water",
    "passos_lentos": "slow footsteps"
  },
  "roteiro": [
    {
      "personagem": "Narrador",
      "texto": "O silêncio do rio foi quebrado por passos distantes.",
      "efeito_antes": "som_ambiente_rio",
      "efeito_depois": "passos_lentos"
    }
  ]
}
```

### Regras de Sanitização e Fallback do Contrato
- `som_fundo`: normalizado via `normalizar_tema_fundo()`; qualquer valor fora de `{"piano", "epico", "orquestra"}` converte para `"nenhum"`.
- `mapeamento_vozes`: se o modelo sugerir voz fora de `VOZES_DISPONIVEIS`, é feito fallback determinístico para `pt-BR-AntonioNeural` (Narrador) ou lista válida.
- `efeitos_ingles`: caso não exista chave para algum efeito, consulta `BIBLIOTECA_EFEITOS` e, por fim, o próprio nome normalizado.

---

## 5. Blueprint da Interface Responsiva (`PySide6`)

### Layout Geral e Comportamento em Redimensionamento

```text
+-----------------------------------------------------------------------+
| ☀️ Bora Ouvir — Estúdio Recifense de Audiolivros   [Badge Status API] |
+-----------------------------------------------------------------------+
| [ 🎙️ Estúdio & Processo ]  [ 🔑 Chaves de API & Ajustes ]             |
+-----------------------------------------------------------------------+
| QScrollArea (impede corte vertical em qualquer resolução/DPI)         |
|                                                                       |
|  +-----------------------------------------------------------------+  |
|  | 1. Escolha o texto, o clima do som de fundo e onde guardar      |  |
|  | [📂 Escolher Texto]   caminho_do_arquivo.pdf                    |  |
|  | [x] Som de fundo      Tema: [ Automático (Gemini escolhe) v ]   |  |
|  | Nome do MP3: [____________] [🚀 Vumbora!] [✋ Cancelar]         |  |
|  +-----------------------------------------------------------------+  |
|                                                                       |
|  +-----------------------------------------------------------------+  |
|  | 2. Acompanhe cada passo da produção                             |  |
|  | EtapasResponsivas: >=730px (5 cols) | >=440px (3+2) | <440 (2+2+1)|
|  | [1.Ler] [2.Roteiro] [3.Efeitos] [4.Vozes & Mix] [5.MP3 Final]   |  |
|  | Status atual...                                                 |  |
|  | [====================== 45% ======================]             |  |
|  | QSplitter (>=680px: Horizontal | <680px: Vertical)              |  |
|  | +---------------------+ +-------------------------------------+ |  |
|  | | 🎭 Elenco & Efeitos | | 📜 Diário de Bordo da Produção      | |  |
|  | +---------------------+ +-------------------------------------+ |  |
|  +-----------------------------------------------------------------+  |
|                                                                       |
|  +-----------------------------------------------------------------+  |
|  | 3. Espaço pra Ouvir sua Obra              [📁 Abrir Pasta]      |  |
|  | [▶ Tocar] [⏹ Parar]  (----o-----------) 00:12 / 02:45  🔊 [==] |  |
|  +-----------------------------------------------------------------+  |
+-----------------------------------------------------------------------+
```

### Paleta de Cores (Recife Pastel Terroso)

| Elemento | Cor Hex | Referência Estética |
| :--- | :--- | :--- |
| Fundo Principal | `#FAF3E8` | Areia clara de Boa Viagem |
| Cartões Principais | `#FFFBF4` | Creme colonial |
| Cartões de Destaque | `#F4E8D8` | Barro claro pastel |
| Ação Primária | `#D27D60` | Terracota pastel (Barro de Caruaru) |
| Ação Secundária / Sucesso | `#8CA897` | Verde Capibaribe pastel |
| Botões Auxiliares | `#E8C476` | Ocre colonial do Recife Antigo |
| Texto Principal | `#4A3428` | Café torrado |