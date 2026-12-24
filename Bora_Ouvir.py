import asyncio
import glob
import json
import math
import os
import re
import shutil
import ssl
import sys
import tempfile
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import Counter
from datetime import datetime

import aiohttp
import docx
import edge_tts
from google import genai
from google.genai import types
from pydub import AudioSegment
from pypdf import PdfReader

from PySide6.QtCore import Qt, QThread, QUrl, Signal
from PySide6.QtGui import QFont, QGuiApplication
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QSlider,
    QSpinBox,
    QSplitter,
    QTabWidget,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

# ==============================================================================
# 1. CONFIGURAÇÕES GERAIS E CONSTANTES
# ==============================================================================

APP_TITULO = "Bora Ouvir — Estúdio Recifense de Audiolivros"
ARQUIVO_CONFIG = os.path.join(os.path.expanduser("~"), ".bora_ouvir_config.json")
PASTA_PADRAO_SAIDA = os.path.join(os.getcwd(), "audiobooks_gerados")
PASTA_PADRAO_EFEITOS = os.path.join(os.getcwd(), "efeitos_sonoros")

API_FREESOUND = "https://freesound.org/apiv2"
BUSCA_FALLBACK = "ambient"
EXTENSOES_AUDIO_SUPORTADAS = (".mp3", ".wav", ".ogg", ".flac", ".m4a", ".aac")

VOZES_DISPONIVEIS = {
    "pt-BR-FranciscaNeural": "Feminina expressiva (ideal para protagonistas ou narradoras)",
    "pt-BR-AntonioNeural": "Masculina madura (excelente para narradores ou homens mais velhos)",
}

BIBLIOTECA_EFEITOS = {
    "som_ambiente_rio": "river water",
    "agua_remando": "rowing water",
    "fogueira_estalando": "campfire crackling",
    "vento_frio": "cold wind",
    "chuva_forte": "heavy rain",
    "passos_lentos": "slow footsteps",
    "porta_rangendo": "creaky door",
    "suspense_tenso": "dark suspense",
    "suspense_final": "dramatic impact",
    "martelo_madeira": "hammer wood",
}

TEMAS_SOM_FUNDO = {
    "piano": "soft piano",
    "epico": "epic orchestra",
    "orquestra": "orchestra strings",
}

LABELS_TEMAS_FUNDO = {
    "automatico": "Automático (Gemini escolhe)",
    "piano": "Piano",
    "epico": "Épico",
    "orquestra": "Orquestra",
    "nenhum": "Nenhum (sem fundo)",
}

# ==============================================================================
# 2. ESTÉTICA NORDESTINA / RECIFE (TONS TERROSOS EM PASTEL)
# ==============================================================================

QSS_RECIFE_PASTEL = """
QMainWindow, QWidget#CentralRoot, QWidget#ScrollConteudo {
    background-color: #FAF3E8;
    color: #4A3428;
    font-family: "Segoe UI", "Ubuntu", "Cantarell", sans-serif;
    font-size: 13px;
}

QScrollArea {
    background-color: #FAF3E8;
    border: none;
}

QScrollBar:vertical {
    background: #F1E5D5;
    width: 10px;
    border-radius: 5px;
}

QScrollBar::handle:vertical {
    background: #CEB397;
    min-height: 28px;
    border-radius: 5px;
}

QScrollBar::handle:vertical:hover {
    background: #B89878;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QLabel {
    color: #4A3428;
}

QLabel#TituloHeader {
    font-size: 20px;
    font-weight: bold;
    color: #9E4F37;
}

QLabel#SubtituloHeader {
    font-size: 13px;
    color: #7B6052;
}

QLabel#TituloSecao {
    font-size: 15px;
    font-weight: bold;
    color: #8D4933;
    padding-bottom: 2px;
}

QLabel#TextoSuave {
    color: #7B6052;
    font-size: 12px;
}

QFrame#Card {
    background-color: #FFFBF4;
    border: 1px solid #E2D0BC;
    border-radius: 12px;
}

QFrame#CardDestaque {
    background-color: #F4E8D8;
    border: 1px solid #D9C0A7;
    border-radius: 12px;
}

QTabWidget::pane {
    border: 1px solid #E2D0BC;
    border-radius: 12px;
    background-color: #FAF3E8;
    top: -1px;
    padding: 6px;
}

QTabBar::tab {
    background-color: #EFE2D1;
    color: #6E5244;
    border: 1px solid #DFCCB7;
    border-bottom: none;
    border-top-left-radius: 10px;
    border-top-right-radius: 10px;
    padding: 8px 16px;
    margin-right: 4px;
    font-weight: bold;
}

QTabBar::tab:selected {
    background-color: #FFFBF4;
    color: #9E4F37;
    border-bottom: 2px solid #D27D60;
}

QTabBar::tab:hover:!selected {
    background-color: #F6ECE0;
}

QPushButton {
    background-color: #E8C476;
    color: #4A3428;
    border: 1px solid #D5AE5D;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: bold;
    min-height: 20px;
}

QPushButton:hover {
    background-color: #E2B860;
}

QPushButton:pressed {
    background-color: #D4A94F;
}

QPushButton:disabled {
    background-color: #EAE0D4;
    color: #A79588;
    border: 1px solid #DDD0C2;
}

QPushButton#BtnPrincipal {
    background-color: #D27D60;
    color: #FFFDF9;
    border: 1px solid #BC684B;
    border-radius: 10px;
    padding: 10px 18px;
    font-size: 14px;
    font-weight: bold;
}

QPushButton#BtnPrincipal:hover {
    background-color: #C26D51;
}

QPushButton#BtnPrincipal:pressed {
    background-color: #AE5E43;
}

QPushButton#BtnPrincipal:disabled {
    background-color: #E2BBAE;
    border-color: #D5ACA0;
    color: #FFF9F5;
}

QPushButton#BtnSecundario {
    background-color: #8CA897;
    color: #FFFDF9;
    border: 1px solid #769382;
    border-radius: 8px;
    padding: 8px 14px;
    font-weight: bold;
}

QPushButton#BtnSecundario:hover {
    background-color: #7C9988;
}

QPushButton#BtnCancelar {
    background-color: #E5B4A8;
    color: #5B2E24;
    border: 1px solid #D19B8E;
    border-radius: 10px;
    padding: 10px 16px;
    font-weight: bold;
}

QPushButton#BtnCancelar:hover {
    background-color: #DC9F90;
}

QLineEdit, QComboBox, QSpinBox {
    background-color: #FFFFFF;
    color: #4A3428;
    border: 1px solid #D9C4AE;
    border-radius: 8px;
    padding: 7px 10px;
    min-height: 20px;
}

QLineEdit:focus, QComboBox:focus, QSpinBox:focus {
    border: 1.5px solid #D27D60;
}

QComboBox:disabled {
    background-color: #EFE7DC;
    color: #9A887C;
}

QTextEdit {
    background-color: #F7EFE4;
    color: #4A3428;
    border: 1px solid #E0CEBA;
    border-radius: 8px;
    padding: 8px;
    font-family: "Consolas", "Courier New", monospace;
    font-size: 12px;
}

QProgressBar {
    background-color: #EFE2D2;
    border: 1px solid #DCC8B2;
    border-radius: 8px;
    text-align: center;
    color: #4A3428;
    font-weight: bold;
    min-height: 24px;
}

QProgressBar::chunk {
    background-color: #D27D60;
    border-radius: 7px;
}

QSplitter::handle {
    background-color: #E5D4C0;
    border-radius: 3px;
}

QSlider::groove:horizontal {
    height: 6px;
    background: #E5D4C0;
    border-radius: 3px;
}

QSlider::handle:horizontal {
    background: #D27D60;
    border: 2px solid #FFFBF4;
    width: 15px;
    height: 15px;
    margin: -5px 0;
    border-radius: 8px;
}

QSlider::sub-page:horizontal {
    background: #8CA897;
    border-radius: 3px;
}
"""

# ==============================================================================
# 3. FFMPEG, CERTIFICADOS SSL & CONFIGURAÇÕES
# ==============================================================================

try:
    import truststore

    truststore.inject_into_ssl()
except Exception:
    pass


def criar_contexto_ssl(ignorar_ssl: bool = False) -> ssl.SSLContext | bool:
    """Cria contexto SSL compatível com certificados corporativos do Windows."""
    if ignorar_ssl:
        return False

    try:
        import truststore

        return truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    except Exception:
        pass

    ctx = ssl.create_default_context()
    if sys.platform.startswith("win"):
        pems = []
        for loja in ("ROOT", "CA"):
            try:
                for cert_bytes, encoding, _trust in ssl.enum_certificates(loja):
                    if encoding == "x509_asn":
                        try:
                            pems.append(ssl.DER_cert_to_PEM_cert(cert_bytes))
                        except Exception:
                            pass
            except Exception:
                pass
        if pems:
            try:
                ctx.load_verify_locations(cadata="\n".join(pems))
            except Exception:
                pass
    return ctx


def criar_contexto_ssl_urllib(ignorar_ssl: bool = False) -> ssl.SSLContext:
    if ignorar_ssl:
        return ssl._create_unverified_context()
    ctx = criar_contexto_ssl(ignorar_ssl=False)
    return ctx if isinstance(ctx, ssl.SSLContext) else ssl.create_default_context()


def garantir_ffmpeg() -> tuple[bool, str | None]:
    """Localiza o FFmpeg no PATH, em pastas comuns do Windows ou via static-ffmpeg."""
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")

    if not ffmpeg_path and sys.platform.startswith("win"):
        local_app = os.environ.get("LOCALAPPDATA", "")
        user_profile = os.environ.get("USERPROFILE", "")
        possiveis_pastas = [
            os.path.join(local_app, "Microsoft", "WinGet", "Links"),
            r"C:\ffmpeg\bin",
            r"C:\Program Files\ffmpeg\bin",
            r"C:\ProgramData\chocolatey\bin",
            os.path.join(user_profile, "scoop", "shims"),
        ]
        winget_pkgs = os.path.join(local_app, "Microsoft", "WinGet", "Packages")
        if os.path.isdir(winget_pkgs):
            possiveis_pastas.extend(
                glob.glob(os.path.join(winget_pkgs, "*FFmpeg*", "*", "bin"))
            )
            possiveis_pastas.extend(
                glob.glob(os.path.join(winget_pkgs, "*ffmpeg*", "**", "bin"), recursive=True)
            )

        for pasta in possiveis_pastas:
            candidato = os.path.join(pasta, "ffmpeg.exe")
            if os.path.isfile(candidato):
                os.environ["PATH"] = pasta + os.pathsep + os.environ.get("PATH", "")
                ffmpeg_path = candidato
                probe_cand = os.path.join(pasta, "ffprobe.exe")
                if os.path.isfile(probe_cand):
                    ffprobe_path = probe_cand
                break

    if not ffmpeg_path:
        try:
            import static_ffmpeg

            static_ffmpeg.add_paths()
            ffmpeg_path = shutil.which("ffmpeg")
            ffprobe_path = shutil.which("ffprobe")
        except Exception:
            pass

    if ffmpeg_path:
        AudioSegment.converter = ffmpeg_path
        if ffprobe_path:
            AudioSegment.ffprobe = ffprobe_path
        return True, ffmpeg_path

    return False, None


