# ☀️ Bora Ouvir — Estúdio Recifense de Audiolivros

> *"Chegue mais! Escolha sua história, ajuste suas chaves ou pasta de sons e monte um audiobook arretado com vozes neurais, sonoplastia e trilha de fundo."*

O **Bora Ouvir** é uma aplicação desktop em **Python + PySide6** com estética nordestina em tons terrosos pastéis inspirada no Recife. Ele transforma textos (`.txt`, `.pdf` e `.docx`) em **audiobooks multi-vozes profissionalmente mixados em MP3**, combinando roteirização por IA (**Google Gemini**), vozes neurais (**Edge-TTS**), busca local/online de efeitos sonoros (**Freesound API v2 — CC0**) e trilha musical de fundo adaptativa (**Piano, Épico ou Orquestra**).

---

## ✨ Principais Recursos

- **Roteirização Artística com Gemini (`google-genai`):**
  - Divide textos longos em blocos respeitando parágrafos, preservando o elenco entre partes.
  - Mapeia personagens para vozes neurais em português brasileiro (`pt-BR-AntonioNeural` e `pt-BR-FranciscaNeural`).
  - Sugere sonoplastia (`efeito_antes` e `efeito_depois`) e gera termos curtos em inglês (`efeitos_ingles`) para busca precisa.
  - Detecta automaticamente o clima da narrativa para escolher o tema de fundo (`piano`, `epico`, `orquestra` ou `nenhum`).
- **Som de Fundo Imersivo com Controle por Flag:**
  - Permite ativar/desativar na tela principal e escolher entre **Automático (Gemini)**, **Piano**, **Épico**, **Orquestra** ou **Nenhum**.
  - Nivela automaticamente o volume da música abaixo da voz (`-16 dB` por padrão), com *loop* em *crossfade* e *fade-in/fade-out*.
  - Caso não encontre a trilha nem consiga baixar, continua de forma segura **sem som de fundo**.
- **Biblioteca Local + Freesound API v2 (CC0):**
  - Prioriza arquivos da pasta local configurável pelo usuário (`.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a`, `.aac`), ignorando acentos, espaços e hífens nos nomes.
  - Como complemento opcional, busca efeitos sob licença **Creative Commons 0** no endpoint `/apiv2/search/text/` com simplificação progressiva de termos e gravação de metadados em JSON.
- **Ambiente de Processo em 5 Etapas & Player Integrado:**
  - Acompanhamento em tempo real (*Ler Texto → Roteiro IA → Efeitos & Tema → Vozes & Mix → MP3 Final*) com `QThread`, cancelamento seguro, painel de elenco/efeitos, diário de bordo e player de áudio embutido.
- **Suporte a Redes Corporativas e Python 3.13/3.14+:**
  - Carregamento automático de certificados do Windows (`ROOT`/`CA`), suporte a `truststore` e opção de modo SSL flexível para proxies corporativos.
  - Detecção automática de FFmpeg (PATH, pastas do WinGet/Chocolatey/Scoop ou `static-ffmpeg`).

---

## 📋 Pré-requisitos

- **Python 3.10+** (testado inclusive em **Python 3.14** com `audioop-lts`).
- **FFmpeg** instalado no sistema ou via pacote Python `static-ffmpeg`.
- **Chave de API do Google Gemini** (obrigatória).
- **Chave de API do Freesound** (opcional — caso não informe, utiliza seus áudios da pasta local ou pausas dramáticas suaves).

---

## 🚀 Instalação e Execução

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/seu-usuario/bora-ouvir.git
   cd bora-ouvir
   ```

2. **Crie e ative um ambiente virtual (recomendado):**
   ```bash
   python -m venv .venv
   # Windows (PowerShell)
   .venv\Scripts\Activate.ps1
   # Linux/macOS
   source .venv/bin/activate
   ```

3. **Instale as dependências:**
   ```bash
   python -m pip install -r requirements.txt
   ```

4. **Execute a aplicação:**
   ```bash
   python bora_ouvir.py
   ```

---

## 🎛️ Como Usar

1. **Configure suas chaves (`🔑 Chaves de API & Ajustes`):**
   - Cole sua **`GOOGLE_API_KEY`**.
   - *(Opcional)* Cole sua **`FREESOUND_API_KEY`**.
   - *(Opcional)* Defina a **Pasta dos sons ambientes**, a **Pasta dos audiobooks** e os ajustes de áudio.
   - Clique em **💾 Salvar Chaves e Ajustes** (as configurações são salvas localmente em `~/.bora_ouvir_config.json`).
2. **Produza seu Audiobook (`🎙️ Estúdio & Processo`):**
   - Clique em **📂 Escolher Texto (.txt, .pdf, .docx)**.
   - Ajuste a flag **🎼 Som de fundo suave durante a narração** e o **Tema** desejado.
   - Defina o nome do arquivo MP3 e clique em **🚀 Vumbora! Gerar Audiolivro**.
3. **Ouça na hora:**
   - Ao finalizar, use o player integrado no rodapé da janela ou abra a pasta de saída.

### 📁 Usando seus próprios sons locais (sem depender do Freesound)

Basta salvar arquivos de áudio (`.mp3`, `.wav`, `.ogg`, `.flac`, `.m4a`, `.aac`) na pasta configurada:
- **Para temas de fundo:** `piano.mp3`, `epico.mp3`, `orquestra.mp3` (ou `fundo_piano.wav`, etc.).
- **Para efeitos de cena:** use o mesmo nome exibido no painel **🎭 Elenco, Vozes, Tema e Efeitos** (ex.: `som_ambiente_rio.mp3` ou `Chuva Forte.wav`).

---

## 🛠️ Solução de Problemas Comuns

| Sintoma | Causa provável | Como resolver |
| :--- | :--- | :--- |
| `No module named 'pyaudioop'` | Python 3.13+ removeu `audioop` | Instale `audioop-lts` (`pip install -r requirements.txt`) |
| `FFmpeg não foi encontrado` | Falta o binário `ffmpeg` no PATH | Rode `pip install static-ffmpeg` ou `winget install Gyan.FFmpeg` |
| `SSLCertVerificationError` no `edge-tts` | Proxy corporativo/antivírus com certificado próprio | Marque **"Rede corporativa: ignorar verificação SSL"** na aba de Ajustes |
| Efeitos não encontrados no Freesound | Sem chave Freesound ou sem resultado CC0 | Adicione os arquivos na pasta local ou verifique sua `FREESOUND_API_KEY` |

---

## 📚 Documentação Técnica

- **[Documento de Arquitetura e Decisões (DAC)](docs/DAC.md)** — Visão arquitetural, componentes, segurança, integrações externas e decisões técnicas.
- **[Blueprints do Sistema](docs/BLUEPRINTS.md)** — Diagramas Mermaid de fluxo, sequência, mixagem de áudio, contrato JSON e layout responsivo.

---

## 📄 Licença

Este projeto é distribuído sob a licença MIT (veja `LICENSE` se aplicável). Os efeitos baixados via Freesound respeitam exclusivamente a licença **Creative Commons 0 (CC0)**, com metadados preservados em `.json` ao lado de cada arquivo.