def carregar_config() -> dict:
    padrao = {
        "google_api_key": os.environ.get("GOOGLE_API_KEY", ""),
        "freesound_api_key": os.environ.get("FREESOUND_API_KEY", ""),
        "modelo_gemini": "gemini-3.5-flash-lite",
        "pasta_saida": PASTA_PADRAO_SAIDA,
        "pasta_efeitos": PASTA_PADRAO_EFEITOS,
        "duracao_max_efeito_ms": 3500,
        "reducao_db_efeito": 8,
        "usar_som_fundo": True,
        "tema_som_fundo": "automatico",
        "reducao_db_fundo": 16,
        "ignorar_ssl": False,
    }
    if os.path.isfile(ARQUIVO_CONFIG):
        try:
            with open(ARQUIVO_CONFIG, "r", encoding="utf-8") as f:
                dados = json.load(f)
            if isinstance(dados, dict):
                padrao.update({k: v for k, v in dados.items() if v is not None})
        except Exception:
            pass
    return padrao


def salvar_config(config: dict) -> None:
    with open(ARQUIVO_CONFIG, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=4)


# ==============================================================================
# 4. LEITURA E PREPARAÇÃO DE TEXTO
# ==============================================================================


def extrair_texto_de_arquivo(caminho_arquivo: str) -> str:
    extensao = os.path.splitext(caminho_arquivo)[1].lower()
    texto = ""

    if extensao == ".txt":
        with open(caminho_arquivo, "r", encoding="utf-8", errors="ignore") as f:
            texto = f.read()
    elif extensao == ".pdf":
        leitor = PdfReader(caminho_arquivo)
        partes = []
        for pagina in leitor.pages:
            texto_pagina = pagina.extract_text()
            if texto_pagina:
                partes.append(texto_pagina)
        texto = "\n".join(partes)
    elif extensao == ".docx":
        doc = docx.Document(caminho_arquivo)
        partes = [p.text for p in doc.paragraphs if p.text.strip()]
        texto = "\n".join(partes)
    else:
        raise ValueError("Formato não suportado. Use arquivos .txt, .pdf ou .docx.")

    return texto.strip()


def dividir_texto_em_blocos(texto: str, tamanho_max: int = 7000) -> list[str]:
    """Divide textos longos respeitando parágrafos para não truncar o roteiro."""
    paragrafos = [p.strip() for p in texto.splitlines() if p.strip()]
    blocos = []
    atual = []
    tamanho_atual = 0

    for paragrafo in paragrafos:
        if len(paragrafo) > tamanho_max:
            if atual:
                blocos.append("\n".join(atual))
                atual = []
                tamanho_atual = 0
            for i in range(0, len(paragrafo), tamanho_max):
                blocos.append(paragrafo[i : i + tamanho_max])
            continue

        if tamanho_atual + len(paragrafo) + 1 > tamanho_max and atual:
            blocos.append("\n".join(atual))
            atual = [paragrafo]
            tamanho_atual = len(paragrafo)
        else:
            atual.append(paragrafo)
            tamanho_atual += len(paragrafo) + 1

    if atual:
        blocos.append("\n".join(atual))

    return blocos or [texto]


# ==============================================================================
# 5. ROTEIRIZAÇÃO COM GOOGLE GEMINI (VOZES, EFEITOS E SOM DE FUNDO)
# ==============================================================================


def normalizar_nome(nome: str) -> str:
    sem_acentos = (
        unicodedata.normalize("NFKD", str(nome))
        .encode("ascii", "ignore")
        .decode("ascii")
    )
    limpo = re.sub(r"[^a-zA-Z0-9_-]+", "_", sem_acentos.strip().lower())
    limpo = limpo.replace("-", "_")
    return re.sub(r"_+", "_", limpo).strip("_")


def normalizar_tema_fundo(valor: str | None) -> str:
    """Normaliza o tema de fundo retornado pelo Gemini; se inválido, retorna 'nenhum'."""
    norm = normalizar_nome(valor or "")
    if norm in TEMAS_SOM_FUNDO:
        return norm
    return "nenhum"


def limpar_json_resposta(raw_text: str) -> str:
    texto = raw_text.strip()
    if texto.startswith("```json"):
        texto = texto[7:]
    elif texto.startswith("```"):
        texto = texto[3:]
    if texto.endswith("```"):
        texto = texto[:-3]
    return texto.strip()


def gerar_roteiro_com_gemini(
    texto_completo: str,
    api_key_gemini: str,
    modelo: str = "gemini-3.5-flash-lite",
    log_cb=None,
    checar_cancelamento=None,
) -> dict:
    client = genai.Client(api_key=api_key_gemini)
    blocos_texto = dividir_texto_em_blocos(texto_completo, tamanho_max=7000)

    lista_vozes = "\n".join(
        f"- '{voz}': {desc}" for voz, desc in VOZES_DISPONIVEIS.items()
    )
    lista_efeitos = ", ".join(BIBLIOTECA_EFEITOS.keys())

    mapeamento_consolidado = {}
    roteiro_consolidado = []
    efeitos_ingles_consolidado = {}
    temas_sugeridos = []

    for idx, trecho in enumerate(blocos_texto, start=1):
        if checar_cancelamento and checar_cancelamento():
            raise InterruptedError("Processo cancelado pelo usuário.")

        if log_cb:
            log_cb(f"Analisando parte {idx}/{len(blocos_texto)} do texto com o Gemini ({modelo})...")

        contexto_vozes = ""
        if mapeamento_consolidado:
            contexto_vozes = (
                "\nPersonagens já mapeados em partes anteriores (MANTENHA exatamente as mesmas vozes):\n"
                + json.dumps(mapeamento_consolidado, ensure_ascii=False)
                + "\n"
            )

        prompt = (
            "Você é um diretor de rádio-teatro e editor de audiobooks profissional.\n"
            "Analise o trecho de texto enviado, identifique o clima da narrativa para a música de fundo, "
            "identifique os personagens e crie um roteiro em JSON mapeando cada personagem para uma voz neural "
            "apropriada e sugerindo sonoplastia.\n\n"
            f"Opções de vozes neurais disponíveis:\n{lista_vozes}\n\n"
            f"Exemplos de nomes de efeitos sonoros sugeridos (ou crie termos curtos em snake_case): {lista_efeitos}\n"
            f"{contexto_vozes}\n"
            "Regras do JSON:\n"
            "1. Analise o gênero e o tom emocional da narrativa e defina o campo 'som_fundo' com EXATAMENTE uma das opções:\n"
            '   - "piano": narrativas intimistas, dramáticas, românticas, melancólicas, poéticas ou reflexivas.\n'
            '   - "epico": aventuras, batalhas, jornadas grandiosas, ação intensa ou fantasia heroica.\n'
            '   - "orquestra": contos clássicos, mistérios envolventes, fábulas ou histórias emocionantes.\n'
            '   - "nenhum": textos técnicos, informativos, didáticos, ou quando não couber música de fundo.\n'
            "2. Preencha 'mapeamento_vozes' associando cada personagem presente neste trecho a uma das vozes listadas.\n"
            "3. Preencha 'roteiro' como lista sequencial de blocos contendo:\n"
            "   - 'personagem': nome do personagem falante (ou 'Narrador').\n"
            "   - 'texto': trecho limpo para leitura em voz alta (por extenso, sem abreviações, pontuação natural).\n"
            "   - 'efeito_antes': nome curto do efeito sonoro antes da fala (ou \"\").\n"
            "   - 'efeito_depois': nome curto do efeito sonoro depois da fala (ou \"\").\n"
            "4. Preencha 'efeitos_ingles' mapeando CADA efeito usado em 'efeito_antes'/'efeito_depois' "
            "para 1 ou 2 palavras simples em INGLÊS ideais para buscar no Freesound "
            '(ex: {"passos_areia": "footsteps sand", "ondas_mar": "ocean waves"}).\n'
            "5. Retorne EXCLUSIVAMENTE um JSON válido no formato:\n"
            "{\n"
            '  "som_fundo": "piano",\n'
            '  "mapeamento_vozes": {"Narrador": "pt-BR-AntonioNeural"},\n'
            '  "efeitos_ingles": {"som_ambiente_rio": "river water"},\n'
            '  "roteiro": [{"personagem": "Narrador", "texto": "...", "efeito_antes": "", "efeito_depois": ""}]\n'
            "}\n\n"
            f"Texto para analisar:\n\n{trecho}"
        )

        resposta = client.models.generate_content(
            model=modelo,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.35,
            ),
        )

        if not resposta.text:
            raise ValueError(f"O Gemini retornou resposta vazia na parte {idx}.")

        raw_json = limpar_json_resposta(resposta.text)
        dados_parte = json.loads(raw_json)

        tema_parte = normalizar_tema_fundo(dados_parte.get("som_fundo"))
        if tema_parte != "nenhum":
            temas_sugeridos.append(tema_parte)

        efeitos_en_parte = dados_parte.get("efeitos_ingles") or {}
        if isinstance(efeitos_en_parte, dict):
            for k, v in efeitos_en_parte.items():
                if k and v:
                    efeitos_ingles_consolidado[str(k).strip().lower()] = str(v).strip()

        mapeamento_parte = dados_parte.get("mapeamento_vozes", {})
        roteiro_parte = dados_parte.get("roteiro", [])

        vozes_validas = list(VOZES_DISPONIVEIS.keys())
        for personagem, voz in mapeamento_parte.items():
            if personagem not in mapeamento_consolidado:
                if voz in VOZES_DISPONIVEIS:
                    mapeamento_consolidado[personagem] = voz
                else:
                    indice = len(mapeamento_consolidado) % len(vozes_validas)
                    mapeamento_consolidado[personagem] = (
                        "pt-BR-AntonioNeural"
                        if personagem.lower() == "narrador"
                        else vozes_validas[indice]
                    )

        for bloco in roteiro_parte:
            personagem = str(bloco.get("personagem", "Narrador")).strip() or "Narrador"
            if personagem not in mapeamento_consolidado:
                mapeamento_consolidado[personagem] = (
                    "pt-BR-AntonioNeural"
                    if personagem.lower() == "narrador"
                    else "pt-BR-FranciscaNeural"
                )
            roteiro_consolidado.append(
                {
                    "personagem": personagem,
                    "texto": str(bloco.get("texto", "")).strip(),
                    "efeito_antes": str(bloco.get("efeito_antes", "")).strip(),
                    "efeito_depois": str(bloco.get("efeito_depois", "")).strip(),
                }
            )

    if not roteiro_consolidado:
        raise ValueError("Não foi possível extrair nenhum bloco de fala do texto.")

    som_fundo_final = Counter(temas_sugeridos).most_common(1)[0][0] if temas_sugeridos else "nenhum"

    return {
        "som_fundo": som_fundo_final,
        "mapeamento_vozes": mapeamento_consolidado,
        "efeitos_ingles": efeitos_ingles_consolidado,
        "roteiro": roteiro_consolidado,
    }


# ==============================================================================
# 6. BUSCA LOCAL DE EFEITOS/MÚSICAS + DOWNLOAD OPCIONAL NO FREESOUND (API v2)
# ==============================================================================


def arquivo_valido(caminho: str) -> bool:
    return os.path.isfile(caminho) and os.path.getsize(caminho) > 1000


def encontrar_arquivo_efeito_local(nome_efeito: str, pasta_efeitos: str) -> str | None:
    """Procura o efeito na pasta local aceitando .mp3, .wav, .ogg, .flac, .m4a e .aac."""
    if not nome_efeito or not pasta_efeitos or not os.path.isdir(pasta_efeitos):
        return None

    alvo_norm = normalizar_nome(nome_efeito)
    if not alvo_norm:
        return None

    for ext in EXTENSOES_AUDIO_SUPORTADAS:
        for candidato_nome in (str(nome_efeito).strip(), alvo_norm):
            caminho = os.path.join(pasta_efeitos, f"{candidato_nome}{ext}")
            if arquivo_valido(caminho):
                return caminho

    try:
        for entrada in sorted(os.listdir(pasta_efeitos)):
            caminho = os.path.join(pasta_efeitos, entrada)
            base, ext = os.path.splitext(entrada)
            if ext.lower() in EXTENSOES_AUDIO_SUPORTADAS and arquivo_valido(caminho):
                if normalizar_nome(base) == alvo_norm:
                    return caminho
    except Exception:
        pass

    return None


def obter_url_preview(som: dict) -> str | None:
    """Obtém a URL do preview MP3 em alta qualidade ou faz fallback para baixa qualidade."""
    previews = som.get("previews") or {}
    return previews.get("preview-hq-mp3") or previews.get("preview-lq-mp3")


def pesquisar_efeito(
    termo: str,
    freesound_api_key: str,
    limite: int = 30,
    ignorar_ssl: bool = False,
    filtro_extra: str = "",
) -> list[dict]:
    """Pesquisa efeitos sonoros CC0 no endpoint oficial de busca textual da API v2 do Freesound."""
    url = f"{API_FREESOUND}/search/text/"
    filtro_base = 'license:"Creative Commons 0"'
    if filtro_extra:
        filtro_base = f"{filtro_base} {filtro_extra}"

    parametros = {
        "query": termo,
        "filter": filtro_base,
        "sort": "score",
        "fields": (
            "id,name,description,tags,username,license,"
            "duration,type,url,previews,num_downloads,"
            "avg_rating,gen_ai_preference"
        ),
        "page_size": min(limite, 150),
        "page": 1,
    }
    url_completa = url + "?" + urllib.parse.urlencode(parametros)

    requisicao = urllib.request.Request(
        url_completa,
        headers={
            "Authorization": f"Token {freesound_api_key}",
            "User-Agent": "BoraOuvir-AudiobookStudio/1.0",
        },
    )

    ctx_ssl = criar_contexto_ssl_urllib(ignorar_ssl=ignorar_ssl)
    with urllib.request.urlopen(requisicao, timeout=30, context=ctx_ssl) as resposta:
        dados = json.loads(resposta.read().decode("utf-8"))

    return dados.get("results", [])


def filtrar_cc0(resultados: list[dict]) -> list[dict]:
    """Valida licença CC0 ('Creative Commons 0') e disponibilidade do preview MP3."""
    resultados_cc0 = []
    for som in resultados:
        lic = str(som.get("license", "")).strip().lower()
        eh_cc0 = ("creative commons 0" in lic) or ("publicdomain/zero" in lic)
        if eh_cc0 and obter_url_preview(som):
            resultados_cc0.append(som)
    return resultados_cc0


def gerar_variacoes_termo(termo_base: str) -> list[str]:
    """Gera variações progressivas (do mais específico para 1 palavra) para evitar busca vazia."""
    limpo = re.sub(r"\s+", " ", termo_base.replace("_", " ").strip())
    palavras = [p for p in limpo.split(" ") if p]
    if not palavras:
        return []
    candidatos = [limpo]
    if len(palavras) > 2:
        candidatos.append(" ".join(palavras[:2]))
    if len(palavras) > 1:
        candidatos.append(palavras[-1])
        candidatos.append(palavras[0])

    # Remove duplicados preservando ordem
    vistos = set()
    saida = []
    for c in candidatos:
        cl = c.lower()
        if cl not in vistos:
            vistos.add(cl)
            saida.append(c)
    return saida


def baixar_audio(
    url: str,
    destino: str,
    tentativas: int = 3,
    ignorar_ssl: bool = False,
) -> bool:
    temporario = destino + ".part"
    ctx_ssl = criar_contexto_ssl_urllib(ignorar_ssl=ignorar_ssl)

    for tentativa in range(1, tentativas + 1):
        try:
            requisicao = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(requisicao, timeout=45, context=ctx_ssl) as resposta:
                conteudo = resposta.read()
                content_type = resposta.headers.get("Content-Type", "").lower()

            if len(conteudo) < 1000:
                raise ValueError("Arquivo recebido muito pequeno.")
            if "text/html" in content_type:
                raise ValueError("Servidor retornou HTML em vez de áudio.")

            assinatura_valida = conteudo[:3] == b"ID3" or (
                len(conteudo) >= 2 and conteudo[0] == 0xFF and (conteudo[1] & 0xE0) == 0xE0
            )
            if not assinatura_valida:
                raise ValueError("Conteúdo baixado não possui assinatura MP3 válida.")

            with open(temporario, "wb") as arquivo:
                arquivo.write(conteudo)

            os.replace(temporario, destino)
            return True

        except Exception:
            if os.path.exists(temporario):
                os.remove(temporario)
            if tentativa < tentativas:
                time.sleep(1.5)

    return False


def salvar_metadados(som: dict, caminho_audio: str) -> None:
    caminho_json = os.path.splitext(caminho_audio)[0] + ".json"
    metadados = {
        "id": som.get("id"),
        "nome": som.get("name"),
        "descricao": som.get("description"),
        "tags": som.get("tags", []),
        "autor": som.get("username"),
        "licenca": som.get("license"),
        "formato_original": som.get("type"),
        "duracao": som.get("duration"),
        "num_downloads": som.get("num_downloads"),
        "avg_rating": som.get("avg_rating"),
        "gen_ai_preference": som.get("gen_ai_preference"),
        "origem": som.get("url"),
    }
    with open(caminho_json, "w", encoding="utf-8") as arquivo:
        json.dump(metadados, arquivo, ensure_ascii=False, indent=4)


def obter_ou_baixar_efeito(
    nome_efeito: str,
    freesound_api_key: str,
    pasta_efeitos: str = PASTA_PADRAO_EFEITOS,
    termo_ingles: str = "",
    ignorar_ssl: bool = False,
    log_cb=None,
) -> str | None:
    nome_seguro = normalizar_nome(nome_efeito)
    if not nome_seguro:
        return None

    caminho_local = encontrar_arquivo_efeito_local(nome_efeito, pasta_efeitos)
    if caminho_local:
        if log_cb:
            log_cb(f"   ✓ Efeito local achado: {nome_efeito} -> {os.path.basename(caminho_local)}")
        return caminho_local

    if not freesound_api_key.strip():
        if log_cb:
            log_cb(
                f"   ⚠️ '{nome_efeito}' não encontrado em '{pasta_efeitos}' (usando pausa suave)."
            )
        return None

    os.makedirs(pasta_efeitos, exist_ok=True)
    nome_arquivo = os.path.join(pasta_efeitos, f"{nome_seguro}.mp3")

    chave_ef = str(nome_efeito).strip().lower()
    termo_base = (
        termo_ingles.strip()
        or BIBLIOTECA_EFEITOS.get(chave_ef)
        or str(nome_efeito).strip().replace("_", " ")
    )
    tentativas_termo = gerar_variacoes_termo(termo_base)

    try:
        resultados_cc0 = []
        for termo in tentativas_termo:
            if log_cb:
                log_cb(f"   🔍 '{nome_efeito}' -> buscando '{termo}' (CC0) no Freesound...")
            brutos = pesquisar_efeito(termo, freesound_api_key, ignorar_ssl=ignorar_ssl)
            resultados_cc0 = filtrar_cc0(brutos)
            if resultados_cc0:
                break
            if log_cb:
                log_cb(
                    f"   ⚠️ 0 resultados CC0 para '{termo}' (API retornou {len(brutos)} itens)."
                )

        if not resultados_cc0:
            if log_cb:
                log_cb(f"   🔍 Tentando busca alternativa genérica ('{BUSCA_FALLBACK}')...")
            brutos = pesquisar_efeito(BUSCA_FALLBACK, freesound_api_key, ignorar_ssl=ignorar_ssl)
            resultados_cc0 = filtrar_cc0(brutos)

        if not resultados_cc0:
            if log_cb:
                log_cb(f"   ❌ Nenhum efeito CC0 encontrado para '{nome_efeito}'.")
            return None

        som = resultados_cc0[0]
        url_mp3 = obter_url_preview(som)
        if not url_mp3:
            if log_cb:
                log_cb(f"   ⚠️ Preview indisponível para '{som.get('name')}'.")
            return None

        if log_cb:
            log_cb(f"   📥 Baixando '{som['name']}' (por {som['username']})...")

        if baixar_audio(url_mp3, nome_arquivo, ignorar_ssl=ignorar_ssl):
            salvar_metadados(som, nome_arquivo)
            if log_cb:
                log_cb(f"   ✓ Efeito salvo na pasta: {os.path.basename(nome_arquivo)}")
            return nome_arquivo

    except urllib.error.HTTPError as erro:
        if log_cb:
            if erro.code == 401:
                log_cb("   ❌ Chave do Freesound inválida (HTTP 401). Usando pausas sutis.")
            elif erro.code == 429:
                log_cb("   ⚠️ Limite de requisições do Freesound atingido (HTTP 429).")
            else:
                log_cb(f"   ❌ Erro HTTP {erro.code} no Freesound.")
    except Exception as erro:
        if log_cb:
            log_cb(f"   ❌ Erro ao buscar efeito '{nome_efeito}': {erro}")

    return None


def obter_ou_baixar_som_fundo(
    tema: str,
    freesound_api_key: str,
    pasta_efeitos: str = PASTA_PADRAO_EFEITOS,
    ignorar_ssl: bool = False,
    log_cb=None,
) -> str | None:
    """Procura ou baixa uma trilha de fundo ('piano', 'epico' ou 'orquestra')."""
    tema_norm = normalizar_tema_fundo(tema)
    if tema_norm == "nenhum":
        return None

    for alias in (f"fundo_{tema_norm}", f"tema_{tema_norm}", tema_norm):
        caminho_local = encontrar_arquivo_efeito_local(alias, pasta_efeitos)
        if caminho_local:
            if log_cb:
                log_cb(
                    f"   🎼 Trilha de fundo local ({tema_norm}): {os.path.basename(caminho_local)}"
                )
            return caminho_local

    if not freesound_api_key.strip():
        if log_cb:
            log_cb(
                f"   ⚠️ Trilha '{tema_norm}' (ex: {tema_norm}.mp3) não encontrada em '{pasta_efeitos}'. "
                "Seguindo sem som de fundo."
            )
        return None

    os.makedirs(pasta_efeitos, exist_ok=True)
    destino = os.path.join(pasta_efeitos, f"fundo_{tema_norm}.mp3")
    termo = TEMAS_SOM_FUNDO[tema_norm]

    try:
        if log_cb:
            log_cb(f"   🎼 Buscando som de fundo '{tema_norm}' ('{termo}') no Freesound...")

        resultados = pesquisar_efeito(
            termo,
            freesound_api_key,
            limite=30,
            ignorar_ssl=ignorar_ssl,
            filtro_extra="duration:[15 TO 300]",
        )
        resultados_cc0 = filtrar_cc0(resultados)

        if not resultados_cc0:
            resultados = pesquisar_efeito(
                termo,
                freesound_api_key,
                limite=30,
                ignorar_ssl=ignorar_ssl,
            )
            resultados_cc0 = filtrar_cc0(resultados)

        if not resultados_cc0:
            if log_cb:
                log_cb(
                    f"   ⚠️ Nenhuma trilha CC0 achada para '{tema_norm}'. Seguindo sem som de fundo."
                )
            return None

        longas = [s for s in resultados_cc0 if float(s.get("duration") or 0) >= 10.0]
        som = longas[0] if longas else resultados_cc0[0]
        url_mp3 = obter_url_preview(som)
        if not url_mp3:
            return None

        if log_cb:
            log_cb(f"   📥 Baixando trilha '{som['name']}' (por {som['username']})...")

        if baixar_audio(url_mp3, destino, ignorar_ssl=ignorar_ssl):
            salvar_metadados(som, destino)
            if log_cb:
                log_cb(f"   ✓ Trilha de fundo salva: {os.path.basename(destino)}")
            return destino

    except Exception as erro:
        if log_cb:
            log_cb(
                f"   ⚠️ Não deu para baixar a trilha '{tema_norm}' ({erro}). Seguindo sem som de fundo."
            )

    return None


# ==============================================================================
# 7. SÍNTESE DE VOZ (EDGE-TTS) E MIXAGEM FINAL (PYDUB)
# ==============================================================================


def obter_efeito_sonoro(
    nome_efeito: str,
    pasta_efeitos: str = PASTA_PADRAO_EFEITOS,
    duracao_max_ms: int = 3500,
    reducao_db: int = 8,
) -> AudioSegment:
    caminho_efeito = encontrar_arquivo_efeito_local(nome_efeito, pasta_efeitos)

    if caminho_efeito:
        try:
            som = AudioSegment.from_file(caminho_efeito)
            if len(som) > duracao_max_ms:
                som = som[:duracao_max_ms]
            som = som - reducao_db
            fade_in_ms = min(250, len(som) // 4)
            fade_out_ms = min(600, len(som) // 3)
            return som.fade_in(fade_in_ms).fade_out(fade_out_ms)
        except Exception:
            pass

    return AudioSegment.silent(duration=700)


def aplicar_som_fundo(
    audio_base: AudioSegment,
    caminho_fundo: str,
    reducao_db_fundo: int = 16,
) -> AudioSegment:
    """Sobrepõe a trilha de fundo abaixo do volume da narração com loop e fades suaves."""
    if not caminho_fundo or len(audio_base) == 0:
        return audio_base

    trilha = AudioSegment.from_file(caminho_fundo)
    if len(trilha) < 500:
        return audio_base

    trilha = trilha.set_frame_rate(audio_base.frame_rate).set_channels(audio_base.channels)

    if math.isfinite(audio_base.dBFS) and math.isfinite(trilha.dBFS):
        alvo_dbfs = audio_base.dBFS - reducao_db_fundo
        ajuste_db = max(-40.0, min(10.0, alvo_dbfs - trilha.dBFS))
        trilha = trilha + ajuste_db
    else:
        trilha = trilha - reducao_db_fundo

    alvo_ms = len(audio_base)
    if len(trilha) < alvo_ms:
        crossfade_ms = min(800, len(trilha) // 4)
        trilha_loop = trilha
        while len(trilha_loop) < alvo_ms:
            if crossfade_ms > 50 and len(trilha_loop) > crossfade_ms and len(trilha) > crossfade_ms:
                trilha_loop = trilha_loop.append(trilha, crossfade=crossfade_ms)
            else:
                trilha_loop = trilha_loop + trilha
        trilha = trilha_loop

    trilha = trilha[:alvo_ms]
    fade_in_ms = min(1500, len(trilha) // 4)
    fade_out_ms = min(2500, len(trilha) // 3)
    trilha = trilha.fade_in(fade_in_ms).fade_out(fade_out_ms)

    return audio_base.overlay(trilha)


async def construir_audiobook_multivoz(
    dados: dict,
    pasta_efeitos: str,
    duracao_max_efeito_ms: int,
    reducao_db_efeito: int,
    caminho_som_fundo: str | None = None,
    reducao_db_fundo: int = 16,
    ignorar_ssl: bool = False,
    progresso_cb=None,
    log_cb=None,
    checar_cancelamento=None,
) -> AudioSegment:
    audio_final = AudioSegment.empty()
    roteiro = dados["roteiro"]
    mapeamento = dados["mapeamento_vozes"]
    total = len(roteiro)

    ssl_opt = criar_contexto_ssl(ignorar_ssl=ignorar_ssl)
    connector = aiohttp.TCPConnector(ssl=ssl_opt)

    try:
        for idx, bloco in enumerate(roteiro):
            if checar_cancelamento and checar_cancelamento():
                raise InterruptedError("Processo cancelado pelo usuário.")

            personagem = bloco["personagem"]
            texto = bloco["texto"]
            efeito_antes = bloco.get("efeito_antes", "")
            efeito_depois = bloco.get("efeito_depois", "")
            voz = mapeamento.get(personagem, "pt-BR-FranciscaNeural")

            if progresso_cb:
                progresso_cb(idx + 1, total, personagem, voz)

            if log_cb:
                log_cb(f"🎙️ Bloco {idx + 1}/{total} | {personagem} ({voz})")

            if efeito_antes:
                if log_cb:
                    log_cb(f"   ├─ Efeito inicial: {efeito_antes}")
                audio_final += obter_efeito_sonoro(
                    efeito_antes, pasta_efeitos, duracao_max_efeito_ms, reducao_db_efeito
                )

            if texto.strip():
                with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as f_temp:
                    temp_path = f_temp.name
                try:
                    communicate = edge_tts.Communicate(texto, voz, connector=connector)
                    await communicate.save(temp_path)
                    audio_fala = AudioSegment.from_file(temp_path)
                    audio_final += audio_fala
                finally:
                    if os.path.exists(temp_path):
                        os.remove(temp_path)

            if efeito_depois:
                if log_cb:
                    log_cb(f"   └─ Efeito final: {efeito_depois}")
                audio_final += obter_efeito_sonoro(
                    efeito_depois, pasta_efeitos, duracao_max_efeito_ms, reducao_db_efeito
                )

            audio_final += AudioSegment.silent(duration=400)
    finally:
        await connector.close()

    if caminho_som_fundo:
        try:
            if log_cb:
                log_cb(
                    f"🎼 Mixando som de fundo suave ({os.path.basename(caminho_som_fundo)}, -{reducao_db_fundo} dB)..."
                )
            audio_final = aplicar_som_fundo(audio_final, caminho_som_fundo, reducao_db_fundo)
        except Exception as erro:
            if log_cb:
                log_cb(f"⚠️ Falha ao aplicar o som de fundo ({erro}). Exportando sem fundo.")

    return audio_final


# ==============================================================================
# 8. WORKER EM SEGUNDO PLANO (QTHREAD)
# ==============================================================================


class AudiobookWorker(QThread):
    etapa_atualizada = Signal(int, str, str)
    progresso_atualizado = Signal(int, str)
    log_emitido = Signal(str)
    elenco_definido = Signal(dict, int, list, str)
    concluido = Signal(str)
    erro_ocorrido = Signal(str)

    def __init__(self, caminho_arquivo: str, caminho_saida: str, config: dict):
        super().__init__()
        self.caminho_arquivo = caminho_arquivo
        self.caminho_saida = caminho_saida
        self.config = config
        self._cancelado = False

    def cancelar(self):
        self._cancelado = True

    def _esta_cancelado(self) -> bool:
        return self._cancelado

    def _log(self, msg: str):
        hora = datetime.now().strftime("%H:%M:%S")
        self.log_emitido.emit(f"[{hora}] {msg}")

    def run(self):
        try:
            ffmpeg_ok, caminho_ffmpeg = garantir_ffmpeg()
            if not ffmpeg_ok:
                raise RuntimeError(
                    "O FFmpeg não foi encontrado no sistema.\n\n"
                    "Você pode resolver de duas formas rápidas:\n"
                    "1) Pelo Python (não precisa reiniciar nada):\n"
                    "   python -m pip install static-ffmpeg\n\n"
                    "2) Pelo Windows (e depois reiniciar o terminal/VS Code):\n"
                    "   winget install Gyan.FFmpeg"
                )

            self._log(f"🔧 FFmpeg pronto: {caminho_ffmpeg}")

            # ETAPA 1: Leitura do arquivo
            self.etapa_atualizada.emit(0, "ativo", "Lendo seu texto...")
            self.progresso_atualizado.emit(5, "Abrindo e lendo o arquivo escolhido...")
            self._log(f"Lendo arquivo: {os.path.basename(self.caminho_arquivo)}")

            texto_original = extrair_texto_de_arquivo(self.caminho_arquivo)
            if not texto_original:
                raise ValueError("O arquivo escolhido tá vazio ou não tem texto legível.")

            self._log(f"Texto lido com sucesso! Total de {len(texto_original):,} caracteres.")
            self.etapa_atualizada.emit(0, "concluido", f"{len(texto_original):,} caracteres")

            if self._esta_cancelado():
                raise InterruptedError("Processo cancelado pelo usuário.")

            # ETAPA 2: Roteirização com Gemini
            self.etapa_atualizada.emit(1, "ativo", "Gemini montando roteiro...")
            self.progresso_atualizado.emit(
                15, "O Gemini tá separando os personagens e o clima da narrativa..."
            )

            dados_roteiro = gerar_roteiro_com_gemini(
                texto_completo=texto_original,
                api_key_gemini=self.config["google_api_key"],
                modelo=self.config.get("modelo_gemini", "gemini-3.5-flash-lite"),
                log_cb=self._log,
                checar_cancelamento=self._esta_cancelado,
            )

            mapeamento = dados_roteiro["mapeamento_vozes"]
            roteiro = dados_roteiro["roteiro"]
            efeitos_ingles = dados_roteiro.get("efeitos_ingles", {})
            tema_gemini = dados_roteiro.get("som_fundo", "nenhum")
            efeitos_unicos = sorted(
                {
                    ef
                    for bloco in roteiro
                    for ef in (bloco.get("efeito_antes", ""), bloco.get("efeito_depois", ""))
                    if ef
                }
            )

            usar_fundo = bool(self.config.get("usar_som_fundo", True))
            modo_fundo = self.config.get("tema_som_fundo", "automatico")

            if not usar_fundo or modo_fundo == "nenhum":
                tema_final = "nenhum"
                desc_fundo = "Nenhum (desativado por você)"
            elif modo_fundo in TEMAS_SOM_FUNDO:
                tema_final = modo_fundo
                desc_fundo = f"{LABELS_TEMAS_FUNDO[tema_final]} (escolhido por você)"
            else:
                tema_final = tema_gemini
                desc_fundo = (
                    f"{LABELS_TEMAS_FUNDO[tema_final]} (sugerido pelo Gemini)"
                    if tema_final in TEMAS_SOM_FUNDO
                    else "Nenhum (narrativa sem trilha)"
                )

            self.elenco_definido.emit(mapeamento, len(roteiro), efeitos_unicos, desc_fundo)

            self._log(
                f"Roteiro arretado! {len(mapeamento)} personagem(ns) em {len(roteiro)} bloco(s) de fala."
            )
            self._log(f"🎼 Som de fundo definido: {desc_fundo}")
            self.etapa_atualizada.emit(1, "concluido", f"{len(roteiro)} falas mapeadas")

            # ETAPA 3: Busca Local e/ou Freesound dos Efeitos + Som de Fundo
            self.etapa_atualizada.emit(2, "ativo", "Verificando efeitos...")
            pasta_efeitos = (
                self.config.get("pasta_efeitos", PASTA_PADRAO_EFEITOS).strip()
                or PASTA_PADRAO_EFEITOS
            )
            os.makedirs(pasta_efeitos, exist_ok=True)
            chave_freesound = self.config.get("freesound_api_key", "").strip()
            ignorar_ssl = bool(self.config.get("ignorar_ssl", False))

            caminho_som_fundo = None
            if tema_final != "nenhum":
                self.progresso_atualizado.emit(28, f"Preparando som de fundo: {tema_final}...")
                caminho_som_fundo = obter_ou_baixar_som_fundo(
                    tema_final,
                    chave_freesound,
                    pasta_efeitos=pasta_efeitos,
                    ignorar_ssl=ignorar_ssl,
                    log_cb=self._log,
                )

            if not efeitos_unicos and tema_final == "nenhum":
                self._log("Esse roteiro não pediu efeitos sonoros nem som de fundo.")
                self.etapa_atualizada.emit(2, "concluido", "Sem efeitos extras")
            else:
                if efeitos_unicos:
                    self._log(f"Procurando {len(efeitos_unicos)} efeito(s) na pasta: {pasta_efeitos}")
                achados = 0
                for i, ef in enumerate(efeitos_unicos, start=1):
                    if self._esta_cancelado():
                        raise InterruptedError("Processo cancelado pelo usuário.")
                    pct = 30 + int((i / max(1, len(efeitos_unicos))) * 15)
                    self.progresso_atualizado.emit(
                        pct, f"Verificando efeito {i}/{len(efeitos_unicos)}: {ef}"
                    )
                    termo_en = efeitos_ingles.get(ef.strip().lower(), "")
                    caminho_ef = obter_ou_baixar_efeito(
                        ef,
                        chave_freesound,
                        pasta_efeitos=pasta_efeitos,
                        termo_ingles=termo_en,
                        ignorar_ssl=ignorar_ssl,
                        log_cb=self._log,
                    )
                    if caminho_ef:
                        achados += 1

                resumo_etapa3 = f"{achados}/{len(efeitos_unicos)} efeitos"
                if caminho_som_fundo:
                    resumo_etapa3 += f" + {tema_final}"
                self.etapa_atualizada.emit(2, "concluido", resumo_etapa3)

            # ETAPA 4: Síntese das Vozes & Mixagem
            self.etapa_atualizada.emit(3, "ativo", "Gravando as falas...")
            modo_ssl_txt = (
                "SSL corporativo flexível" if ignorar_ssl else "SSL com certificados do Windows"
            )
            self._log(f"Iniciando gravação das vozes neurais com edge-tts ({modo_ssl_txt})...")

            def ao_avancar_bloco(atual: int, total: int, personagem: str, voz: str):
                pct = 45 + int((atual / max(1, total)) * 45)
                self.progresso_atualizado.emit(
                    pct, f"Gravando fala {atual}/{total} — {personagem} ({voz})"
                )

            audio_gerado = asyncio.run(
                construir_audiobook_multivoz(
                    dados=dados_roteiro,
                    pasta_efeitos=pasta_efeitos,
                    duracao_max_efeito_ms=int(self.config.get("duracao_max_efeito_ms", 3500)),
                    reducao_db_efeito=int(self.config.get("reducao_db_efeito", 8)),
                    caminho_som_fundo=caminho_som_fundo,
                    reducao_db_fundo=int(self.config.get("reducao_db_fundo", 16)),
                    ignorar_ssl=ignorar_ssl,
                    progresso_cb=ao_avancar_bloco,
                    log_cb=self._log,
                    checar_cancelamento=self._esta_cancelado,
                )
            )
            self.etapa_atualizada.emit(3, "concluido", "Vozes gravadas!")

            # ETAPA 5: Exportação Final do MP3
            self.etapa_atualizada.emit(4, "ativo", "Fechando o MP3...")
            self.progresso_atualizado.emit(95, "Exportando e finalizando o audiobook MP3...")

            os.makedirs(os.path.dirname(self.caminho_saida), exist_ok=True)
            audio_gerado.export(self.caminho_saida, format="mp3", bitrate="192k")

            self.progresso_atualizado.emit(100, "Pronto, visse! Seu audiobook ficou caprichado!")
            self.etapa_atualizada.emit(4, "concluido", "MP3 exportado!")
            self._log(f"🎉 Audiobook salvo com sucesso em: {self.caminho_saida}")
            self.concluido.emit(self.caminho_saida)

        except InterruptedError:
            self._log("⚠️ Produção interrompida por você.")
            self.erro_ocorrido.emit("CANCELADO")
        except Exception as erro:
            msg = str(erro)
            if "CERTIFICATE_VERIFY_FAILED" in msg or "SSLCertVerificationError" in msg:
                msg += (
                    "\n\n💡 Dica para rede corporativa/antivírus:\n"
                    "Vá na aba '🔑 Chaves de API & Ajustes', marque a opção "
                    "'Rede corporativa: ignorar verificação SSL', salve e tente novamente."
                )
            self._log(f"❌ Eita! Deu um aperreio aqui: {msg}")
            self.erro_ocorrido.emit(msg)


# ==============================================================================
# 9. INTERFACE GRÁFICA PYSIDE6 RESPONSIVA
# ==============================================================================


class EtapaCard(QFrame):
    """Cartão visual com altura mínima garantida para nunca cortar texto."""

    def __init__(self, numero: int, titulo: str):
        super().__init__()
        self.numero = numero
        self.titulo_base = titulo
        self.setObjectName("EtapaCard")
        self.setMinimumHeight(68)
        self.setMinimumWidth(135)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        self.lbl_titulo = QLabel(f"{numero}. {titulo}")
        self.lbl_titulo.setStyleSheet("font-weight: bold; font-size: 12px;")
        self.lbl_status = QLabel("No aguardo")
        self.lbl_status.setStyleSheet("font-size: 11px;")
        self.lbl_status.setWordWrap(True)

        layout.addWidget(self.lbl_titulo)
        layout.addWidget(self.lbl_status)
        layout.addStretch(1)
        self.definir_estado("aguardando", "No aguardo")

    def definir_estado(self, estado: str, detalhe: str = ""):
        estilos = {
            "aguardando": ("#F5ECE0", "#DFCEBA", "#7B6052", "⏳"),
            "ativo": ("#F9E6C4", "#DFAF5B", "#7A4C0C", "✨"),
            "concluido": ("#E3EFE7", "#8CA897", "#2F5840", "✅"),
            "erro": ("#F5DFDA", "#D48877", "#7B2F21", "❌"),
        }
        bg, borda, txt, icone = estilos.get(estado, estilos["aguardando"])
        self.setStyleSheet(
            f"QFrame#EtapaCard {{ background-color: {bg}; border: 1.5px solid {borda}; border-radius: 10px; }}"
        )
        self.lbl_titulo.setText(f"{icone} {self.numero}. {self.titulo_base}")
        self.lbl_titulo.setStyleSheet(f"font-weight: bold; font-size: 12px; color: {txt};")
        self.lbl_status.setText(detalhe or estado.capitalize())
        self.lbl_status.setStyleSheet(f"font-size: 11px; color: {txt};")


class EtapasResponsivas(QWidget):
    """Reorganiza as 5 etapas em 5, 3 ou 2 colunas conforme a largura da janela."""

    def __init__(self, cards: list[EtapaCard]):
        super().__init__()
        self.cards = cards
        self._cols_atual = 0
        self.grid = QGridLayout(self)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setSpacing(8)
        self._reorganizar(5)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        largura = event.size().width()
        if largura >= 730:
            cols = 5
        elif largura >= 440:
            cols = 3
        else:
            cols = 2

        if cols != self._cols_atual:
            self._reorganizar(cols)

    def _reorganizar(self, cols: int):
        self._cols_atual = cols
        while self.grid.count():
            self.grid.takeAt(0)

        for c in range(5):
            self.grid.setColumnStretch(c, 0)

        for i, card in enumerate(self.cards):
            linha = i // cols
            coluna = i % cols
            self.grid.addWidget(card, linha, coluna)
            self.grid.setColumnStretch(coluna, 1)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_TITULO)
        self.setMinimumSize(580, 480)

        tela = QGuiApplication.primaryScreen()
        if tela:
            geo = tela.availableGeometry()
            self.resize(min(980, int(geo.width() * 0.9)), min(780, int(geo.height() * 0.92)))
        else:
            self.resize(940, 740)

        self.config = carregar_config()
        self.caminho_arquivo_texto = ""
        self.caminho_audio_gerado = ""
        self.worker: AudiobookWorker | None = None
        self.arrastando_slider = False

        self.audio_output = QAudioOutput(self)
        self.audio_output.setVolume(0.85)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio_output)
        self.player.positionChanged.connect(self._ao_mudar_posicao_audio)
        self.player.durationChanged.connect(self._ao_mudar_duracao_audio)
        self.player.playbackStateChanged.connect(self._ao_mudar_estado_player)

        self._construir_ui()
        self._carregar_campos_config()
        self._verificar_ambiente_inicial()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if hasattr(self, "splitter_detalhes"):
            nova_orientacao = (
                Qt.Orientation.Vertical
                if event.size().width() < 680
                else Qt.Orientation.Horizontal
            )
            if self.splitter_detalhes.orientation() != nova_orientacao:
                self.splitter_detalhes.setOrientation(nova_orientacao)

    def _envolver_em_scroll(self, widget: QWidget) -> QScrollArea:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(widget)
        return scroll

    def _construir_ui(self):
        raiz = QWidget()
        raiz.setObjectName("CentralRoot")
        self.setCentralWidget(raiz)

        layout_principal = QVBoxLayout(raiz)
        layout_principal.setContentsMargins(14, 12, 14, 12)
        layout_principal.setSpacing(10)

        header = QFrame()
        header.setObjectName("CardDestaque")
        header.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Maximum)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(14, 10, 14, 10)
        header_layout.setSpacing(12)

        textos_header = QVBoxLayout()
        textos_header.setSpacing(2)
        lbl_titulo = QLabel("☀️ Bora Ouvir — Estúdio Recifense de Audiolivros")
        lbl_titulo.setObjectName("TituloHeader")
        lbl_titulo.setWordWrap(True)
        lbl_sub = QLabel(
            "Chegue mais! Escolha sua história, ajuste suas chaves ou pasta de sons e monte um audiobook arretado."
        )
        lbl_sub.setObjectName("SubtituloHeader")
        lbl_sub.setWordWrap(True)
        textos_header.addWidget(lbl_titulo)
        textos_header.addWidget(lbl_sub)

        self.lbl_badge_chaves = QLabel()
        self.lbl_badge_chaves.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.lbl_badge_chaves.setMinimumWidth(165)
        header_layout.addLayout(textos_header, 1)
        header_layout.addWidget(self.lbl_badge_chaves)
        layout_principal.addWidget(header)

        self.tabs = QTabWidget()
        self.tabs.addTab(self._envolver_em_scroll(self._criar_aba_estudio()), "🎙️ Estúdio & Processo")
        self.tabs.addTab(self._envolver_em_scroll(self._criar_aba_chaves()), "🔑 Chaves de API & Ajustes")
        layout_principal.addWidget(self.tabs, 1)

    def _criar_aba_estudio(self) -> QWidget:
        aba = QWidget()
        aba.setObjectName("ScrollConteudo")
        layout = QVBoxLayout(aba)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(12)

        card_entrada = QFrame()
        card_entrada.setObjectName("Card")
        lay_ent = QVBoxLayout(card_entrada)
        lay_ent.setContentsMargins(14, 12, 14, 12)
        lay_ent.setSpacing(10)

        lbl_sec1 = QLabel("1. Escolha o texto, o clima do som de fundo e onde guardar o áudio")
        lbl_sec1.setObjectName("TituloSecao")
        lay_ent.addWidget(lbl_sec1)

        linha_arquivo = QHBoxLayout()
        linha_arquivo.setSpacing(10)
        self.btn_escolher_arquivo = QPushButton("📂 Escolher Texto (.txt, .pdf, .docx)")
        self.btn_escolher_arquivo.clicked.connect(self._selecionar_arquivo_texto)
        self.lbl_arquivo_escolhido = QLabel("Nenhum texto selecionado ainda, visse?")
        self.lbl_arquivo_escolhido.setObjectName("TextoSuave")
        self.lbl_arquivo_escolhido.setWordWrap(True)
        linha_arquivo.addWidget(self.btn_escolher_arquivo)
        linha_arquivo.addWidget(self.lbl_arquivo_escolhido, 1)
        lay_ent.addLayout(linha_arquivo)

        linha_fundo = QHBoxLayout()
        linha_fundo.setSpacing(10)
        self.chk_som_fundo = QCheckBox("🎼 Som de fundo suave durante a narração")
        self.chk_som_fundo.toggled.connect(self._ao_alternar_flag_fundo)
        lbl_tema = QLabel("Tema:")
        self.combo_tema_fundo = QComboBox()
        for chave, rotulo in LABELS_TEMAS_FUNDO.items():
            self.combo_tema_fundo.addItem(rotulo, chave)
        self.combo_tema_fundo.setMinimumWidth(220)

        linha_fundo.addWidget(self.chk_som_fundo)
        linha_fundo.addWidget(lbl_tema)
        linha_fundo.addWidget(self.combo_tema_fundo)
        linha_fundo.addStretch(1)
        lay_ent.addLayout(linha_fundo)

        linha_saida = QHBoxLayout()
        linha_saida.setSpacing(8)
        lbl_nome_mp3 = QLabel("Nome do MP3:")
        self.input_nome_saida = QLineEdit("audiobook_recife")
        self.input_nome_saida.setPlaceholderText("Ex: minha_historia_arretada")
        self.btn_gerar = QPushButton("🚀 Vumbora! Gerar Audiolivro")
        self.btn_gerar.setObjectName("BtnPrincipal")
        self.btn_gerar.clicked.connect(self._iniciar_processo)
        self.btn_cancelar = QPushButton("✋ Cancelar")
        self.btn_cancelar.setObjectName("BtnCancelar")
        self.btn_cancelar.setEnabled(False)
        self.btn_cancelar.clicked.connect(self._cancelar_processo)

        linha_saida.addWidget(lbl_nome_mp3)
        linha_saida.addWidget(self.input_nome_saida, 1)
        linha_saida.addWidget(self.btn_gerar)
        linha_saida.addWidget(self.btn_cancelar)
        lay_ent.addLayout(linha_saida)
        layout.addWidget(card_entrada)

        card_proc = QFrame()
        card_proc.setObjectName("Card")
        lay_proc = QVBoxLayout(card_proc)
        lay_proc.setContentsMargins(14, 12, 14, 12)
        lay_proc.setSpacing(10)

        lbl_sec2 = QLabel("2. Acompanhe cada passo da produção")
        lbl_sec2.setObjectName("TituloSecao")
        lay_proc.addWidget(lbl_sec2)

        self.cards_etapas = [
            EtapaCard(1, "Ler Texto"),
            EtapaCard(2, "Roteiro IA"),
            EtapaCard(3, "Efeitos & Tema"),
            EtapaCard(4, "Vozes & Mix"),
            EtapaCard(5, "MP3 Final"),
        ]
        self.painel_etapas = EtapasResponsivas(self.cards_etapas)
        lay_proc.addWidget(self.painel_etapas)

        self.lbl_status_atual = QLabel("Tudo sossegado por aqui. Escolha um texto e aperte em Vumbora!")
        self.lbl_status_atual.setStyleSheet("font-weight: bold; color: #6E5244;")
        self.lbl_status_atual.setWordWrap(True)
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        lay_proc.addWidget(self.lbl_status_atual)
        lay_proc.addWidget(self.progress_bar)

        self.splitter_detalhes = QSplitter(Qt.Orientation.Horizontal)
        self.splitter_detalhes.setChildrenCollapsible(False)

        widget_elenco = QWidget()
        col_elenco = QVBoxLayout(widget_elenco)
        col_elenco.setContentsMargins(0, 0, 4, 0)
        col_elenco.setSpacing(4)
        lbl_elenco = QLabel("🎭 Elenco, Vozes, Tema e Efeitos")
        lbl_elenco.setStyleSheet("font-weight: bold;")
        self.txt_elenco = QTextEdit()
        self.txt_elenco.setReadOnly(True)
        self.txt_elenco.setMinimumHeight(170)
        self.txt_elenco.setMinimumWidth(220)
        self.txt_elenco.setPlaceholderText(
            "Os personagens, o som de fundo escolhido e os efeitos pedidos pelo Gemini vão aparecer aqui..."
        )
        col_elenco.addWidget(lbl_elenco)
        col_elenco.addWidget(self.txt_elenco, 1)

        widget_log = QWidget()
        col_log = QVBoxLayout(widget_log)
        col_log.setContentsMargins(4, 0, 0, 0)
        col_log.setSpacing(4)
        lbl_log = QLabel("📜 Diário de Bordo da Produção")
        lbl_log.setStyleSheet("font-weight: bold;")
        self.txt_log = QTextEdit()
        self.txt_log.setReadOnly(True)
        self.txt_log.setMinimumHeight(170)
        self.txt_log.setMinimumWidth(260)
        col_log.addWidget(lbl_log)
        col_log.addWidget(self.txt_log, 1)

        self.splitter_detalhes.addWidget(widget_elenco)
        self.splitter_detalhes.addWidget(widget_log)
        self.splitter_detalhes.setStretchFactor(0, 1)
        self.splitter_detalhes.setStretchFactor(1, 2)

        lay_proc.addWidget(self.splitter_detalhes, 1)
        layout.addWidget(card_proc, 1)

        card_player = QFrame()
        card_player.setObjectName("CardDestaque")
        lay_player = QVBoxLayout(card_player)
        lay_player.setContentsMargins(14, 10, 14, 10)
        lay_player.setSpacing(8)

        linha_p_top = QHBoxLayout()
        lbl_sec3 = QLabel("3. Espaço pra Ouvir sua Obra")
        lbl_sec3.setObjectName("TituloSecao")
        self.lbl_arquivo_player = QLabel("Nenhum audiobook pronto ainda.")
        self.lbl_arquivo_player.setObjectName("TextoSuave")
        self.lbl_arquivo_player.setWordWrap(True)
        self.btn_abrir_pasta = QPushButton("📁 Abrir Pasta de Saída")
        self.btn_abrir_pasta.setObjectName("BtnSecundario")
        self.btn_abrir_pasta.clicked.connect(self._abrir_pasta_saida)

        linha_p_top.addWidget(lbl_sec3)
        linha_p_top.addWidget(self.lbl_arquivo_player, 1)
        linha_p_top.addWidget(self.btn_abrir_pasta)
        lay_player.addLayout(linha_p_top)

        linha_controles = QHBoxLayout()
        linha_controles.setSpacing(8)
        self.btn_play_pause = QPushButton("▶ Tocar")
        self.btn_play_pause.setEnabled(False)
        self.btn_play_pause.clicked.connect(self._alternar_play_pause)

        self.btn_stop = QPushButton("⏹ Parar")
        self.btn_stop.setEnabled(False)
        self.btn_stop.clicked.connect(self.player.stop)

        self.slider_tempo = QSlider(Qt.Orientation.Horizontal)
        self.slider_tempo.setEnabled(False)
        self.slider_tempo.sliderPressed.connect(self._ao_pressionar_slider)
        self.slider_tempo.sliderReleased.connect(self._ao_soltar_slider)

        self.lbl_tempo = QLabel("00:00 / 00:00")
        self.lbl_tempo.setMinimumWidth(92)

        lbl_vol = QLabel("🔊")
        self.slider_volume = QSlider(Qt.Orientation.Horizontal)
        self.slider_volume.setRange(0, 100)
        self.slider_volume.setValue(85)
        self.slider_volume.setMaximumWidth(95)
        self.slider_volume.valueChanged.connect(lambda v: self.audio_output.setVolume(v / 100.0))

        linha_controles.addWidget(self.btn_play_pause)
        linha_controles.addWidget(self.btn_stop)
        linha_controles.addWidget(self.slider_tempo, 1)
        linha_controles.addWidget(self.lbl_tempo)
        linha_controles.addWidget(lbl_vol)
        linha_controles.addWidget(self.slider_volume)
        lay_player.addLayout(linha_controles)

        layout.addWidget(card_player)
        return aba

    def _criar_aba_chaves(self) -> QWidget:
        aba = QWidget()
        aba.setObjectName("ScrollConteudo")
        layout = QVBoxLayout(aba)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(12)

        card_api = QFrame()
        card_api.setObjectName("Card")
        lay_api = QVBoxLayout(card_api)
        lay_api.setContentsMargins(16, 14, 16, 14)
        lay_api.setSpacing(10)

        lbl_tit = QLabel("🔑 Cadastro das Chaves de API & Rede")
        lbl_tit.setObjectName("TituloSecao")
        lbl_desc = QLabel(
            f"Suas chaves ficam guardadinhas só no seu computador ({ARQUIVO_CONFIG}). Sem mistério!"
        )
        lbl_desc.setObjectName("TextoSuave")
        lbl_desc.setWordWrap(True)
        lay_api.addWidget(lbl_tit)
        lay_api.addWidget(lbl_desc)

        lay_api.addWidget(
            QLabel("Chave da API Google Gemini (Obrigatória — cria o roteiro e distribui as vozes):")
        )
        self.input_gemini_key = QLineEdit()
        self.input_gemini_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_gemini_key.setPlaceholderText("Cole aqui sua GOOGLE_API_KEY (AIza...)")
        lay_api.addWidget(self.input_gemini_key)

        lay_api.addWidget(
            QLabel(
                "Chave da API Freesound (Opcional — só usada se o som não existir na sua pasta local abaixo):"
            )
        )
        self.input_freesound_key = QLineEdit()
        self.input_freesound_key.setEchoMode(QLineEdit.EchoMode.Password)
        self.input_freesound_key.setPlaceholderText("Opcional: cole aqui sua FREESOUND_API_KEY")
        lay_api.addWidget(self.input_freesound_key)

        linha_checks = QHBoxLayout()
        self.chk_mostrar_chaves = QCheckBox("Mostrar as chaves digitadas")
        self.chk_mostrar_chaves.toggled.connect(self._alternar_visibilidade_chaves)
        self.chk_ignorar_ssl = QCheckBox(
            "Rede corporativa: ignorar verificação SSL (marque se der erro de certificado ao gravar vozes)"
        )
        linha_checks.addWidget(self.chk_mostrar_chaves)
        linha_checks.addWidget(self.chk_ignorar_ssl, 1)
        lay_api.addLayout(linha_checks)

        layout.addWidget(card_api)

        card_prefs = QFrame()
        card_prefs.setObjectName("Card")
        lay_prefs = QVBoxLayout(card_prefs)
        lay_prefs.setContentsMargins(16, 14, 16, 14)
        lay_prefs.setSpacing(10)

        lbl_prefs = QLabel("🎵 Pasta de Sons Ambientes, Fundo Musical & Saída")
        lbl_prefs.setObjectName("TituloSecao")
        lay_prefs.addWidget(lbl_prefs)

        lbl_dica_sons = QLabel(
            "Coloque nessa pasta áudios (.mp3, .wav, .ogg, .flac, .m4a) com o nome do efeito "
            "(ex: som_ambiente_rio.mp3) ou do som de fundo (piano.mp3, epico.mp3, orquestra.mp3). "
            "O estúdio procura aqui primeiro!"
        )
        lbl_dica_sons.setObjectName("TextoSuave")
        lbl_dica_sons.setWordWrap(True)
        lay_prefs.addWidget(lbl_dica_sons)

        linha_efeitos = QHBoxLayout()
        linha_efeitos.addWidget(QLabel("Pasta dos sons ambientes:"))
        self.input_pasta_efeitos = QLineEdit()
        btn_escolher_efeitos = QPushButton("Alterar Pasta")
        btn_escolher_efeitos.clicked.connect(self._selecionar_pasta_efeitos)
        btn_abrir_efeitos = QPushButton("📁 Abrir")
        btn_abrir_efeitos.setObjectName("BtnSecundario")
        btn_abrir_efeitos.clicked.connect(self._abrir_pasta_efeitos)
        linha_efeitos.addWidget(self.input_pasta_efeitos, 1)
        linha_efeitos.addWidget(btn_escolher_efeitos)
        linha_efeitos.addWidget(btn_abrir_efeitos)
        lay_prefs.addLayout(linha_efeitos)

        linha_pasta = QHBoxLayout()
        linha_pasta.addWidget(QLabel("Pasta dos audiobooks:"))
        self.input_pasta_saida = QLineEdit()
        btn_escolher_pasta = QPushButton("Alterar Pasta")
        btn_escolher_pasta.clicked.connect(self._selecionar_pasta_saida)
        linha_pasta.addWidget(self.input_pasta_saida, 1)
        linha_pasta.addWidget(btn_escolher_pasta)
        lay_prefs.addLayout(linha_pasta)

        grid_prefs = QGridLayout()
        grid_prefs.setSpacing(8)
        grid_prefs.addWidget(QLabel("Modelo Gemini:"), 0, 0)
        self.combo_modelo = QComboBox()
        self.combo_modelo.setEditable(True)
        self.combo_modelo.addItems(
            ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-3.8-flash"]
        )
        grid_prefs.addWidget(self.combo_modelo, 0, 1)

        grid_prefs.addWidget(QLabel("Duração máx. efeito (ms):"), 1, 0)
        self.spin_duracao_efeito = QSpinBox()
        self.spin_duracao_efeito.setRange(800, 10000)
        self.spin_duracao_efeito.setSingleStep(500)
        grid_prefs.addWidget(self.spin_duracao_efeito, 1, 1)

        grid_prefs.addWidget(QLabel("Suavizar efeito (-dB):"), 2, 0)
        self.spin_reducao_db = QSpinBox()
        self.spin_reducao_db.setRange(0, 24)
        grid_prefs.addWidget(self.spin_reducao_db, 2, 1)

        grid_prefs.addWidget(QLabel("Suavizar som de fundo (-dB abaixo da voz):"), 3, 0)
        self.spin_reducao_db_fundo = QSpinBox()
        self.spin_reducao_db_fundo.setRange(8, 32)
        grid_prefs.addWidget(self.spin_reducao_db_fundo, 3, 1)
        grid_prefs.setColumnStretch(1, 1)
        lay_prefs.addLayout(grid_prefs)

        linha_salvar = QHBoxLayout()
        linha_salvar.addStretch(1)
        btn_salvar_config = QPushButton("💾 Salvar Chaves e Ajustes")
        btn_salvar_config.setObjectName("BtnPrincipal")
        btn_salvar_config.clicked.connect(self._salvar_campos_config)
        linha_salvar.addWidget(btn_salvar_config)
        lay_prefs.addLayout(linha_salvar)

        layout.addWidget(card_prefs)
        layout.addStretch(1)
        return aba

    # --------------------------------------------------------------------------
    # CONFIGURAÇÃO & VALIDAÇÕES
    # --------------------------------------------------------------------------

    def _ao_alternar_flag_fundo(self, ativo: bool):
        self.combo_tema_fundo.setEnabled(ativo)

    def _carregar_campos_config(self):
        self.input_gemini_key.setText(self.config.get("google_api_key", ""))
        self.input_freesound_key.setText(self.config.get("freesound_api_key", ""))
        self.chk_ignorar_ssl.setChecked(bool(self.config.get("ignorar_ssl", False)))
        self.combo_modelo.setCurrentText(self.config.get("modelo_gemini", "gemini-3.5-flash-lite"))
        self.spin_duracao_efeito.setValue(int(self.config.get("duracao_max_efeito_ms", 3500)))
        self.spin_reducao_db.setValue(int(self.config.get("reducao_db_efeito", 8)))
        self.spin_reducao_db_fundo.setValue(int(self.config.get("reducao_db_fundo", 16)))
        self.input_pasta_saida.setText(self.config.get("pasta_saida", PASTA_PADRAO_SAIDA))
        self.input_pasta_efeitos.setText(self.config.get("pasta_efeitos", PASTA_PADRAO_EFEITOS))

        usar_fundo = bool(self.config.get("usar_som_fundo", True))
        self.chk_som_fundo.setChecked(usar_fundo)
        self.combo_tema_fundo.setEnabled(usar_fundo)
        tema_salvo = self.config.get("tema_som_fundo", "automatico")
        idx_tema = self.combo_tema_fundo.findData(tema_salvo)
        self.combo_tema_fundo.setCurrentIndex(idx_tema if idx_tema >= 0 else 0)

        self._atualizar_badge_chaves()

    def _sincronizar_opcoes_estudio_na_config(self):
        self.config["usar_som_fundo"] = self.chk_som_fundo.isChecked()
        self.config["tema_som_fundo"] = self.combo_tema_fundo.currentData() or "automatico"

    def _salvar_campos_config(self):
        self.config["google_api_key"] = self.input_gemini_key.text().strip()
        self.config["freesound_api_key"] = self.input_freesound_key.text().strip()
        self.config["ignorar_ssl"] = self.chk_ignorar_ssl.isChecked()
        self.config["modelo_gemini"] = self.combo_modelo.currentText().strip() or "gemini-3.5-flash-lite"
        self.config["duracao_max_efeito_ms"] = self.spin_duracao_efeito.value()
        self.config["reducao_db_efeito"] = self.spin_reducao_db.value()
        self.config["reducao_db_fundo"] = self.spin_reducao_db_fundo.value()
        self.config["pasta_saida"] = self.input_pasta_saida.text().strip() or PASTA_PADRAO_SAIDA
        self.config["pasta_efeitos"] = self.input_pasta_efeitos.text().strip() or PASTA_PADRAO_EFEITOS
        self._sincronizar_opcoes_estudio_na_config()

        salvar_config(self.config)
        self._atualizar_badge_chaves()
        QMessageBox.information(
            self,
            "Tudo guardado!",
            "Pronto, visse! Suas chaves, pasta de sons e preferências foram salvas direitinho.",
        )

    def _atualizar_badge_chaves(self):
        tem_gemini = bool(self.config.get("google_api_key", "").strip())
        tem_freesound = bool(self.config.get("freesound_api_key", "").strip())
        if tem_gemini and tem_freesound:
            texto = "🟢 Gemini & Freesound\nCadastrados"
            estilo = (
                "background-color: #E3EFE7; color: #2F5840; border: 1px solid #8CA897; "
                "border-radius: 10px; padding: 8px 12px; font-weight: bold;"
            )
        elif tem_gemini:
            texto = "🟡 Gemini OK\n(Sons da pasta local)"
            estilo = (
                "background-color: #F7E8C1; color: #6B4D10; border: 1px solid #D5AE5D; "
                "border-radius: 10px; padding: 8px 12px; font-weight: bold;"
            )
        else:
            texto = "🔴 Falta chave Gemini\nCadastre na aba ao lado"
            estilo = (
                "background-color: #F5DFDA; color: #7B2F21; border: 1px solid #D48877; "
                "border-radius: 10px; padding: 8px 12px; font-weight: bold;"
            )
        self.lbl_badge_chaves.setText(texto)
        self.lbl_badge_chaves.setStyleSheet(estilo)

    def _alternar_visibilidade_chaves(self, mostrar: bool):
        modo = QLineEdit.EchoMode.Normal if mostrar else QLineEdit.EchoMode.Password
        self.input_gemini_key.setEchoMode(modo)
        self.input_freesound_key.setEchoMode(modo)

    def _verificar_ambiente_inicial(self):
        self._adicionar_log("☀️ Bem-vindo ao Bora Ouvir! Estúdio prontinho pra trabalhar.")
        ffmpeg_ok, caminho_ffmpeg = garantir_ffmpeg()
        if ffmpeg_ok:
            self._adicionar_log(f"🔧 FFmpeg detectado em: {caminho_ffmpeg}")
        else:
            self._adicionar_log(
                "⚠️ Atenção: FFmpeg não encontrado ainda. Rode 'pip install static-ffmpeg' ou 'winget install Gyan.FFmpeg'."
            )
        pasta_ef = self.config.get("pasta_efeitos", PASTA_PADRAO_EFEITOS)
        self._adicionar_log(f"🎵 Pasta de sons ambientes e temas: {pasta_ef}")
        if not self.config.get("google_api_key", "").strip():
            self._adicionar_log(
                "🔑 Dica: vá na aba 'Chaves de API & Ajustes' e cadastre sua chave do Google Gemini."
            )

    # --------------------------------------------------------------------------
    # AÇÕES DE ARQUIVO E PROCESSAMENTO
    # --------------------------------------------------------------------------

    def _selecionar_arquivo_texto(self):
        caminho, _ = QFileDialog.getOpenFileName(
            self,
            "Escolha seu texto para virar audiobook",
            "",
            "Documentos de Texto (*.txt *.pdf *.docx)",
        )
        if caminho:
            self.caminho_arquivo_texto = caminho
            nome = os.path.basename(caminho)
            base = os.path.splitext(nome)[0]
            self.lbl_arquivo_escolhido.setText(f"📄 {nome} ({caminho})")
            self.input_nome_saida.setText(normalizar_nome(base) or "audiobook_recife")
            self._adicionar_log(f"📄 Arquivo escolhido: {nome}")

    def _selecionar_pasta_saida(self):
        pasta = QFileDialog.getExistingDirectory(self, "Escolha onde salvar os audiobooks")
        if pasta:
            self.input_pasta_saida.setText(pasta)

    def _selecionar_pasta_efeitos(self):
        pasta = QFileDialog.getExistingDirectory(self, "Escolha a pasta dos seus sons ambientes")
        if pasta:
            self.input_pasta_efeitos.setText(pasta)

    def _abrir_pasta_no_sistema(self, pasta: str):
        os.makedirs(pasta, exist_ok=True)
        if sys.platform.startswith("win"):
            os.startfile(pasta)
        elif sys.platform == "darwin":
            os.system(f'open "{pasta}"')
        else:
            os.system(f'xdg-open "{pasta}"')

    def _abrir_pasta_saida(self):
        self._abrir_pasta_no_sistema(self.config.get("pasta_saida", PASTA_PADRAO_SAIDA))

    def _abrir_pasta_efeitos(self):
        pasta = self.input_pasta_efeitos.text().strip() or PASTA_PADRAO_EFEITOS
        self._abrir_pasta_no_sistema(pasta)

    def _resetar_painel_processo(self):
        for card in self.cards_etapas:
            card.definir_estado("aguardando", "No aguardo")
        self.progress_bar.setValue(0)
        self.txt_elenco.clear()
        self.txt_log.clear()

    def _iniciar_processo(self):
        if not self.config.get("google_api_key", "").strip():
            QMessageBox.warning(
                self,
                "Falta a chave do Gemini",
                "Oxente! Antes de começar, cadastre sua chave do Google Gemini lá na aba 'Chaves de API & Ajustes'.",
            )
            self.tabs.setCurrentIndex(1)
            return

        if not self.caminho_arquivo_texto or not os.path.isfile(self.caminho_arquivo_texto):
            QMessageBox.warning(
                self,
                "Cadê o texto?",
                "Escolha primeiro um arquivo (.txt, .pdf ou .docx) pra gente transformar em áudio!",
            )
            return

        self._sincronizar_opcoes_estudio_na_config()
        salvar_config(self.config)

        nome_arquivo = normalizar_nome(self.input_nome_saida.text()) or "audiobook_recife"
        pasta_saida = self.config.get("pasta_saida", PASTA_PADRAO_SAIDA)
        caminho_saida = os.path.join(pasta_saida, f"{nome_arquivo}.mp3")

        if self.player.playbackState() != QMediaPlayer.PlaybackState.StoppedState:
            self.player.stop()
        self.player.setSource(QUrl())

        self._resetar_painel_processo()
        self.btn_gerar.setEnabled(False)
        self.btn_escolher_arquivo.setEnabled(False)
        self.chk_som_fundo.setEnabled(False)
        self.combo_tema_fundo.setEnabled(False)
        self.btn_cancelar.setEnabled(True)

        self.worker = AudiobookWorker(self.caminho_arquivo_texto, caminho_saida, dict(self.config))
        self.worker.etapa_atualizada.connect(self._ao_atualizar_etapa)
        self.worker.progresso_atualizado.connect(self._ao_atualizar_progresso)
        self.worker.log_emitido.connect(self._adicionar_log)
        self.worker.elenco_definido.connect(self._ao_definir_elenco)
        self.worker.concluido.connect(self._ao_concluir_audiobook)
        self.worker.erro_ocorrido.connect(self._ao_ocorrer_erro)
        self.worker.start()

    def _cancelar_processo(self):
        if self.worker and self.worker.isRunning():
            self.btn_cancelar.setEnabled(False)
            self.lbl_status_atual.setText("Segura as pontas... cancelando a produção...")
            self.worker.cancelar()

    # --------------------------------------------------------------------------
    # SLOTS DE FEEDBACK DO WORKER
    # --------------------------------------------------------------------------

    def _ao_atualizar_etapa(self, idx: int, estado: str, detalhe: str):
        if 0 <= idx < len(self.cards_etapas):
            self.cards_etapas[idx].definir_estado(estado, detalhe)

    def _ao_atualizar_progresso(self, porcentagem: int, mensagem: str):
        self.progress_bar.setValue(porcentagem)
        self.lbl_status_atual.setText(mensagem)

    def _adicionar_log(self, texto: str):
        self.txt_log.append(texto)

    def _ao_definir_elenco(self, mapeamento: dict, total_blocos: int, efeitos: list, desc_fundo: str):
        linhas = [
            f"🎼 Som de fundo: {desc_fundo}",
            f"Total de falas: {total_blocos}\n",
        ]
        for personagem, voz in mapeamento.items():
            linhas.append(f"🎭 {personagem}\n   ↳ {voz}")
        if efeitos:
            linhas.append("\n🎵 Efeitos pedidos no roteiro:")
            for ef in efeitos:
                linhas.append(f"   • {ef}")
        self.txt_elenco.setPlainText("\n".join(linhas))

    def _restaurar_botoes(self):
        self.btn_gerar.setEnabled(True)
        self.btn_escolher_arquivo.setEnabled(True)
        self.chk_som_fundo.setEnabled(True)
        self.combo_tema_fundo.setEnabled(self.chk_som_fundo.isChecked())
        self.btn_cancelar.setEnabled(False)

    def _ao_concluir_audiobook(self, caminho_mp3: str):
        self._restaurar_botoes()
        self.caminho_audio_gerado = caminho_mp3
        self.lbl_arquivo_player.setText(f"🎧 Pronto para ouvir: {os.path.basename(caminho_mp3)}")

        self.player.setSource(QUrl.fromLocalFile(os.path.abspath(caminho_mp3)))
        self.btn_play_pause.setEnabled(True)
        self.btn_stop.setEnabled(True)
        self.slider_tempo.setEnabled(True)

        QMessageBox.information(
            self,
            "Audiolivro Pronto!",
            f"Arretado demais! Seu audiobook foi criado e mixado com sucesso:\n\n{caminho_mp3}",
        )

    def _ao_ocorrer_erro(self, mensagem: str):
        self._restaurar_botoes()
        if mensagem == "CANCELADO":
            self.lbl_status_atual.setText("Produção cancelada. Quando quiser, é só tentar de novo!")
            return

        for card in self.cards_etapas:
            if "✨" in card.lbl_titulo.text():
                card.definir_estado("erro", "Interrompido")

        self.lbl_status_atual.setText("Ops! Aconteceu um imprevisto na produção.")
        QMessageBox.critical(self, "Eita, deu erro!", mensagem)

    # --------------------------------------------------------------------------
    # PLAYER INTEGRADO
    # --------------------------------------------------------------------------

    def _alternar_play_pause(self):
        if self.player.playbackState() == QMediaPlayer.PlaybackState.PlayingState:
            self.player.pause()
        else:
            self.player.play()

    def _ao_mudar_estado_player(self, estado):
        if estado == QMediaPlayer.PlaybackState.PlayingState:
            self.btn_play_pause.setText("⏸ Pausar")
        else:
            self.btn_play_pause.setText("▶ Tocar")

    def _ao_mudar_duracao_audio(self, duracao_ms: int):
        self.slider_tempo.setRange(0, duracao_ms)
        self._atualizar_label_tempo(self.player.position(), duracao_ms)

    def _ao_mudar_posicao_audio(self, posicao_ms: int):
        if not self.arrastando_slider:
            self.slider_tempo.setValue(posicao_ms)
        self._atualizar_label_tempo(posicao_ms, self.player.duration())

    def _ao_pressionar_slider(self):
        self.arrastando_slider = True

    def _ao_soltar_slider(self):
        self.arrastando_slider = False
        self.player.setPosition(self.slider_tempo.value())

    def _atualizar_label_tempo(self, pos_ms: int, dur_ms: int):
        def fmt(ms: int) -> str:
            seg = max(0, ms // 1000)
            return f"{seg // 60:02d}:{seg % 60:02d}"

        self.lbl_tempo.setText(f"{fmt(pos_ms)} / {fmt(dur_ms)}")


# ==============================================================================
# 10. PONTO DE ENTRADA
# ==============================================================================


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Segoe UI", 10))
    app.setStyleSheet(QSS_RECIFE_PASTEL)

    janela = MainWindow()
    janela.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()