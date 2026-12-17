"""
╔══════════════════════════════════════════════════════════════════╗
║                    👹  MONSTRÃO BOT  🔥                          ║
║                Bot Oficial do servidor CSI                       ║
║                        v1.0 — Online                              ║
╚══════════════════════════════════════════════════════════════════╝

Módulos:
  • VoiceMaster  — Calls temporárias com painel de controle
  • Logs Call    — Registra entradas/saídas/trocas de voz
  • Logs Chat    — Registra mensagens editadas/apagadas
  • Boas-vindas  — Recebe membros novos e registra quem convidou
  • Aniversários — Parabeniza a galera automaticamente
  • Diálogo      — Monstrão aprende a conversar com a galera
  • Armadilha    — Canal-isca que castiga contas hackeadas/spammers
  • Config       — Comandos pra configurar os canais/categorias do bot
  • Sedutores    — Fotos estilo Instagram e vencedor da semana (by Shin)

Prefixo de comando: m!  (ou M!)
"""

import discord
from discord import app_commands
from discord.ext import commands, tasks
import aiohttp
import sqlite3
import time
import asyncio
import os
import re
import json
import random
import io
import unicodedata
from collections import deque
from datetime import datetime, timedelta, timezone

from dotenv import load_dotenv
load_dotenv()

# ══════════════════════════════════════════════════════════════════
#  ⚙️  CONFIGURAÇÕES GERAIS
# ══════════════════════════════════════════════════════════════════

TOKEN = os.getenv("MONSTRAO_TOKEN") or os.getenv("TOKEN")

# 📸 Sedutores - by Shin
CANAL_ID          = 1581205083910045807   # canal dos posts
CANAL_STAFF_ID    = 1573875187689193634   # canal que recebe as denúncias
CARGO_VENCEDOR_ID = 1581206505783300126   # cargo "Sedutor da Semana"

PREFIXOS = ["m!", "M!"]

# Pasta de dados persistente (volume do Railway montado em /data).
# Pode ser trocada com a env var DATA_DIR se precisar rodar local sem o volume.
DATA_DIR = os.getenv("DATA_DIR", "/data")
os.makedirs(DATA_DIR, exist_ok=True)

CONFIG_FILE      = os.path.join(DATA_DIR, "monstrao_config.json")
DIALOGO_FILE     = os.path.join(DATA_DIR, "monstrao_dialogo.json")
ANIVERSARIO_FILE = os.path.join(DATA_DIR, "monstrao_aniversarios.json")
TICKETS_FILE     = os.path.join(DATA_DIR, "monstrao_tickets.json")
CENTRAIS_CUSTOM_FILE = os.path.join(DATA_DIR, "monstrao_centrais_custom.json")
CONVITES_FILE    = os.path.join(DATA_DIR, "monstrao_convites.json")   # contagem de convites (persistente)
VOZ_TEMPO_FILE   = os.path.join(DATA_DIR, "monstrao_voz_tempo.json")  # tempo total em call por membro (persistente)

# Calls privadas monitoradas (m!privado / m!privadotodos)
PRIVADO_FILE = os.path.join(DATA_DIR, "monstrao_privado.json")   # tempo em calls privadas (persistente)

# IDs das calls consideradas "privadas" (só elas são monitoradas)
CALLS_PRIVADAS_IDS = {
    1560081261966397450,
    1560082101527773184,
    1499002771108790272,
    1499002769586131054,
}

# Ranking de tempo em call (.vercallmembros / m!vercallmembros)
RANKING_CALL_TOP        = 10    # quantos membros aparecem no ranking
RANKING_CALL_APAGAR_EM  = 300   # segundos até apagar a mensagem do ranking (5 minutos)

# Ranking FIXO (ao vivo): uma mensagem que fica sempre no canal abaixo e é editada a cada minuto.
# Diferente do comando, ela nunca é apagada. Pode ser trocado com m!setrankingcall #canal
DEFAULT_RANKING_CALL_CHANNEL_ID = 1559420312552996915
RANKING_FIXO_TOP                = 25    # quantos membros aparecem no ranking fixo

VM_LOBBY_NAME    = "🔜 cria sua call, guerreiro(a)"
VM_DEFAULT_LIMIT = 0     # 0 = sem limite
VM_EMPTY_DELAY   = 5     # segundos antes de deletar call vazia

# Canal padrão do painel de tickets (pode ser trocado com m!ticketpainel #canal)
DEFAULT_TICKET_CHANNEL_ID = 1499002823202050120

# Categoria padrão onde os canais de ticket nascem (pode ser trocada com m!setticketcategoria)
DEFAULT_TICKET_CATEGORIA_ID = 1499002724442837052

# Imagens padrão do painel — dá pra atualizar com m!setticketimagens caso o link expire
DEFAULT_TICKET_IMG_URL = "https://cdn.discordapp.com/attachments/1438634577470947429/1447619136091062332/Design_sem_nome_2.gif?ex=6aa425e1&is=6aa2d461&hm=83bc4816173c0190bbcbe75287d26dde1f01105699a936a3c634945db8056a53"
DEFAULT_TICKET_THUMB_URL = "https://cdn.discordapp.com/attachments/1429893251560636606/1547775993194749982/image.png?ex=6aa4a639&is=6aa354b9&hm=c4ccec7592bef497ccbdba4a6957ff455e1082f5c326f02637f730e62768d068"

# Canal e categoria padrão da central de Recrutamento (segundo painel, separado do de suporte)
DEFAULT_RECRUTAMENTO_CHANNEL_ID   = 1547787977562783845
DEFAULT_RECRUTAMENTO_CATEGORIA_ID = 1499002717526556682

# Canal padrão de boas-vindas (usado quando m!setwelcome ainda não foi configurado)
DEFAULT_WELCOME_CHANNEL_ID = 1499002798434680944

# Canal padrão do log de convites (usado quando m!setconvites ainda não foi configurado)
DEFAULT_INVITE_LOG_CHANNEL_ID = 1554532119865200670

# Canal padrão de log de tickets (usado quando m!setlogtickets ainda não foi configurado) —
# recebe o log detalhado de TODOS os eventos de ticket (abertura, reivindicação e fechamento),
# de TODAS as centrais (suporte, recrutamento e qualquer central customizada).
DEFAULT_TICKET_LOG_CHANNEL_ID = 1547789898919182426

# Canal que recebe o alerta do comando m!investigar (contas suspeitas de serem a mesma pessoa/IP)
CANAL_INVESTIGAR_ID = 1304658654292869206

# Fuso usado nos horários DENTRO do arquivo de transcript (Brasília = UTC-3)
FUSO_BR = timezone(timedelta(hours=-3))

# Máximo de mensagens lidas pro transcript (proteção pra tickets gigantes)
TRANSCRIPT_LIMITE_MENSAGENS = 5000

# Se True, também manda o transcript na DM de quem abriu o ticket
ENVIAR_TRANSCRIPT_DM_DONO = False

# Guarda os tickets que já estão sendo fechados (evita clique duplo no botão)
_TICKETS_FECHANDO: set = set()

# Cargo que, ao ser concedido a um membro, dispara uma mensagem de boas-vindas
# especial (com imagem) no canal definido logo abaixo.
CARGO_BOAS_VINDAS_ESPECIAL_ID = 1522444449651626024
CANAL_BOAS_VINDAS_ESPECIAL_ID = 1499002824627847299
IMAGEM_BOAS_VINDAS_ESPECIAL_URL = "https://cdn.discordapp.com/attachments/926913851172204577/1547980609769709699/ChatGPT_Image_11_de_set._de_2026_11_42_01.png?ex=6aa564c9&is=6aa41349&hm=9dd59c0c3fd0c1b4755d8eb3f835ff34abd12b7d944fb150d66880c589e25124"

# Cargo de Visitante — ao ser concedido, dispara sua própria mensagem de
# boas-vindas (com imagem) sempre no canal fixo definido abaixo.
CARGO_VISITANTE_ID = 1499002622881828924
CANAL_VISITANTE_ID = 1499002824627847299
IMAGEM_VISITANTE_URL = "https://cdn.discordapp.com/attachments/926913851172204577/1553980703362777138/ChatGPT_Image_28_de_set._de_2026_01_04_15.png?ex=6abb38cf&is=6ab9e74f&hm=21fb4f6e0bd8a1b15fcfd52692a4b2739ccde2558d8f3440bcb22a74fa3dae4e"

# Cargo marcado (junto com a pessoa nova) nas boas-vindas de membro/visitante,
# pra chamar a galera pra recepcionar quem chegou.
CARGO_RECEPCAO_ID = 1565330867126145115

# Cargo que, ao ser concedido a um membro, dispara uma mensagem de PARCERIA
# (com imagem) sempre no canal fixo definido abaixo.
CARGO_PARCERIA_ID = 1499002646651080794
CANAL_PARCERIA_ID = 1499002824627847299
IMAGEM_PARCERIA_URL = "https://cdn.discordapp.com/attachments/926913851172204577/1549443648444309584/ChatGPT_Image_15_de_set._de_2026_12_35_40.png?ex=6aaab759&is=6aa965d9&hm=3b2b98ff2fcde5f71857d4630f34aa955124df623da1ded84a2219d6ea7d06d0"

# ══════════════════════════════════════════════════════════════════
#  🪤  CANAL ARMADILHA (isca pra contas hackeadas / spammers)
# ══════════════════════════════════════════════════════════════════
# Quem mandar QUALQUER mensagem nesse canal:
#   • leva mute (timeout) de ARMADILHA_MUTE_HORAS horas
#   • tem apagado tudo que mandou em QUALQUER canal nos últimos ARMADILHA_JANELA_MIN minutos
#   • recebe uma DM avisando pra falar com a staff
#   • é anunciado(a) no próprio canal armadilha
CANAL_ARMADILHA_ID = 1571256057727025232
IMAGEM_ARMADILHA_URL = "https://cdn.discordapp.com/attachments/926913851172204577/1571257094961627226/file_000000000a58820eb9693bd23a845438.png?ex=6afa12b3&is=6af8c133&hm=0c509f7f64181418bb7df806fbcab926f2086db91a8cd240df1b1c8f8124f81f"
ARMADILHA_MUTE_HORAS = 24
ARMADILHA_JANELA_MIN = 5
ARMADILHA_MAX_MSGS_RASTREADAS = 500   # teto de mensagens guardadas por pessoa (só ids, bem leve)
ARMADILHA_COOLDOWN_SEG = 60           # msgs extras da mesma pessoa logo após cair são só apagadas
ARMADILHA_MARCA = "🪤 Canal Armadilha • Monstrão"   # rodapé que identifica o painel fixo

# Cargos que sempre podem ver e reivindicar os tickets da central de Recrutamento
# (independente de qual cargo estiver configurado com m!setcargoticket recrutamento @cargo).
# Todos eles também são MARCADOS (mencionados) quando um ticket de recrutamento é aberto.
RECRUTAMENTO_STAFF_ROLE_IDS = [
    1499002605194706995,
    1547958453530525747,
    1547958619268714569,
    1547958651459870741,
    1499002606658523196,
]

# ══════════════════════════════════════════════════════════════════
#  💌  CORREIO ELEGANTE — opção do painel de Suporte que abre um TÓPICO privado
# ══════════════════════════════════════════════════════════════════
# • O ticket NÃO é um canal: é um tópico (thread privada) dentro do canal #correio-elegante,
#   que o Monstrão cria sozinho na categoria abaixo (tópico não pode ficar direto na categoria).
# • Só enxergam o tópico: quem abriu + quem tem o cargo CORREIO_CARGO_ID (+ quem assumir).
# • Só quem abriu e quem tem o cargo fecham: basta escrever a frase CORREIO_FRASE_FECHAR
#   e o tópico é apagado depois de CORREIO_FECHAR_APOS_SEG segundos.
CORREIO_TIPO            = "correio_elegante"          # chave do tipo no select
CORREIO_CATEGORIA_ID    = 1499002724442837052         # categoria onde nasce o canal-pai dos tópicos
CORREIO_CARGO_ID        = 1579140720340508712         # cargo que vê / responde / fecha
CORREIO_AVISO_CANAL_ID  = 1579551725583597688         # canal que recebe "alguém criou um tópico, quem responde?"
CORREIO_CANAL_NOME      = "correio-elegante"
CORREIO_EMOJI_ASSUMIR   = "✅"                         # quem clicar assume o tópico
CORREIO_FRASE_FECHAR    = "estou fechando aqui ok"    # comparada sem acento/pontuação/maiúscula
CORREIO_FECHAR_APOS_SEG = 300                         # 5 minutos
CORREIO_SO_CARGO_ASSUME = True                        # True = só quem tem o cargo (ou admin) consegue assumir
CORREIO_MARCAR_CARGO    = True                        # True = marca o cargo na mensagem de aviso

# ══════════════════════════════════════════════════════════════════
#  🎫  CENTRAIS DE TICKET — cada chave é um painel independente,
#      com seu próprio canal, categoria e opções no select.
# ══════════════════════════════════════════════════════════════════
TICKET_CENTRAIS = {
    "suporte": {
        "nome_config":  "ticket",   # prefixo usado nas chaves salvas em CONFIG_FILE
        "titulo":       "🛡️ Central de Suporte CSI 💚🦇",
        "intro": (
            "e aí, guerreiro(a)!! bateu uma dúvida, quer fechar parceria com a CSI, topa entrar "
            "pra staff ou precisa denunciar alguma zoeira fora da linha? 👹\n\n"
            "abre um ticket ali embaixo que a nossa equipe corre pra te atender!!"
        ),
        "canal_padrao_id":    DEFAULT_TICKET_CHANNEL_ID,
        "categoria_padrao_id": DEFAULT_TICKET_CATEGORIA_ID,
        "usar_imagens": True,   # usa as imagens padrão/configuráveis do painel principal
        # tipo -> (emoji, label, descrição curta pro select)
        "tipos": {
            "suporte":     ("🛟", "Suporte",     "Dúvidas, ajuda geral e problemas no servidor"),
            "parceria":    ("🤝", "Parceria",    "Quer fechar uma parceria com a CSI"),
            "reclamacao":  ("⚠️", "Reclamação", "Denúncias e quebra de regras"),
            "seja_staff":  ("🧑‍💼", "Seja Staff", "Quer entrar pra equipe de staff da CSI"),
            CORREIO_TIPO:  ("💌", "Correio Elegante", "Mande um correio elegante pra alguém da CSI"),
        },
    },
    "recrutamento": {
        "nome_config":  "ticket_recrutamento",
        "titulo":       "📋 Recrutamento CSI 🦇",
        "intro": (
            "topa fazer parte da equipe da CSI?? 👹🔥\n\n"
            "abre um ticket de recrutamento ali embaixo que a staff vem falar com você!!"
        ),
        "canal_padrao_id":    DEFAULT_RECRUTAMENTO_CHANNEL_ID,
        "categoria_padrao_id": DEFAULT_RECRUTAMENTO_CATEGORIA_ID,
        "usar_imagens": False,
        "tipos": {
            "recrutamento": ("📋", "Recrutamento", "Quer se candidatar pra entrar na equipe da CSI"),
            "recrutamento2": ("📋", "Recrutamento 2", "Quer se candidatar pra entrar na equipe da CSI"),
            "mudanca_nick": ("✏️", "Mudança de Nick", "Quer pedir uma mudança de nick"),
            "convidados":   ("🎟️", "Convidados!", "Foi convidado(a) por alguém da CSI"),
            "parceria":     ("🤝", "Parceria", "Quer fechar uma parceria com a CSI"),
        },
    },
}

# Tipos da central de Recrutamento que devem receber a Ficha de Recrutamento
# automática 10s depois de abrir o ticket. "Mudança de Nick" usa a mesma central
# (mesma staff, mesmo painel) mas NÃO é uma candidatura, então fica de fora daqui.
TIPOS_QUE_RECEBEM_FICHA_RECRUTAMENTO = {"recrutamento", "recrutamento2"}

# Tipos da central de Recrutamento que recebem a Ficha de Parceria automática
# 10s depois de abrir o ticket.
TIPOS_QUE_RECEBEM_FICHA_PARCERIA = {"parceria"}

# Tipos da central de Recrutamento que recebem a Ficha de Convidados automática
# 10s depois de abrir o ticket.
TIPOS_QUE_RECEBEM_FICHA_CONVIDADOS = {"convidados"}


# ══════════════════════════════════════════════════════════════════
#  🗄️  PERSISTÊNCIA SIMPLES EM JSON
# ══════════════════════════════════════════════════════════════════

def _load(path: str, default):
    if not os.path.exists(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except (json.JSONDecodeError, OSError):
        return default


def _save(path: str, data) -> None:
    # Escrita atômica: grava num arquivo temporário e troca no final. Assim, se o bot cair
    # no meio do salvamento, o arquivo antigo continua íntegro (nada de JSON cortado/zerado).
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def get_config(guild_id: int) -> dict:
    cfg = _load(CONFIG_FILE, {})
    return cfg.get(str(guild_id), {})


def set_config_value(guild_id: int, key: str, value) -> None:
    cfg = _load(CONFIG_FILE, {})
    gid = str(guild_id)
    cfg.setdefault(gid, {})
    cfg[gid][key] = value
    _save(CONFIG_FILE, cfg)


# ══════════════════════════════════════════════════════════════════
#  💌  CONVITES — contagem persistente (fica no /data, não zera ao reiniciar)
# ══════════════════════════════════════════════════════════════════

def _convites_dados(guild_id: int) -> dict:
    todos = _load(CONVITES_FILE, {})
    d = todos.get(str(guild_id), {})
    d.setdefault("contagem", {})   # inviter_id -> total de convites
    d.setdefault("membros", {})    # member_id  -> {"inviter": id, "code": "abc"}
    return d


def _convites_salvar(guild_id: int, dados: dict) -> None:
    todos = _load(CONVITES_FILE, {})
    todos[str(guild_id)] = dados
    _save(CONVITES_FILE, todos)


def registrar_convite(guild_id: int, member_id: int, inviter_id: int, code: str) -> int:
    """Salva no /data quem convidou quem e devolve o total atual do convidador.
    Se o mesmo membro sair e voltar pelo convite da mesma pessoa, não conta duas vezes."""
    dados = _convites_dados(guild_id)
    anterior = dados["membros"].get(str(member_id))
    if not (anterior and anterior.get("inviter") == inviter_id):
        dados["contagem"][str(inviter_id)] = dados["contagem"].get(str(inviter_id), 0) + 1
    dados["membros"][str(member_id)] = {"inviter": inviter_id, "code": code}
    _convites_salvar(guild_id, dados)
    return dados["contagem"].get(str(inviter_id), 0)


# ══════════════════════════════════════════════════════════════════
#  🎫  CENTRAIS CUSTOM — permite criar novas centrais de ticket
#      (além de Suporte/Recrutamento) sem editar o código.
# ══════════════════════════════════════════════════════════════════

def _centrais_custom(guild_id: int) -> dict:
    todos = _load(CENTRAIS_CUSTOM_FILE, {})
    return todos.get(str(guild_id), {})


def _centrais_custom_salvar(guild_id: int, dados: dict) -> None:
    todos = _load(CENTRAIS_CUSTOM_FILE, {})
    todos[str(guild_id)] = dados
    _save(CENTRAIS_CUSTOM_FILE, todos)


def get_todas_centrais(guild_id: int) -> dict:
    """Centrais fixas (suporte/recrutamento) + as customizadas criadas nesse servidor."""
    todas = dict(TICKET_CENTRAIS)
    todas.update(_centrais_custom(guild_id))
    return todas


def get_central(guild_id: int, central_key: str):
    return get_todas_centrais(guild_id).get(central_key)


def resolver_central_para_view(central_key: str):
    """Usada só na hora de registrar as Views persistentes (antes/sem saber a guild
    certa). Procura primeiro nas centrais fixas, depois em qualquer servidor que
    já tenha uma central custom com essa chave."""
    if central_key in TICKET_CENTRAIS:
        return TICKET_CENTRAIS[central_key]
    todos_customs = _load(CENTRAIS_CUSTOM_FILE, {})
    for centrais_da_guild in todos_customs.values():
        if central_key in centrais_da_guild:
            return centrais_da_guild[central_key]
    return None


def todas_chaves_centrais_existentes() -> set:
    chaves = set(TICKET_CENTRAIS.keys())
    todos_customs = _load(CENTRAIS_CUSTOM_FILE, {})
    for centrais_da_guild in todos_customs.values():
        chaves.update(centrais_da_guild.keys())
    return chaves


# ══════════════════════════════════════════════════════════════════
#  🤖  SETUP DO BOT
# ══════════════════════════════════════════════════════════════════

intents = discord.Intents.default()
intents.message_content = True
intents.members         = True
intents.guilds          = True
intents.voice_states    = True
intents.invites         = True

bot = commands.Bot(command_prefix=PREFIXOS, intents=intents, help_command=None)

# ══════════════════════════════════════════════════════════════════
#  🎨  PALETA DE CORES DO MONSTRÃO
# ══════════════════════════════════════════════════════════════════

COR_VERDE   = 0x1B5E20   # verde escamado
COR_ROXO    = 0x4B0082   # roxo sombrio
COR_LARANJA = 0xFF6600   # fogo / energia
COR_OK      = 0x00E676
COR_ERRO    = 0xFF5252
COR_DOURADO = 0xFFD700
COR_AZUL    = 0x5865F2


def embed_ok(titulo: str, desc: str) -> discord.Embed:
    e = discord.Embed(title=titulo, description=desc, color=COR_OK, timestamp=datetime.now(timezone.utc))
    e.set_footer(text="👹 Monstrão • CSI")
    return e


def embed_erro(desc: str) -> discord.Embed:
    e = discord.Embed(title="❌ Ihh, deu ruim!!", description=desc, color=COR_ERRO, timestamp=datetime.now(timezone.utc))
    e.set_footer(text="👹 Monstrão • CSI")
    return e


def embed_info(titulo: str, desc: str, cor: int = COR_ROXO) -> discord.Embed:
    e = discord.Embed(title=titulo, description=desc, color=cor, timestamp=datetime.now(timezone.utc))
    e.set_footer(text="👹 Monstrão • CSI")
    return e


# ══════════════════════════════════════════════════════════════════
#  🎙️  VOICEMASTER — CALLS TEMPORÁRIAS
# ══════════════════════════════════════════════════════════════════

_VM_MSGS = {
    "sem_call":          "eae, {user}!! você ainda não tem call ativa!! entra em **🔜 cria sua call, guerreiro(a)** que eu arrumo uma pra você na hora!! 💪🔥",
    "renomeada":         "prontinho, guerreiro(a)!! sua call agora é **{nome}**!! ficou brabo!! 🔥👹",
    "limite_set":        "fechado!! sua call agora aceita até **{limite}** guerreiro(s)!! 🎯💪",
    "limite_removido":   "removido!! agora a call é sem limite, pode chamar a galera toda!! 🥳👹",
    "trancada":          "call trancada na porrada!! só entra quem você deixar!! 🔒💪",
    "destrancada":       "call destrancada!! geral pode entrar agora!! 🔓👹",
    "invisivel":         "call escondida!! ninguém vai nem saber que ela existe!! 👻🔥",
    "visivel":           "call visível de novo pra todo mundo!! 👁️👹",
    "usuario_kickado":   "valeu e até mais, **{user}**!! o dono pediu pra você sair da call!! 👋🔥",
    "usuario_banido":    "**{user}** tomou ban da call!! não entra mais não!! 🚫👹",
    "usuario_permitido": "**{user}** tá liberado(a) pra entrar na call!! bem-vindo(a), guerreiro(a)!! 💪🔥",
    "dono_transferido":  "combinado!! agora **{user}** é o(a) novo(a) dono(a) dessa call!! 👑👹",
    "dono_reivindicado": "você assumiu o comando da call!! agora é sua, guerreiro(a)!! 👑🔥",
    "bitrate_set":       "áudio ajustado pra **{bitrate}kbps**!! ficou som de monstro!! 🎧👹",
    "permanente":        "sua call agora é **permanente**!! não some nem vazia!! 💎🔥",
    "temporaria":        "sua call voltou a ser **temporária**!! some quando esvaziar!! 🕐👹",
    "nao_na_call":       "você precisa tá dentro de uma call pra usar isso, {user}!! 🥲💪",
    "user_nao_na_call":  "esse usuário não tá na sua call não!! 🤔👹",
    "ja_dono":           "você já é o dono dessa call, mermão!! 😤🔥",
    "dono_ainda_na_call":"o dono ainda tá na call!! só dá pra assumir quando ele sair!! 🥲👹",
    "setup_existe":      "já tem um lobby do Monstrão configurado aqui!! usa `m!vm reset` pra recriar!! 🤔🔥",
    "nao_gerenciada":    "essa call não é gerenciada pelo Monstrão não!! 🤔👹",
    "nao_achou_user":    "não achei esse usuário no servidor!! confere o nome aí!! 🤔🔥",
}


def _vm_msg(key: str, **kwargs) -> str:
    m = _VM_MSGS.get(key, "algo quebrou aqui... até os monstros erram!! 🥲👹")
    return m.format(**kwargs)


# ── Modais ────────────────────────────────────────

class VMModalRenomear(discord.ui.Modal, title="✏️ Renomear Sua Call"):
    nome = discord.ui.TextInput(
        label="Novo nome da call",
        placeholder="Ex: 🔥 Call dos Guerreiros",
        min_length=1, max_length=100, required=True
    )

    def __init__(self, cog, channel):
        super().__init__()
        self.cog = cog
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        try:
            await self.channel.edit(name=self.nome.value)
            await interaction.response.send_message(
                embed=embed_ok("✏️ Renomeada!!", _vm_msg("renomeada", nome=self.nome.value)), ephemeral=True
            )
        except discord.Forbidden:
            await interaction.response.send_message(embed=embed_erro("sem permissão pra renomear a call!! 😢"), ephemeral=True)


class VMModalLimite(discord.ui.Modal, title="👥 Limite de Usuários"):
    limite = discord.ui.TextInput(
        label="Limite (0 = sem limite, máx 99)",
        placeholder="Ex: 5", min_length=1, max_length=2, required=True
    )

    def __init__(self, cog, channel):
        super().__init__()
        self.cog = cog
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        try:
            n = int(self.limite.value)
            if n < 0 or n > 99:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(embed=embed_erro("coloca um número entre 0 e 99!! 🥲"), ephemeral=True)
            return
        try:
            await self.channel.edit(user_limit=n)
            txt = _vm_msg("limite_removido") if n == 0 else _vm_msg("limite_set", limite=n)
            titulo = "👥 Limite Removido!!" if n == 0 else "👥 Limite Definido!!"
            await interaction.response.send_message(embed=embed_ok(titulo, txt), ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message(embed=embed_erro("sem permissão pra mudar o limite!! 😢"), ephemeral=True)


class VMModalBitrate(discord.ui.Modal, title="🎙️ Qualidade de Áudio"):
    bitrate = discord.ui.TextInput(
        label="Bitrate em kbps (8–384)",
        placeholder="Ex: 64, 96, 128", min_length=1, max_length=3, required=True
    )

    def __init__(self, cog, channel):
        super().__init__()
        self.cog = cog
        self.channel = channel

    async def on_submit(self, interaction: discord.Interaction):
        try:
            n = int(self.bitrate.value)
            if n < 8 or n > 384:
                raise ValueError
        except ValueError:
            await interaction.response.send_message(embed=embed_erro("bitrate tem que ser entre 8 e 384 kbps!! 🥲"), ephemeral=True)
            return
        try:
            await self.channel.edit(bitrate=n * 1000)
            await interaction.response.send_message(embed=embed_ok("🎙️ Áudio Atualizado!!", _vm_msg("bitrate_set", bitrate=n)), ephemeral=True)
        except discord.Forbidden:
            await interaction.response.send_message(embed=embed_erro("sem permissão pra mudar o bitrate!! 😢"), ephemeral=True)


class VMModalUsuario(discord.ui.Modal):
    """Modal genérico pra ações que pedem nome/menção de usuário (kick, ban, permitir, transferir)."""
    user_input = discord.ui.TextInput(
        label="Nome do usuário",
        placeholder="Ex: guerreiro123", min_length=1, max_length=50, required=True
    )

    def __init__(self, cog, channel, guild, acao: str, titulo: str):
        super().__init__(title=titulo)
        self.cog = cog
        self.channel = channel
        self.guild = guild
        self.acao = acao

    def _find_member(self, pool):
        alvo_nome = self.user_input.value.strip().lstrip("@").lower()
        return discord.utils.find(
            lambda m: m.name.lower() == alvo_nome or m.display_name.lower() == alvo_nome, pool
        )

    async def on_submit(self, interaction: discord.Interaction):
        info = self.cog.vm_channels.get(self.channel.id)
        if info is None:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("nao_gerenciada")), ephemeral=True)
            return

        if self.acao == "kick":
            alvo = self._find_member(self.channel.members)
            if not alvo:
                await interaction.response.send_message(embed=embed_erro(_vm_msg("user_nao_na_call")), ephemeral=True)
                return
            try:
                await alvo.move_to(None, reason="Kickado da call pelo dono — Monstrão VoiceMaster")
                await interaction.response.send_message(embed=embed_ok("👋 Kickado!!", _vm_msg("usuario_kickado", user=alvo.display_name)), ephemeral=True)
            except discord.Forbidden:
                await interaction.response.send_message(embed=embed_erro("não consegui mover esse usuário!! sem permissão!! 😢"), ephemeral=True)

        elif self.acao in ("ban", "permitir"):
            alvo = self._find_member(self.guild.members)
            if not alvo:
                await interaction.response.send_message(embed=embed_erro(_vm_msg("nao_achou_user")), ephemeral=True)
                return
            ow = self.channel.overwrites_for(alvo)
            if self.acao == "ban":
                ow.connect = False
                await self.channel.set_permissions(alvo, overwrite=ow)
                if alvo in self.channel.members:
                    try:
                        await alvo.move_to(None)
                    except Exception:
                        pass
                info.setdefault("banned", [])
                if alvo.id not in info["banned"]:
                    info["banned"].append(alvo.id)
                await interaction.response.send_message(embed=embed_ok("🚫 Banido!!", _vm_msg("usuario_banido", user=alvo.display_name)), ephemeral=True)
            else:
                ow.connect = True
                ow.view_channel = True
                await self.channel.set_permissions(alvo, overwrite=ow)
                if alvo.id in info.get("banned", []):
                    info["banned"].remove(alvo.id)
                await interaction.response.send_message(embed=embed_ok("✅ Permitido!!", _vm_msg("usuario_permitido", user=alvo.display_name)), ephemeral=True)

        elif self.acao == "transferir":
            alvo = self._find_member(self.channel.members)
            if not alvo:
                await interaction.response.send_message(embed=embed_erro(_vm_msg("user_nao_na_call")), ephemeral=True)
                return
            info["owner"] = alvo.id
            await interaction.response.send_message(embed=embed_ok("👑 Transferido!!", _vm_msg("dono_transferido", user=alvo.display_name)), ephemeral=True)


# ── Painel de Controle da Call ─────────────────────

class VMPainelView(discord.ui.View):
    """Painel persistente de controle da call do Monstrão."""

    def __init__(self, cog: "VoiceMasterCog"):
        super().__init__(timeout=None)
        self.cog = cog

    async def _checar_dono(self, interaction: discord.Interaction):
        user = interaction.user
        if not user.voice or not user.voice.channel:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("nao_na_call", user=user.mention)), ephemeral=True)
            return None
        ch = user.voice.channel
        info = self.cog.vm_channels.get(ch.id)
        if not info:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("nao_gerenciada")), ephemeral=True)
            return None
        if info["owner"] != user.id:
            await interaction.response.send_message(embed=embed_erro("só o dono da call pode usar isso!! 👑"), ephemeral=True)
            return None
        return ch

    # Linha 0
    @discord.ui.button(label="Renomear", emoji="✏️", style=discord.ButtonStyle.blurple, custom_id="monstrao_vm_renomear", row=0)
    async def btn_renomear(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalRenomear(self.cog, ch))

    @discord.ui.button(label="Limite", emoji="👥", style=discord.ButtonStyle.blurple, custom_id="monstrao_vm_limite", row=0)
    async def btn_limite(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalLimite(self.cog, ch))

    @discord.ui.button(label="Áudio", emoji="🎙️", style=discord.ButtonStyle.blurple, custom_id="monstrao_vm_bitrate", row=0)
    async def btn_bitrate(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalBitrate(self.cog, ch))

    @discord.ui.button(label="Transferir", emoji="👑", style=discord.ButtonStyle.blurple, custom_id="monstrao_vm_transferir", row=0)
    async def btn_transferir(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalUsuario(self.cog, ch, interaction.guild, "transferir", "👑 Transferir Dono"))

    # Linha 1
    @discord.ui.button(label="Trancar", emoji="🔒", style=discord.ButtonStyle.gray, custom_id="monstrao_vm_trancar", row=1)
    async def btn_trancar(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if not ch:
            return
        ow = ch.overwrites_for(interaction.guild.default_role)
        ow.connect = False
        await ch.set_permissions(interaction.guild.default_role, overwrite=ow)
        await interaction.response.send_message(embed=embed_ok("🔒 Trancada!!", _vm_msg("trancada")), ephemeral=True)

    @discord.ui.button(label="Destrancar", emoji="🔓", style=discord.ButtonStyle.gray, custom_id="monstrao_vm_destrancar", row=1)
    async def btn_destrancar(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if not ch:
            return
        ow = ch.overwrites_for(interaction.guild.default_role)
        ow.connect = None
        await ch.set_permissions(interaction.guild.default_role, overwrite=ow)
        await interaction.response.send_message(embed=embed_ok("🔓 Destrancada!!", _vm_msg("destrancada")), ephemeral=True)

    @discord.ui.button(label="Ocultar", emoji="👻", style=discord.ButtonStyle.gray, custom_id="monstrao_vm_ocultar", row=1)
    async def btn_ocultar(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if not ch:
            return
        ow = ch.overwrites_for(interaction.guild.default_role)
        ow.view_channel = False
        await ch.set_permissions(interaction.guild.default_role, overwrite=ow)
        await interaction.response.send_message(embed=embed_ok("👻 Oculta!!", _vm_msg("invisivel")), ephemeral=True)

    @discord.ui.button(label="Mostrar", emoji="👁️", style=discord.ButtonStyle.gray, custom_id="monstrao_vm_mostrar", row=1)
    async def btn_mostrar(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if not ch:
            return
        ow = ch.overwrites_for(interaction.guild.default_role)
        ow.view_channel = None
        await ch.set_permissions(interaction.guild.default_role, overwrite=ow)
        await interaction.response.send_message(embed=embed_ok("👁️ Visível!!", _vm_msg("visivel")), ephemeral=True)

    # Linha 2
    @discord.ui.button(label="Permanente", emoji="💎", style=discord.ButtonStyle.green, custom_id="monstrao_vm_permanente", row=2)
    async def btn_permanente(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if not ch:
            return
        self.cog.vm_channels[ch.id]["permanent"] = True
        await interaction.response.send_message(embed=embed_ok("💎 Permanente!!", _vm_msg("permanente")), ephemeral=True)

    @discord.ui.button(label="Temporária", emoji="🕐", style=discord.ButtonStyle.green, custom_id="monstrao_vm_temporaria", row=2)
    async def btn_temporaria(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if not ch:
            return
        self.cog.vm_channels[ch.id]["permanent"] = False
        await interaction.response.send_message(embed=embed_ok("🕐 Temporária!!", _vm_msg("temporaria")), ephemeral=True)

    @discord.ui.button(label="Assumir", emoji="👑", style=discord.ButtonStyle.green, custom_id="monstrao_vm_assumir", row=2)
    async def btn_assumir(self, interaction: discord.Interaction, button: discord.ui.Button):
        user = interaction.user
        if not user.voice or not user.voice.channel:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("nao_na_call", user=user.mention)), ephemeral=True)
            return
        ch = user.voice.channel
        info = self.cog.vm_channels.get(ch.id)
        if not info:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("nao_gerenciada")), ephemeral=True)
            return
        if info["owner"] == user.id:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("ja_dono")), ephemeral=True)
            return
        dono_atual = ch.guild.get_member(info["owner"])
        if dono_atual and dono_atual in ch.members:
            await interaction.response.send_message(embed=embed_erro(_vm_msg("dono_ainda_na_call")), ephemeral=True)
            return
        info["owner"] = user.id
        await interaction.response.send_message(embed=embed_ok("👑 Assumido!!", _vm_msg("dono_reivindicado")), ephemeral=True)

    # Linha 3
    @discord.ui.button(label="Kick", emoji="👋", style=discord.ButtonStyle.red, custom_id="monstrao_vm_kick", row=3)
    async def btn_kick(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalUsuario(self.cog, ch, interaction.guild, "kick", "👋 Kickar da Call"))

    @discord.ui.button(label="Banir", emoji="🚫", style=discord.ButtonStyle.red, custom_id="monstrao_vm_banir", row=3)
    async def btn_banir(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalUsuario(self.cog, ch, interaction.guild, "ban", "🚫 Banir da Call"))

    @discord.ui.button(label="Permitir", emoji="✅", style=discord.ButtonStyle.red, custom_id="monstrao_vm_permitir", row=3)
    async def btn_permitir(self, interaction: discord.Interaction, button: discord.ui.Button):
        ch = await self._checar_dono(interaction)
        if ch:
            await interaction.response.send_modal(VMModalUsuario(self.cog, ch, interaction.guild, "permitir", "✅ Permitir na Call"))


class VoiceMasterCog(commands.Cog, name="MonstraoVoiceMaster"):
    """👹 Sistema de calls temporárias do Monstrão."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.vm_channels: dict[int, dict] = {}   # channel_id -> {owner, permanent, banned}

    def _lobby_id(self, guild_id: int):
        return get_config(guild_id).get("vm_lobby_id")

    def _painel_channel_id(self, guild_id: int):
        return get_config(guild_id).get("vm_painel_channel_id")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        guild = member.guild
        lobby_id = self._lobby_id(guild.id)

        # ── Entrou no lobby → cria call nova ──
        if lobby_id and after.channel and after.channel.id == lobby_id:
            categoria = after.channel.category
            try:
                novo = await guild.create_voice_channel(
                    name=f"🔥 Call de {member.display_name}",
                    category=categoria,
                    user_limit=VM_DEFAULT_LIMIT,
                    reason="Monstrão VoiceMaster: nova call"
                )
                await member.move_to(novo)
            except discord.Forbidden:
                return

            self.vm_channels[novo.id] = {"owner": member.id, "permanent": False, "banned": []}

            embed_painel = embed_info(
                "🔥 Sua Call Tá Pronta!!",
                f"e aí, {member.mention}!! essa call é sua!! use os botões abaixo pra comandar ela!! 💪👹",
            )
            painel_view = VMPainelView(self)
            painel_enviado = False

            painel_id = self._painel_channel_id(guild.id)
            if painel_id:
                canal_cfg = guild.get_channel(painel_id)
                if canal_cfg:
                    try:
                        await canal_cfg.send(embed=embed_painel, view=painel_view)
                        painel_enviado = True
                    except Exception:
                        pass

            if not painel_enviado and categoria:
                me = guild.me
                for tc in categoria.text_channels:
                    perms = tc.permissions_for(me)
                    if perms.send_messages and perms.embed_links and perms.view_channel:
                        try:
                            await tc.send(embed=embed_painel, view=painel_view)
                            painel_enviado = True
                        except Exception:
                            pass
                        break

            if not painel_enviado:
                try:
                    await member.send(embed=embed_painel, view=painel_view)
                except Exception:
                    pass

        # ── Saiu de call gerenciada e ficou vazia → deleta ──
        if before.channel and before.channel.id in self.vm_channels:
            ch = before.channel
            info = self.vm_channels[ch.id]
            if not ch.members and not info.get("permanent"):
                await asyncio.sleep(VM_EMPTY_DELAY)
                ch2 = guild.get_channel(ch.id)
                if ch2 and not ch2.members:
                    try:
                        await ch2.delete(reason="Monstrão VoiceMaster: call vazia")
                    except Exception:
                        pass
                    self.vm_channels.pop(ch.id, None)

    @commands.group(name="vm", aliases=["voicemaster", "call"], invoke_without_command=True)
    @commands.has_permissions(manage_channels=True)
    async def vm_group(self, ctx: commands.Context):
        embed = embed_info(
            "👹 Monstrão VoiceMaster",
            "`m!vm setup` — configurar lobby (no canal de voz atual ou por categoria)\n"
            "`m!vm reset` — recriar lobby\n"
            "`m!vm setpainel #canal` — canal fixo do painel\n"
            "`m!vm info` — status do sistema"
        )
        await ctx.send(embed=embed)

    @vm_group.command(name="setup")
    @commands.has_permissions(manage_channels=True)
    async def vm_setup(self, ctx: commands.Context, categoria: discord.CategoryChannel = None):
        guild = ctx.guild
        lobby_id = self._lobby_id(guild.id)
        if lobby_id and guild.get_channel(lobby_id):
            await ctx.send(embed=embed_info("🤔 Já existe!!", _vm_msg("setup_existe")))
            return
        try:
            lobby = await guild.create_voice_channel(name=VM_LOBBY_NAME, category=categoria, reason="Monstrão VoiceMaster Setup")
            set_config_value(guild.id, "vm_lobby_id", lobby.id)
            await ctx.send(embed=embed_ok(
                "🎉 VoiceMaster Configurado!!",
                f"lobby criado: {lobby.mention}\n\nentra em **{VM_LOBBY_NAME}** pra ganhar sua própria call!! 🔥👹"
            ))
        except discord.Forbidden:
            await ctx.send(embed=embed_erro("não tenho permissão pra criar canais de voz!! 😢"))

    @vm_group.command(name="reset")
    @commands.has_permissions(manage_channels=True)
    async def vm_reset(self, ctx: commands.Context, categoria: discord.CategoryChannel = None):
        guild = ctx.guild
        lobby_id = self._lobby_id(guild.id)
        if lobby_id:
            old_ch = guild.get_channel(lobby_id)
            if old_ch:
                try:
                    await old_ch.delete(reason="Monstrão VoiceMaster Reset")
                except Exception:
                    pass
        try:
            lobby = await guild.create_voice_channel(name=VM_LOBBY_NAME, category=categoria, reason="Monstrão VoiceMaster Reset")
            set_config_value(guild.id, "vm_lobby_id", lobby.id)
            await ctx.send(embed=embed_ok("✅ VoiceMaster Recriado!!", f"novo lobby: {lobby.mention} 👹🔥"))
        except discord.Forbidden:
            await ctx.send(embed=embed_erro("não tenho permissão pra criar canais!! 😢"))

    @vm_group.command(name="setpainel")
    @commands.has_permissions(manage_channels=True)
    async def vm_setpainel(self, ctx: commands.Context, canal: discord.TextChannel = None):
        set_config_value(ctx.guild.id, "vm_painel_channel_id", canal.id if canal else None)
        if canal:
            await ctx.send(embed=embed_ok("✅ Canal do Painel Definido!!", f"painel vai aparecer sempre em {canal.mention}!! 👹"))
        else:
            await ctx.send(embed=embed_ok("✅ Canal do Painel Resetado!!", "vou escolher automaticamente o primeiro canal disponível!! 👹"))

    @vm_group.command(name="info")
    @commands.has_permissions(manage_channels=True)
    async def vm_info(self, ctx: commands.Context):
        guild = ctx.guild
        lobby_id = self._lobby_id(guild.id)
        painel_id = self._painel_channel_id(guild.id)
        lobby = guild.get_channel(lobby_id) if lobby_id else None
        painel_ch = guild.get_channel(painel_id) if painel_id else None
        embed = embed_info("📊 Monstrão VoiceMaster — Info", "")
        embed.add_field(name="🎙️ Lobby", value=lobby.mention if lobby else "❌ Não configurado", inline=True)
        embed.add_field(name="📞 Calls Ativas", value=f"`{len(self.vm_channels)}`", inline=True)
        embed.add_field(name="⚙️ Delay Exclusão", value=f"`{VM_EMPTY_DELAY}s`", inline=True)
        embed.add_field(name="💬 Canal do Painel", value=painel_ch.mention if painel_ch else "`auto`", inline=True)
        await ctx.send(embed=embed)


# ══════════════════════════════════════════════════════════════════
#  ⚙️  CONFIG — CANAIS DO SERVIDOR
# ══════════════════════════════════════════════════════════════════

class ConfigCog(commands.Cog, name="MonstraoConfig"):
    """👹 Comandos pra configurar os canais que o Monstrão usa."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    @commands.command(name="setlogvoz")
    @commands.has_permissions(manage_guild=True)
    async def set_log_voz(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "log_call_id", canal.id)
        await ctx.send(embed=embed_ok("✅ Log de Voz Definido!!", f"vou logar entradas/saídas de call em {canal.mention}!! 👹"))

    @commands.command(name="setlogchat")
    @commands.has_permissions(manage_guild=True)
    async def set_log_chat(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "log_chat_id", canal.id)
        await ctx.send(embed=embed_ok("✅ Log de Chat Definido!!", f"vou logar msgs editadas/apagadas em {canal.mention}!! 👹"))

    @commands.command(name="setwelcome")
    @commands.has_permissions(manage_guild=True)
    async def set_welcome(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "welcome_channel_id", canal.id)
        await ctx.send(embed=embed_ok("✅ Boas-Vindas Definidas!!", f"vou dar as boas-vindas em {canal.mention}!! 👹🔥"))

    @commands.command(name="setconvites")
    @commands.has_permissions(manage_guild=True)
    async def set_convites(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "invite_log_id", canal.id)
        await ctx.send(embed=embed_ok("✅ Log de Convites Definido!!", f"vou registrar quem convidou quem em {canal.mention}!! 👹"))

    @commands.command(name="setaniversario")
    @commands.has_permissions(manage_guild=True)
    async def set_aniversario(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "birthday_channel_id", canal.id)
        await ctx.send(embed=embed_ok(
            "✅ Canal de Aniversários Definido!!",
            f"manda a data assim em {canal.mention}: `15/03` que eu registro!! 🎂👹"
        ))

    @commands.command(name="setparceria")
    @commands.has_permissions(manage_guild=True)
    async def set_parceria(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "parceria_channel_id", canal.id)
        await ctx.send(embed=embed_ok(
            "✅ Canal de Parcerias Definido!!",
            f"toda vez que alguém ganhar o cargo de parceria eu vou comemorar em {canal.mention}!! 🤝👹"
        ))

    @commands.command(name="configinfo")
    @commands.has_permissions(manage_guild=True)
    async def config_info(self, ctx: commands.Context):
        cfg = get_config(ctx.guild.id)

        def fmt(key, default_id: int = None):
            cid = cfg.get(key) or default_id
            ch = ctx.guild.get_channel(cid) if cid else None
            if ch:
                return f"{ch.mention}" + (" `(padrão)`" if not cfg.get(key) and default_id else "")
            return "❌ não configurado"

        embed = embed_info("⚙️ Config Atual do Monstrão", "")
        embed.add_field(name="📞 Log de Voz", value=fmt("log_call_id"), inline=True)
        embed.add_field(name="📝 Log de Chat", value=fmt("log_chat_id"), inline=True)
        embed.add_field(name="👋 Boas-Vindas", value=fmt("welcome_channel_id", DEFAULT_WELCOME_CHANNEL_ID), inline=True)
        embed.add_field(name="💌 Convites", value=fmt("invite_log_id", DEFAULT_INVITE_LOG_CHANNEL_ID), inline=True)
        embed.add_field(name="🎂 Aniversários", value=fmt("birthday_channel_id"), inline=True)
        embed.add_field(name="🤝 Parcerias", value=fmt("parceria_channel_id"), inline=True)
        embed.add_field(name="🎙️ Lobby VM", value=fmt("vm_lobby_id"), inline=True)
        embed.add_field(name="🎫 Log de Tickets", value=fmt("ticket_log_channel_id", DEFAULT_TICKET_LOG_CHANNEL_ID), inline=True)
        embed.add_field(name="🏆 Ranking de Call", value=fmt("ranking_call_channel_id", DEFAULT_RANKING_CALL_CHANNEL_ID), inline=True)
        await ctx.send(embed=embed)


# ══════════════════════════════════════════════════════════════════
#  🏆  RANKING DE TEMPO EM CALL
# ══════════════════════════════════════════════════════════════════

def _fmt_tempo_call(segundos: float) -> str:
    """Formata segundos como '12h 05min' (ou '5min 30s' pra tempos curtos)."""
    segundos = max(0, int(segundos))
    h, resto = divmod(segundos, 3600)
    m, s = divmod(resto, 60)
    if h:
        return f"{h}h {m:02d}min"
    if m:
        return f"{m}min {s:02d}s"
    return f"{s}s"


class CallRankingCog(commands.Cog, name="MonstraoCallRanking"):
    """👹 Conta o tempo que cada membro passa em call e monta o ranking."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # (guild_id, user_id) -> timestamp (epoch) de quando começamos a contar o tempo atual
        self.entrada: dict[tuple[int, int], float] = {}
        self._seeded = False
        self._canais_invalidos: set = set()   # (guild_id, channel_id) que não deu pra acessar
        self._lock_ranking = asyncio.Lock()
        self.salvar_tempo_periodico.start()

    def cog_unload(self):
        self.salvar_tempo_periodico.cancel()
        # ao desligar o bot, grava o que estava em andamento (não perde nem o último minuto)
        try:
            self._flush_sessoes()
        except Exception as ex:
            print(f"[ranking call] falha ao salvar no desligamento: {ex!r}")

    @staticmethod
    def _agora() -> float:
        return datetime.now(timezone.utc).timestamp()

    # ── Contagem ──────────────────────────────────

    def _semear_quem_ja_esta_em_call(self):
        """Quando o bot liga, começa a contar quem já estava em call."""
        agora = self._agora()
        for guild in self.bot.guilds:
            for vc in guild.voice_channels:
                for m in vc.members:
                    if not m.bot:
                        self.entrada.setdefault((guild.id, m.id), agora)

    @commands.Cog.listener()
    async def on_ready(self):
        if self._seeded:
            return
        self._seeded = True
        self._semear_quem_ja_esta_em_call()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if member.bot:
            return
        chave = (member.guild.id, member.id)
        agora = self._agora()

        # entrou em call (estava fora de qualquer call)
        if after.channel and not before.channel:
            self.entrada[chave] = agora

        # saiu de call -> fecha a sessão e soma no total
        elif before.channel and not after.channel:
            inicio = self.entrada.pop(chave, None)
            if inicio is not None:
                todos = _load(VOZ_TEMPO_FILE, {})
                g = todos.setdefault(str(member.guild.id), {})
                g[str(member.id)] = g.get(str(member.id), 0) + max(0, agora - inicio)
                _save(VOZ_TEMPO_FILE, todos)

        # trocou de call (continua contando, nada a fazer) — mas garante que existe sessão
        elif before.channel and after.channel:
            self.entrada.setdefault(chave, agora)

    def _flush_sessoes(self):
        """Soma no /data o tempo acumulado de quem está em call agora e reinicia
        a contagem da sessão (assim nada é contado duas vezes)."""
        if not self.entrada:
            return
        agora = self._agora()
        todos = _load(VOZ_TEMPO_FILE, {})
        for (gid, uid), inicio in list(self.entrada.items()):
            g = todos.setdefault(str(gid), {})
            g[str(uid)] = g.get(str(uid), 0) + max(0, agora - inicio)
            self.entrada[(gid, uid)] = agora
        _save(VOZ_TEMPO_FILE, todos)

    @tasks.loop(seconds=60)
    async def salvar_tempo_periodico(self):
        """A cada minuto: (1) salva o tempo acumulado de quem ainda está em call
        (se o bot reiniciar, no máximo 1 minuto é perdido) e (2) atualiza o
        ranking fixo no canal."""
        try:
            self._flush_sessoes()
        except Exception as ex:
            print(f"[ranking call] falha ao salvar tempo: {ex!r}")

        for guild in list(self.bot.guilds):
            try:
                await self._atualizar_ranking_fixo(guild)
            except Exception as ex:
                print(f"[ranking call] falha ao atualizar ranking fixo em {guild.id}: {ex!r}")

    @salvar_tempo_periodico.before_loop
    async def before_salvar(self):
        await self.bot.wait_until_ready()
        if not self._seeded:
            self._seeded = True
            self._semear_quem_ja_esta_em_call()

    # ── Ranking ───────────────────────────────────

    def _montar_ranking(self, guild: discord.Guild) -> list:
        """Lista [(user_id, segundos)] em ordem decrescente, já somando o tempo
        da sessão em andamento (de quem está em call agora)."""
        agora = self._agora()
        totais = {int(uid): float(seg) for uid, seg in _load(VOZ_TEMPO_FILE, {}).get(str(guild.id), {}).items()}
        for (gid, uid), inicio in self.entrada.items():
            if gid == guild.id:
                totais[uid] = totais.get(uid, 0) + max(0, agora - inicio)
        ranking = [(uid, seg) for uid, seg in totais.items() if seg >= 1]
        ranking.sort(key=lambda x: -x[1])
        return ranking

    async def _enviar_ranking(self, canal: discord.abc.Messageable, autor: discord.Member, msg_comando: discord.Message = None):
        guild = autor.guild
        ranking = self._montar_ranking(guild)

        if not ranking:
            e = embed_info("🏆 Ranking de Call", "ninguém acumulou tempo em call ainda!! entra numa call aí, guerreiro(a)!! 🎙️👹", cor=COR_DOURADO)
        else:
            medalhas = ["🥇", "🥈", "🥉"]
            linhas = []
            for i, (uid, seg) in enumerate(ranking[:RANKING_CALL_TOP]):
                pos = medalhas[i] if i < 3 else f"**{i + 1}º**"
                em_call = " 🔊" if (guild.id, uid) in self.entrada else ""
                linhas.append(f"{pos} <@{uid}> — `{_fmt_tempo_call(seg)}`{em_call}")

            e = embed_info(
                f"🏆 Ranking de Tempo em Call — {guild.name}",
                "\n".join(linhas),
                cor=COR_DOURADO,
            )

            # posição de quem pediu (se não estiver no top)
            pos_autor = next((i for i, (uid, _s) in enumerate(ranking) if uid == autor.id), None)
            if pos_autor is not None and pos_autor >= RANKING_CALL_TOP:
                e.add_field(
                    name="📍 Sua posição",
                    value=f"{autor.mention} está em **{pos_autor + 1}º** com `{_fmt_tempo_call(ranking[pos_autor][1])}`",
                    inline=False,
                )
            e.add_field(name="ℹ️", value="🔊 = está em call agora • essa mensagem some em 5 minutos!!", inline=False)

        await canal.send(embed=e, delete_after=RANKING_CALL_APAGAR_EM)

        # apaga também a mensagem do comando junto com o ranking (se tiver permissão)
        if msg_comando is not None:
            try:
                await msg_comando.delete(delay=RANKING_CALL_APAGAR_EM)
            except Exception:
                pass

    # ── Ranking FIXO (mensagem ao vivo, editada a cada minuto) ──

    async def _canal_ranking_fixo(self, guild: discord.Guild):
        cid = get_config(guild.id).get("ranking_call_channel_id") or DEFAULT_RANKING_CALL_CHANNEL_ID
        canal = guild.get_channel(cid)
        if canal is None and (guild.id, cid) not in self._canais_invalidos:
            try:
                canal = await guild.fetch_channel(cid)
            except (discord.NotFound, discord.Forbidden):
                # canal não existe nesse servidor (ou sem acesso) -> não tenta de novo todo minuto
                self._canais_invalidos.add((guild.id, cid))
                canal = None
            except Exception:
                canal = None   # falha momentânea de rede: tenta de novo no próximo ciclo
        return canal

    def _embed_ranking_fixo(self, guild: discord.Guild) -> discord.Embed:
        ranking = self._montar_ranking(guild)
        agora = datetime.now(timezone.utc)
        em_call = sum(1 for (gid, _u) in self.entrada if gid == guild.id)

        if not ranking:
            desc = "ninguém acumulou tempo em call ainda!! entra numa call aí, guerreiro(a)!! 🎙️👹"
        else:
            medalhas = ["🥇", "🥈", "🥉"]
            linhas = []
            for i, (uid, seg) in enumerate(ranking[:RANKING_FIXO_TOP]):
                pos = medalhas[i] if i < 3 else f"**{i + 1}º**"
                marca = " 🔊" if (guild.id, uid) in self.entrada else ""
                linhas.append(f"{pos} <@{uid}> — `{_fmt_tempo_call(seg)}`{marca}")
            desc = "\n".join(linhas)

        e = discord.Embed(
            title="🏆 Ranking de Tempo em Call — Ao Vivo",
            description=desc,
            color=COR_DOURADO,
            timestamp=agora,
        )
        e.add_field(name="🔊 Em call agora", value=f"`{em_call}`", inline=True)
        e.add_field(name="👥 No ranking", value=f"`{len(ranking)}`", inline=True)
        e.add_field(name="🔄 Atualizado", value=f"<t:{int(agora.timestamp())}:R>", inline=True)
        e.set_footer(text="👹 Monstrão • atualiza a cada 1 minuto • 🔊 = está em call agora")
        return e

    async def _atualizar_ranking_fixo(self, guild: discord.Guild):
        """Edita a mensagem fixa do ranking (ou cria, se ainda não existir / foi apagada).
        O id da mensagem fica salvo no /data, então depois de reiniciar o bot continua
        editando a MESMA mensagem em vez de mandar outra."""
        async with self._lock_ranking:
            canal = await self._canal_ranking_fixo(guild)
            if not canal:
                return None

            embed = self._embed_ranking_fixo(guild)
            cfg = get_config(guild.id)
            msg_id = cfg.get("ranking_call_message_id")
            msg_canal = cfg.get("ranking_call_message_channel_id")

            if msg_id and msg_canal == canal.id:
                try:
                    await canal.get_partial_message(msg_id).edit(embed=embed)
                    return msg_id
                except discord.NotFound:
                    pass   # alguém apagou a mensagem -> cria uma nova logo abaixo
                except Exception as ex:
                    print(f"[ranking call] não consegui editar o ranking fixo: {ex!r}")
                    return None

            try:
                msg = await canal.send(embed=embed)
            except Exception as ex:
                print(f"[ranking call] não consegui postar o ranking fixo em #{canal}: {ex!r}")
                return None
            set_config_value(guild.id, "ranking_call_message_id", msg.id)
            set_config_value(guild.id, "ranking_call_message_channel_id", canal.id)
            return msg.id

    @commands.command(name="setrankingcall")
    @commands.has_permissions(manage_guild=True)
    async def set_ranking_call(self, ctx: commands.Context, canal: discord.TextChannel):
        """Troca o canal do ranking fixo (apaga o antigo e já posta um novo)."""
        cfg = get_config(ctx.guild.id)
        antigo_msg = cfg.get("ranking_call_message_id")
        antigo_canal = ctx.guild.get_channel(cfg.get("ranking_call_message_channel_id") or 0)
        if antigo_msg and antigo_canal:
            try:
                await antigo_canal.get_partial_message(antigo_msg).delete()
            except Exception:
                pass
        set_config_value(ctx.guild.id, "ranking_call_channel_id", canal.id)
        set_config_value(ctx.guild.id, "ranking_call_message_id", None)
        set_config_value(ctx.guild.id, "ranking_call_message_channel_id", None)
        self._canais_invalidos.discard((ctx.guild.id, canal.id))

        if await self._atualizar_ranking_fixo(ctx.guild):
            await ctx.send(embed=embed_ok("✅ Ranking Fixo Definido!!", f"o ranking ao vivo agora fica em {canal.mention} e atualiza a cada minuto!! 🏆👹"))
        else:
            await ctx.send(embed=embed_erro(f"salvei o canal, mas não consegui postar em {canal.mention}!! confere se eu tenho permissão de ver/mandar mensagem/embed lá 😢"))

    @commands.command(name="vercallmembros", aliases=["rankcall", "rankingcall"])
    @commands.guild_only()
    async def ver_call_membros(self, ctx: commands.Context):
        await self._enviar_ranking(ctx.channel, ctx.author, ctx.message)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        """Também responde ao formato com ponto: .vercallmembros"""
        if message.author.bot or not message.guild:
            return
        partes = message.content.strip().lower().split()
        if partes and partes[0] == ".vercallmembros":
            await self._enviar_ranking(message.channel, message.author, message)


# ══════════════════════════════════════════════════════════════════
#  📋  LOGS — VOZ E TEXTO
# ══════════════════════════════════════════════════════════════════

class LogCog(commands.Cog, name="MonstraoLogs"):
    """👹 Sistema de logs de voz e texto."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _log_call_channel(self, guild: discord.Guild):
        cid = get_config(guild.id).get("log_call_id")
        return guild.get_channel(cid) if cid else None

    def _log_chat_channel(self, guild: discord.Guild):
        cid = get_config(guild.id).get("log_chat_id")
        return guild.get_channel(cid) if cid else None

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        guild = member.guild
        ch = self._log_call_channel(guild)
        if not ch:
            return
        now = datetime.now(timezone.utc)

        if after.channel and not before.channel:
            e = discord.Embed(description=f"🔊 {member.mention} entrou em **{after.channel.name}**", color=COR_OK, timestamp=now)
            e.set_footer(text="👹 Monstrão • Log de Voz")
            await ch.send(embed=e)
        elif before.channel and not after.channel:
            e = discord.Embed(description=f"🔇 {member.mention} saiu de **{before.channel.name}**", color=COR_ERRO, timestamp=now)
            e.set_footer(text="👹 Monstrão • Log de Voz")
            await ch.send(embed=e)
        elif before.channel and after.channel and before.channel.id != after.channel.id:
            e = discord.Embed(description=f"🔀 {member.mention} foi de **{before.channel.name}** pra **{after.channel.name}**", color=COR_DOURADO, timestamp=now)
            e.set_footer(text="👹 Monstrão • Log de Voz")
            await ch.send(embed=e)

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if eh_topico_correio(message.channel):   # correio elegante é privado: não vai pro log
            return
        ch = self._log_chat_channel(message.guild)
        if not ch:
            return
        e = discord.Embed(
            description=f"🗑️ Mensagem de {message.author.mention} apagada em {message.channel.mention}",
            color=COR_ERRO, timestamp=datetime.now(timezone.utc)
        )
        if message.content:
            e.add_field(name="Conteúdo", value=message.content[:1000], inline=False)
        e.set_footer(text="👹 Monstrão • Log de Chat")
        await ch.send(embed=e)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        if before.author.bot or not before.guild or before.content == after.content:
            return
        if eh_topico_correio(before.channel):    # correio elegante é privado: não vai pro log
            return
        ch = self._log_chat_channel(before.guild)
        if not ch:
            return
        e = discord.Embed(
            description=f"✏️ {before.author.mention} editou uma mensagem em {before.channel.mention}",
            color=COR_DOURADO, timestamp=datetime.now(timezone.utc)
        )
        e.add_field(name="Antes", value=before.content[:500] or "*vazio*", inline=False)
        e.add_field(name="Depois", value=after.content[:500] or "*vazio*", inline=False)
        e.set_footer(text="👹 Monstrão • Log de Chat")
        await ch.send(embed=e)


# ══════════════════════════════════════════════════════════════════
#  👋  BOAS-VINDAS E CONVITES
# ══════════════════════════════════════════════════════════════════

class WelcomeCog(commands.Cog, name="MonstraoWelcome"):
    """👹 Recepção de membros novos e rastreamento de convites."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # guild_id -> {code: {"uses": int, "max": int, "inviter": int|None}}
        self.invite_cache: dict[int, dict[str, dict]] = {}
        self._locks: dict[int, asyncio.Lock] = {}

    def _lock(self, guild_id: int) -> asyncio.Lock:
        return self._locks.setdefault(guild_id, asyncio.Lock())

    @staticmethod
    def _snapshot(invites) -> dict:
        return {
            inv.code: {
                "uses": inv.uses or 0,
                "max": inv.max_uses or 0,
                "inviter": inv.inviter.id if inv.inviter else None,
            }
            for inv in invites
        }

    async def _cache_guild_invites(self, guild: discord.Guild):
        try:
            self.invite_cache[guild.id] = self._snapshot(await guild.invites())
        except (discord.Forbidden, discord.HTTPException):
            self.invite_cache[guild.id] = {}

    async def _get_channel(self, guild: discord.Guild, channel_id):
        if not channel_id:
            return None
        ch = guild.get_channel(channel_id)
        if not ch:
            try:
                ch = await guild.fetch_channel(channel_id)
            except Exception:
                ch = None
        return ch

    async def _detectar_convite(self, guild: discord.Guild):
        """Compara os convites de agora com o cache e descobre qual foi usado.
        Devolve {"code", "inviter_id"} ou None se não deu pra descobrir."""
        try:
            atuais = await guild.invites()
        except (discord.Forbidden, discord.HTTPException):
            return None

        antigo = self.invite_cache.get(guild.id)
        novo = self._snapshot(atuais)
        self.invite_cache[guild.id] = novo
        if antigo is None:
            return None

        # 1) convite cujo número de usos subiu
        for code, d in novo.items():
            if d["uses"] > antigo.get(code, {}).get("uses", 0):
                return {"code": code, "inviter_id": d["inviter"]}

        # 2) convite de uso limitado que sumiu (foi usado pela última vez e o Discord apagou)
        for code, d in antigo.items():
            if code not in novo and d["max"] > 0 and d["uses"] + 1 >= d["max"]:
                return {"code": code, "inviter_id": d["inviter"]}

        return None

    async def _resolver_usuario(self, guild: discord.Guild, user_id):
        if not user_id:
            return None
        u = guild.get_member(user_id)
        if u:
            return u
        try:
            return await self.bot.fetch_user(user_id)
        except Exception:
            return None

    @commands.Cog.listener()
    async def on_ready(self):
        for guild in self.bot.guilds:
            await self._cache_guild_invites(guild)

    @commands.Cog.listener()
    async def on_guild_join(self, guild: discord.Guild):
        await self._cache_guild_invites(guild)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite):
        self.invite_cache.setdefault(invite.guild.id, {})[invite.code] = {
            "uses": invite.uses or 0,
            "max": invite.max_uses or 0,
            "inviter": invite.inviter.id if invite.inviter else None,
        }

    @commands.Cog.listener()
    async def on_invite_delete(self, invite: discord.Invite):
        # Espera uns segundos antes de tirar do cache: convites de uso único são apagados
        # pelo Discord logo depois de usados, e o on_member_join ainda precisa enxergar
        # esse convite no cache pra saber que foi ele.
        await asyncio.sleep(10)
        self.invite_cache.get(invite.guild.id, {}).pop(invite.code, None)

    @commands.Cog.listener()
    async def on_member_join(self, member: discord.Member):
        guild = member.guild
        cfg = get_config(guild.id)

        # ── 1) descobre qual convite foi usado e grava no /data ──
        async with self._lock(guild.id):
            usado = await self._detectar_convite(guild)

        inviter = None
        total = 0
        if usado and usado["inviter_id"]:
            inviter = await self._resolver_usuario(guild, usado["inviter_id"])
            total = registrar_convite(guild.id, member.id, usado["inviter_id"], usado["code"])

        # ── 2) boas-vindas (agora dizendo quem convidou) ──
        welcome_id = cfg.get("welcome_channel_id") or DEFAULT_WELCOME_CHANNEL_ID
        ch = await self._get_channel(guild, welcome_id)
        if ch:
            linha_convite = ""
            if inviter:
                linha_convite = (
                    f"\n\npor sinal, quem trouxe você pra cá foi {inviter.mention} 💌 "
                    f"— valeu por trazer gente boa pra família!! 🔥"
                )
            e = discord.Embed(
                title="🦇💚 Ain, chegou gente nova!!",
                description=(
                    f"oiii {member.mention}, seja muito bem-vindo(a) à família CSI!! 🥰🔥\n\n"
                    f"a gente fica super feliz de ter você por aqui!! dá uma olhada nos canais "
                    f"pra se ambientar e, qualquer dúvida, é só chamar a staff!!\n\n"
                    f"ah, e se um dia bater aquela vontade de fazer parte da equipe, tem um "
                    f"ticket de recrutamento em <#{DEFAULT_RECRUTAMENTO_CHANNEL_ID}> 💚🦇"
                    f"{linha_convite}"
                ),
                color=COR_VERDE, timestamp=datetime.now(timezone.utc)
            )
            if member.display_avatar:
                e.set_thumbnail(url=member.display_avatar.url)
            e.set_footer(text=f"👹 Monstrão • agora somos {guild.member_count}")
            try:
                await ch.send(content=member.mention, embed=e)
            except Exception:
                pass

        # ── 3) log de convites (embed no estilo da Lilu) ──
        log_ch = await self._get_channel(guild, cfg.get("invite_log_id") or DEFAULT_INVITE_LOG_CHANNEL_ID)
        if not log_ch:
            return

        if usado and usado["inviter_id"]:
            inviter_mention = inviter.mention if inviter else f"<@{usado['inviter_id']}>"
            inviter_nome = inviter.name if inviter else "desconhecido"

            e = discord.Embed(
                title="💌 Novo Convite Usado!!",
                description=(
                    f"{member.mention} entrou no servidor usando o convite de {inviter_mention}!!\n\n"
                    f"🔗 Código do convite: `{usado['code']}`"
                ),
                color=COR_AZUL, timestamp=datetime.now(timezone.utc)
            )
            e.add_field(name="👤 Quem entrou", value=f"{member.name}\n(`{member.id}`)", inline=True)
            e.add_field(name="💌 Quem convidou", value=f"{inviter_nome}\n(`{usado['inviter_id']}`)", inline=True)
            e.add_field(name="🔗 Código", value=f"`{usado['code']}`", inline=True)
            e.add_field(
                name="🎉 Total de convites",
                value=f"{inviter_mention} já tem **{total}** convite{'s' if total != 1 else ''}!!",
                inline=False,
            )
        else:
            e = discord.Embed(
                title="💌 Novo Membro!!",
                description=f"{member.mention} entrou no servidor, mas não consegui descobrir qual convite foi usado!! 🤔",
                color=COR_AZUL, timestamp=datetime.now(timezone.utc)
            )
            e.add_field(name="👤 Quem entrou", value=f"{member.name}\n(`{member.id}`)", inline=True)

        e.set_thumbnail(url=member.display_avatar.url)
        e.set_footer(text="👹 Monstrão • log de convites")
        try:
            await log_ch.send(embed=e)
        except Exception:
            pass

    # ── comando extra: ver quantos convites alguém tem ──
    @commands.command(name="convites", aliases=["invites"])
    async def convites(self, ctx: commands.Context, membro: discord.Member = None):
        membro = membro or ctx.author
        total = _convites_dados(ctx.guild.id)["contagem"].get(str(membro.id), 0)
        await ctx.send(embed=embed_info(
            "💌 Convites",
            f"{membro.mention} já trouxe **{total}** guerreiro{'s' if total != 1 else ''} pra CSI!! 👹🔥",
            cor=COR_AZUL,
        ))

    @commands.Cog.listener()
    async def on_member_remove(self, member: discord.Member):
        cfg = get_config(member.guild.id)
        welcome_id = cfg.get("welcome_channel_id")
        if not welcome_id:
            return
        ch = member.guild.get_channel(welcome_id)
        if not ch:
            return
        e = discord.Embed(description=f"💨 **{member}** saiu da CSI... vai com Deus, guerreiro(a)!! 👹", color=COR_ROXO, timestamp=datetime.now(timezone.utc))
        e.set_footer(text="👹 Monstrão")
        try:
            await ch.send(embed=e)
        except Exception:
            pass

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member):
        # ── Cargo especial → manda boas-vindas com imagem no canal dedicado ──
        cargos_antes = {r.id for r in before.roles}
        cargos_depois = {r.id for r in after.roles}

        # só dispara quando o cargo é GANHO agora (não tinha antes e tem depois)
        if CARGO_BOAS_VINDAS_ESPECIAL_ID in cargos_depois and CARGO_BOAS_VINDAS_ESPECIAL_ID not in cargos_antes:
            guild = after.guild
            canal = guild.get_channel(CANAL_BOAS_VINDAS_ESPECIAL_ID)
            if not canal:
                try:
                    canal = await guild.fetch_channel(CANAL_BOAS_VINDAS_ESPECIAL_ID)
                except Exception:
                    canal = None

            if canal:
                e = discord.Embed(
                    title="🎉🦇 Ain, olha quem subiu de nível!!",
                    description=(
                        f"parabéns, {after.mention}!! você acabou de conquistar um cargo novo "
                        f"aqui na família CSI!! 💚🔥\n\nque venham muitas outras conquistas, "
                        f"guerreiro(a)!! a gente tá muito feliz com você por aqui!! 👹"
                    ),
                    color=COR_VERDE, timestamp=datetime.now(timezone.utc)
                )
                e.set_image(url=IMAGEM_BOAS_VINDAS_ESPECIAL_URL)
                e.set_footer(text="👹 Monstrão • CSI")
                try:
                    # marca a pessoa + o cargo de recepção pra galera dar as boas-vindas
                    await canal.send(
                        content=(
                            f"{after.mention}\n"
                            f"<@&{CARGO_RECEPCAO_ID}> vem dar as boas-vindas pra {after.mention}!! 🦇💚"
                        ),
                        embed=e,
                        allowed_mentions=discord.AllowedMentions(users=True, roles=True),
                    )
                except Exception:
                    pass

        # ── Cargo de parceria → comemora a nova parceria fechada com a CSI ──
        # (sempre no canal fixo CANAL_PARCERIA_ID, sem depender de m!setparceria)
        if CARGO_PARCERIA_ID in cargos_depois and CARGO_PARCERIA_ID not in cargos_antes:
            guild = after.guild
            canal = guild.get_channel(CANAL_PARCERIA_ID)
            if not canal:
                try:
                    canal = await guild.fetch_channel(CANAL_PARCERIA_ID)
                except Exception:
                    canal = None

            if canal:
                e = discord.Embed(
                    title="🤝🦇 Nova Parceria Fechada!!",
                    description=(
                        f"aeeeee, {after.mention}!! é com o maior orgulho que anunciamos: fechamos "
                        f"parceria com vocês!! 🔥💚\n\n"
                        f"a partir de hoje, CSI e vocês caminham lado a lado — uma força a mais pra "
                        f"gente crescer junto, trocar ideia e fazer a network bombar!! 👹🤝\n\n"
                        f"que essa parceria renda muita coisa boa pros dois lados e dure pra sempre, "
                        f"guerreiro(a)!! seja muito bem-vindo(a) à família CSI!! 🦇💜"
                    ),
                    color=COR_VERDE, timestamp=datetime.now(timezone.utc)
                )
                e.set_image(url=IMAGEM_PARCERIA_URL)
                e.set_footer(text="👹 Monstrão • CSI")
                try:
                    await canal.send(content=after.mention, embed=e)
                except Exception:
                    pass

        # ── Cargo de visitante → dá as boas-vindas própria pra quem virou visitante ──
        # (sempre no canal fixo CANAL_VISITANTE_ID, sem depender de m!setwelcome)
        if CARGO_VISITANTE_ID in cargos_depois and CARGO_VISITANTE_ID not in cargos_antes:
            guild = after.guild
            canal = guild.get_channel(CANAL_VISITANTE_ID)
            if not canal:
                try:
                    canal = await guild.fetch_channel(CANAL_VISITANTE_ID)
                except Exception:
                    canal = None

            if canal:
                e = discord.Embed(
                    title="🎟️🦇 Ain, chegou um(a) visitante!!",
                    description=(
                        f"e aí, {after.mention}!! você virou visitante aqui na família CSI!! 👋🔥\n\n"
                        f"fica à vontade pra dar uma olhada em tudo, bater um papo com a galera e "
                        f"conhecer nosso cantinho!! qualquer dúvida é só chamar a staff!!\n\n"
                        f"e se curtir a vibe e quiser ficar de vez, é só abrir um ticket que a gente "
                        f"te recebe de braços abertos, guerreiro(a)!! 👹💚"
                    ),
                    color=COR_VERDE, timestamp=datetime.now(timezone.utc)
                )
                e.set_image(url=IMAGEM_VISITANTE_URL)
                e.set_footer(text="👹 Monstrão • CSI")
                try:
                    # marca a pessoa + o cargo de recepção pra galera dar as boas-vindas
                    await canal.send(
                        content=(
                            f"{after.mention}\n"
                            f"<@&{CARGO_RECEPCAO_ID}> chegou visitante!! vem dar as boas-vindas pra {after.mention}!! 🎟️🦇"
                        ),
                        embed=e,
                        allowed_mentions=discord.AllowedMentions(users=True, roles=True),
                    )
                except Exception:
                    pass


# ══════════════════════════════════════════════════════════════════
#  💬  DIÁLOGO — MONSTRÃO APRENDE A CONVERSAR
# ══════════════════════════════════════════════════════════════════

class DialogueCog(commands.Cog, name="MonstraoDialogo"):
    """👹 Sistema de aprendizado conversacional."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _dados(self, guild_id: int) -> dict:
        todos = _load(DIALOGO_FILE, {})
        return todos.get(str(guild_id), {})

    def _salvar(self, guild_id: int, dados: dict) -> None:
        todos = _load(DIALOGO_FILE, {})
        todos[str(guild_id)] = dados
        _save(DIALOGO_FILE, todos)

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        if eh_topico_correio(message.channel):   # não responde dentro dos tópicos do correio
            return
        dados = self._dados(message.guild.id)
        if not dados:
            return
        conteudo = message.content.lower()
        for gatilho, respostas in dados.items():
            if re.search(rf"\b{re.escape(gatilho)}\b", conteudo):
                if respostas:
                    await message.channel.send(random.choice(respostas))
                break

    @commands.command(name="ensinar")
    @commands.has_permissions(manage_messages=True)
    async def ensinar(self, ctx: commands.Context, gatilho: str, *, resposta: str):
        dados = self._dados(ctx.guild.id)
        dados.setdefault(gatilho.lower(), [])
        dados[gatilho.lower()].append(resposta)
        self._salvar(ctx.guild.id, dados)
        await ctx.send(embed=embed_ok("🧠 Aprendido!!", f"quando alguém falar **{gatilho}**, posso responder: \"{resposta}\" 👹"))

    @commands.command(name="esquecer")
    @commands.has_permissions(manage_messages=True)
    async def esquecer(self, ctx: commands.Context, gatilho: str):
        dados = self._dados(ctx.guild.id)
        if gatilho.lower() in dados:
            del dados[gatilho.lower()]
            self._salvar(ctx.guild.id, dados)
            await ctx.send(embed=embed_ok("🗑️ Esquecido!!", f"apaguei tudo que eu sabia sobre **{gatilho}** 👹"))
        else:
            await ctx.send(embed=embed_erro("não conheço esse gatilho não!! 🤔"))

    @commands.command(name="gatilhos")
    async def gatilhos(self, ctx: commands.Context):
        dados = self._dados(ctx.guild.id)
        if not dados:
            await ctx.send(embed=embed_info("🧠 Gatilhos", "ainda não aprendi nada nesse servidor!! me ensina com `m!ensinar` 👹"))
            return
        desc = ", ".join(f"`{g}`" for g in dados.keys())
        await ctx.send(embed=embed_info("🧠 O Que Eu Sei", desc))

    @commands.command(name="resposta")
    async def resposta(self, ctx: commands.Context, gatilho: str):
        dados = self._dados(ctx.guild.id)
        respostas = dados.get(gatilho.lower())
        if not respostas:
            await ctx.send(embed=embed_erro("não conheço esse gatilho não!! 🤔"))
            return
        desc = "\n".join(f"• {r}" for r in respostas)
        await ctx.send(embed=embed_info(f"🧠 Respostas pra \"{gatilho}\"", desc))

    @commands.command(name="simular")
    async def simular(self, ctx: commands.Context, *, texto: str):
        dados = self._dados(ctx.guild.id)
        conteudo = texto.lower()
        for gatilho, respostas in dados.items():
            if re.search(rf"\b{re.escape(gatilho)}\b", conteudo) and respostas:
                await ctx.send(random.choice(respostas))
                return
        await ctx.send(embed=embed_info("🤔 Simulação", "eu não responderia nada pra essa frase!!"))


# ══════════════════════════════════════════════════════════════════
#  🎂  ANIVERSÁRIOS
# ══════════════════════════════════════════════════════════════════

class BirthdayCog(commands.Cog, name="MonstraoAniversarios"):
    """👹 Sistema de aniversários da CSI."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._ultimo_anuncio: dict[int, str] = {}   # guild_id -> "DD/MM/AAAA" do último dia anunciado
        self.checar_aniversarios.start()

    def cog_unload(self):
        self.checar_aniversarios.cancel()

    def _dados(self, guild_id: int) -> dict:
        todos = _load(ANIVERSARIO_FILE, {})
        return todos.get(str(guild_id), {})

    def _salvar(self, guild_id: int, dados: dict) -> None:
        todos = _load(ANIVERSARIO_FILE, {})
        todos[str(guild_id)] = dados
        _save(ANIVERSARIO_FILE, todos)

    @staticmethod
    def _valida_data(texto: str):
        texto = texto.strip()
        if not re.fullmatch(r"\d{1,2}/\d{1,2}", texto):
            return None
        try:
            datetime.strptime(f"{texto}/2000", "%d/%m/%Y")
            return texto
        except ValueError:
            return None

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        cfg = get_config(message.guild.id)
        if message.channel.id != cfg.get("birthday_channel_id"):
            return
        data = self._valida_data(message.content)
        if not data:
            return
        dados = self._dados(message.guild.id)
        dados[str(message.author.id)] = data
        self._salvar(message.guild.id, dados)
        try:
            await message.add_reaction("🎂")
        except Exception:
            pass

    @commands.command(name="meuniver")
    async def meuniver(self, ctx: commands.Context, data: str = None):
        dados = self._dados(ctx.guild.id)
        if data is None:
            atual = dados.get(str(ctx.author.id))
            if atual:
                await ctx.send(embed=embed_info("🎂 Seu Aniversário", f"tá registrado como **{atual}**!!"))
            else:
                await ctx.send(embed=embed_info("🎂 Aniversário", "você ainda não registrou!! usa `m!meuniver DD/MM` 👹"))
            return
        valida = self._valida_data(data)
        if not valida:
            await ctx.send(embed=embed_erro("formato inválido!! usa `DD/MM`, tipo `15/03` 🥲"))
            return
        dados[str(ctx.author.id)] = valida
        self._salvar(ctx.guild.id, dados)
        await ctx.send(embed=embed_ok("🎂 Registrado!!", f"seu aniversário é dia **{valida}**!! vou lembrar disso, guerreiro(a)!! 👹"))

    @commands.command(name="proximosniver")
    async def proximosniver(self, ctx: commands.Context):
        dados = self._dados(ctx.guild.id)
        if not dados:
            await ctx.send(embed=embed_info("🎉 Próximos Aniversários", "ninguém registrou aniversário ainda!! 👹"))
            return

        hoje = datetime.now(timezone.utc).date()
        lista = []
        for uid, data_str in dados.items():
            dia, mes = map(int, data_str.split("/"))
            try:
                prox = datetime(hoje.year, mes, dia).date()
            except ValueError:
                continue
            if prox < hoje:
                prox = datetime(hoje.year + 1, mes, dia).date()
            dias = (prox - hoje).days
            lista.append((dias, data_str, uid))
        lista.sort(key=lambda x: x[0])

        desc = "\n".join(
            f"🎂 **{data_str}** — <@{uid}> (`{dias}` dia{'s' if dias != 1 else ''} restante{'s' if dias != 1 else ''})"
            for dias, data_str, uid in lista[:15]
        )
        await ctx.send(embed=embed_info("🎉 Próximos Aniversários", desc or "ninguém encontrado!!", cor=COR_DOURADO))

    @tasks.loop(hours=24)
    async def checar_aniversarios(self):
        hoje = datetime.now(timezone.utc)
        chave_hoje = hoje.strftime("%d/%m/%Y")
        hoje_dm = hoje.strftime("%d/%m")

        for guild in self.bot.guilds:
            if self._ultimo_anuncio.get(guild.id) == chave_hoje:
                continue
            cfg = get_config(guild.id)
            canal_id = cfg.get("birthday_channel_id")
            if not canal_id:
                continue
            canal = guild.get_channel(canal_id)
            if not canal:
                continue
            dados = self._dados(guild.id)
            aniversariantes = [uid for uid, data_str in dados.items() if data_str == hoje_dm]
            if aniversariantes:
                mencoes = ", ".join(f"<@{uid}>" for uid in aniversariantes)
                e = discord.Embed(
                    title="🎉🎂 Parabéns, Guerreiro(a)!!",
                    description=f"hoje é dia de comemorar!! parabéns {mencoes}!! a CSI toda te deseja o melhor!! 👹🔥🎉",
                    color=COR_DOURADO, timestamp=hoje
                )
                e.set_footer(text="👹 Monstrão • Aniversários")
                try:
                    await canal.send(embed=e)
                except Exception:
                    pass
            self._ultimo_anuncio[guild.id] = chave_hoje

    @checar_aniversarios.before_loop
    async def before_checar(self):
        await self.bot.wait_until_ready()


# ══════════════════════════════════════════════════════════════════
#  🎫  TICKETS — CENTRAIS DE SUPORTE E RECRUTAMENTO DA CSI
# ══════════════════════════════════════════════════════════════════

def _tickets_dados(guild_id: int) -> dict:
    todos = _load(TICKETS_FILE, {})
    return todos.get(str(guild_id), {})


def _tickets_salvar(guild_id: int, dados: dict) -> None:
    todos = _load(TICKETS_FILE, {})
    todos[str(guild_id)] = dados
    _save(TICKETS_FILE, todos)


FICHA_RECRUTAMENTO_INTRO = (
    "{mention}, chegou a hora!! preenche a ficha abaixo certinho que, assim que você "
    "terminar, é só aguardar que um staff da CSI vem finalizar seu atendimento com "
    "você!! 👹🔥"
)


FICHA_PARCERIA_INTRO = (
    "{mention}, preenche a ficha de parceria abaixo certinho que, assim que você "
    "terminar, é só aguardar que um staff da CSI vem finalizar o atendimento com "
    "você!! 🤝🔥"
)


FICHA_CONVIDADOS_INTRO = (
    "{mention}, seja muito bem-vindo(a)!! preenche a ficha de convidado abaixo certinho "
    "que, assim que você terminar, é só aguardar que um staff da CSI vem finalizar o "
    "atendimento com você!! 🎟️🔥"
)


# ══════════════════════════════════════════════════════════════════
#  📝  FICHAS AUTOMÁTICAS (com botão "Preencher Ficha" + modal)
# ══════════════════════════════════════════════════════════════════
#
# Cada ficha é descrita por um "layout": uma lista de itens que o bot usa tanto
# pra montar o embed quanto pra montar o formulário (modal).
#   _txt(...)     → linha fixa do embed (título, texto, linha em branco...)
#   _campo(...)   → campo que a pessoa preenche (o valor entra depois do ":")
#   _sim_nao(...) → pergunta Sim/Não (marca o [x] certo no embed)
#   _QUEBRA       → força começar uma nova "parte" do formulário
#
# O Discord só aceita 5 campos por modal, então o formulário é dividido em partes
# de até 5 campos, com um botão "Continuar" entre elas.

_QUEBRA = {"t": "quebra"}


def _txt(texto: str = "") -> dict:
    return {"t": "txt", "texto": texto}


def _campo(key, label, modal=None, bold=True, longo=False, obrigatorio=True,
           max_len=100, placeholder="") -> dict:
    return {
        "t": "campo", "key": key, "label": label,
        "modal": (modal or label)[:45],          # label do modal tem limite de 45 chars
        "bold": bold, "longo": longo, "obr": obrigatorio,
        "max": max_len, "ph": placeholder[:100],
    }


def _sim_nao(key, modal) -> dict:
    return {"t": "simnao", "key": key, "modal": modal[:45]}


FICHA_FOOTER = "🦇 Cuidado Sedutores da Internet"

FICHAS = {
    "recrutamento": {
        "titulo": "Ficha de Recrutamento🦇💚",
        "curto": "Ficha de Recrutamento",
        "layout": [
            _campo("discord", "User do Discord", placeholder="Ex: seunome"),
            _campo("roblox", "User do roblox"),
            _campo("display", "Nome de exibição do roblox"),
            _campo("idade", "Idade", max_len=20, placeholder="Ex: 16"),
            _campo("tempo_roblox", "Quanto tempo joga Roblox", max_len=50, placeholder="Ex: 3 anos"),
            _campo("tempo_discord", "Quanto tempo tem sua conta do discord", max_len=50, placeholder="Ex: 2 anos"),
            _txt(""),
            _campo("clas", "Já Participou de outros clãs? se sim diga quais",
                   modal="Já participou de outros clãs? Quais?", longo=True, max_len=300,
                   placeholder="Se nunca participou, escreve: nenhum"),
            _txt(""),
            _txt("> *Por fim, nossas cores são preto e verde, concorda e aceita mesmo assim, "
                 "e então se tornar um sedutor da Internet??*"),
            _txt(""),
            _sim_nao("concorda", "Concorda e aceita? (Sim ou Não)"),
        ],
    },
    "parceria": {
        "titulo": "Ficha de Parceria 🦇",
        "curto": "Ficha de Parceria",
        "layout": [
            _campo("nome", "Nome do Clã/Comunidade"),
            _campo("tag", "Tag do Clã/Comunidade"),
            _campo("emote", "Emote do Clã/Comunidade"),
            _campo("cor", "Cor principal do Clã/Comunidade"),
            _txt("> **Imagem do Clã/Comunidade:** *(anexar na mensagem)*"),
            _txt(""),
            _txt("# Representantes que irão entrar no servidor"),
            _txt(""),
            _QUEBRA,
            _txt("> **Representante 1:**"),
            _campo("r1_nome", "Nome", modal="Representante 1 - Nome", bold=False),
            _campo("r1_discord", "Discord", modal="Representante 1 - Discord", bold=False),
            _campo("r1_cargo", "Cargo", modal="Representante 1 - Cargo", bold=False),
            _campo("r1_roblox", "Nome de exibição no roblox",
                   modal="Representante 1 - Nome de exibição roblox", bold=False),
            _txt(""),
            _QUEBRA,
            _txt("> **Representante 2:**"),
            _campo("r2_nome", "Nome", modal="Representante 2 - Nome", bold=False, obrigatorio=False),
            _campo("r2_discord", "Discord", modal="Representante 2 - Discord", bold=False, obrigatorio=False),
            _campo("r2_cargo", "Cargo", modal="Representante 2 - Cargo", bold=False, obrigatorio=False),
            _campo("r2_roblox", "Nome de exibição no roblox",
                   modal="Representante 2 - Nome de exibição roblox", bold=False, obrigatorio=False),
        ],
    },
    "convidados": {
        "titulo": "Ficha de Convidados 🦇🎟️",
        "curto": "Ficha de Convidados",
        "layout": [
            _campo("discord", "User do Discord", placeholder="Ex: seunome"),
            _campo("roblox", "User do roblox"),
            _campo("display", "Nome de exibição do roblox"),
            _campo("idade", "Idade", max_len=20, placeholder="Ex: 16"),
            _campo("tempo_discord", "Quanto tempo tem sua conta do discord", max_len=50, placeholder="Ex: 2 anos"),
            _txt(""),
            _campo("convidou", "Quem te convidou pra CSI"),
            _campo("cla", "Você faz parte de algum clã/comunidade? se sim diga qual",
                   modal="Faz parte de algum clã/comunidade? Qual?", max_len=150,
                   placeholder="Se não faz parte de nenhum, escreve: nenhum"),
            _campo("motivo", "Qual o motivo da sua visita", longo=True, max_len=300),
            _txt(""),
            _txt("> *Por fim, nossas cores são preto e verde, e você vai ser tratado(a) como "
                 "convidado(a) da família CSI enquanto estiver por aqui. Concorda e aceita?*"),
            _txt(""),
            _sim_nao("concorda", "Concorda e aceita? (Sim ou Não)"),
        ],
    },
}


def montar_embed_ficha(ficha_key: str, respostas: dict = None) -> discord.Embed:
    """Monta o embed da ficha. Sem respostas = ficha em branco; com respostas, o valor
    de cada campo entra logo depois do ':' (e o Sim/Não marca o [x] certo)."""
    respostas = respostas or {}
    spec = FICHAS[ficha_key]
    linhas = []
    for item in spec["layout"]:
        t = item["t"]
        if t == "quebra":
            continue
        if t == "txt":
            linhas.append(item["texto"])
        elif t == "campo":
            valor = " ".join((respostas.get(item["key"]) or "").split())
            if item["bold"]:
                linhas.append(f"> **{item['label']}:** {valor}")
            else:
                linhas.append(f"> {item['label']}: {valor}")
        elif t == "simnao":
            r = respostas.get(item["key"]) or ""
            sim = "x" if r == "Sim" else " "
            nao = "x" if r == "Não" else " "
            linhas.append(f"> **Sim [{sim}]  Não [{nao}]**")
    e = discord.Embed(title=spec["titulo"], description="\n".join(linhas), color=COR_VERDE)
    e.set_footer(text=FICHA_FOOTER)
    return e


# Atalhos mantidos pra não quebrar nada que já chame essas funções
def embed_ficha_recrutamento(respostas: dict = None) -> discord.Embed:
    return montar_embed_ficha("recrutamento", respostas)


def embed_ficha_parceria(respostas: dict = None) -> discord.Embed:
    return montar_embed_ficha("parceria", respostas)


def embed_ficha_convidados(respostas: dict = None) -> discord.Embed:
    return montar_embed_ficha("convidados", respostas)


def ficha_key_do_tipo(tipo: str):
    """Descobre qual ficha pertence a esse tipo de ticket (ou None)."""
    if tipo in TIPOS_QUE_RECEBEM_FICHA_RECRUTAMENTO:
        return "recrutamento"
    if tipo in TIPOS_QUE_RECEBEM_FICHA_PARCERIA:
        return "parceria"
    if tipo in TIPOS_QUE_RECEBEM_FICHA_CONVIDADOS:
        return "convidados"
    return None


def _ficha_paginas(ficha_key: str) -> list:
    """Divide os campos da ficha em partes de até 5 (limite do Discord por modal)."""
    paginas, atual = [], []
    for item in FICHAS[ficha_key]["layout"]:
        if item["t"] == "quebra":
            if atual:
                paginas.append(atual)
                atual = []
        elif item["t"] in ("campo", "simnao"):
            atual.append(item)
            if len(atual) == 5:
                paginas.append(atual)
                atual = []
    if atual:
        paginas.append(atual)
    return paginas


class FichaModal(discord.ui.Modal):
    """Uma parte do formulário da ficha. Ao enviar, salva as respostas e já atualiza
    o embed da ficha lá no canal do ticket."""

    def __init__(self, ficha_key: str, msg_id: int, pagina: int, salvos: dict):
        paginas = _ficha_paginas(ficha_key)
        self.ficha_key = ficha_key
        self.msg_id = msg_id
        self.pagina = pagina
        self.total = len(paginas)
        titulo = f"📝 {FICHAS[ficha_key]['curto']}"
        if self.total > 1:
            titulo += f" ({pagina + 1}/{self.total})"
        super().__init__(title=titulo[:45])

        self.itens = {}
        self.inputs = {}
        for item in paginas[pagina]:
            atual = (salvos.get(item["key"]) or "")
            if item["t"] == "simnao":
                ti = discord.ui.TextInput(
                    label=item["modal"], placeholder="Sim ou Não",
                    required=True, max_length=3, default=atual or None,
                )
            else:
                ti = discord.ui.TextInput(
                    label=item["modal"],
                    placeholder=item["ph"] or None,
                    required=item["obr"],
                    max_length=item["max"],
                    style=discord.TextStyle.paragraph if item["longo"] else discord.TextStyle.short,
                    default=atual[:item["max"]] or None,
                )
            self.add_item(ti)
            self.itens[item["key"]] = item
            self.inputs[item["key"]] = ti

    async def on_submit(self, interaction: discord.Interaction):
        guild, canal = interaction.guild, interaction.channel
        dados = _tickets_dados(guild.id)
        info = dados.get(str(canal.id))
        if not info:
            await interaction.response.send_message(embed=embed_erro("esse canal não é mais um ticket do Monstrão!!"), ephemeral=True)
            return

        respostas = dict(info.get("ficha") or {})
        erros = []
        for key, ti in self.inputs.items():
            valor = " ".join(ti.value.split())
            if self.itens[key]["t"] == "simnao":
                v = valor.lower()
                if v in ("sim", "s"):
                    valor = "Sim"
                elif v in ("não", "nao", "n"):
                    valor = "Não"
                else:
                    erros.append(self.itens[key]["modal"])
                    valor = ""
            respostas[key] = valor

        # salva (assim se a pessoa fechar o modal no meio, não perde o que já preencheu)
        info["ficha"] = respostas
        dados[str(canal.id)] = info
        _tickets_salvar(guild.id, dados)

        # encaixa as respostas na mensagem da ficha
        try:
            await canal.get_partial_message(self.msg_id).edit(embed=montar_embed_ficha(self.ficha_key, respostas))
        except Exception:
            pass

        if erros:
            view = FichaPaginaView(self.ficha_key, self.msg_id, self.pagina, "Corrigir")
            await interaction.response.send_message(
                embed=embed_erro(f"o campo **{erros[0]}** precisa ser **Sim** ou **Não**!! clica no botão pra corrigir 👹"),
                view=view, ephemeral=True,
            )
        elif self.pagina + 1 < self.total:
            view = FichaPaginaView(self.ficha_key, self.msg_id, self.pagina + 1, "Continuar")
            await interaction.response.send_message(
                embed=embed_ok(f"✅ Parte {self.pagina + 1}/{self.total} salva!!",
                               "já coloquei na ficha!! clica no botão abaixo pra continuar 👹🔥"),
                view=view, ephemeral=True,
            )
        else:
            await interaction.response.send_message(
                embed=embed_ok("📝 Ficha Preenchida!!",
                               "tudo certo, já está na sua ficha!! agora é só aguardar que um staff da CSI "
                               "vem finalizar seu atendimento 👹🔥\n"
                               "*(errou algo? é só clicar em **Preencher Ficha** de novo e corrigir)*"),
                ephemeral=True,
            )

    async def on_error(self, interaction: discord.Interaction, error: Exception):
        try:
            await interaction.response.send_message(embed=embed_erro("deu ruim ao salvar a ficha!! tenta de novo 😢"), ephemeral=True)
        except Exception:
            pass


class FichaPaginaView(discord.ui.View):
    """Botão efêmero que abre a próxima parte (ou refaz a atual) do formulário."""

    def __init__(self, ficha_key: str, msg_id: int, pagina: int, rotulo: str = "Continuar"):
        super().__init__(timeout=600)
        self.ficha_key = ficha_key
        self.msg_id = msg_id
        self.pagina = pagina
        btn = discord.ui.Button(label=rotulo, emoji="📝", style=discord.ButtonStyle.blurple)
        btn.callback = self._abrir
        self.add_item(btn)

    async def _abrir(self, interaction: discord.Interaction):
        info = _tickets_dados(interaction.guild.id).get(str(interaction.channel.id))
        if not info:
            await interaction.response.send_message(embed=embed_erro("esse canal não é mais um ticket do Monstrão!!"), ephemeral=True)
            return
        await interaction.response.send_modal(
            FichaModal(self.ficha_key, self.msg_id, self.pagina, info.get("ficha") or {})
        )


class FichaPreencherView(discord.ui.View):
    """Botão persistente 'Preencher Ficha' que vai junto de TODAS as fichas
    (sobrevive a restart do bot)."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Preencher Ficha", emoji="📝", style=discord.ButtonStyle.blurple, custom_id="monstrao_ficha_preencher")
    async def preencher(self, interaction: discord.Interaction, button: discord.ui.Button):
        info = _tickets_dados(interaction.guild.id).get(str(interaction.channel.id))
        if not info:
            await interaction.response.send_message(embed=embed_erro("esse canal não é um ticket controlado pelo Monstrão!!"), ephemeral=True)
            return
        if interaction.user.id != info.get("owner"):
            await interaction.response.send_message(embed=embed_erro("só quem abriu o ticket pode preencher a ficha!! 👹"), ephemeral=True)
            return
        ficha_key = ficha_key_do_tipo(info.get("tipo"))
        if not ficha_key:
            await interaction.response.send_message(embed=embed_erro("esse ticket não tem ficha pra preencher!!"), ephemeral=True)
            return
        await interaction.response.send_modal(
            FichaModal(ficha_key, interaction.message.id, 0, info.get("ficha") or {})
        )


# ── Log detalhado de tickets ───────────────────────
#
# Cada evento importante do ciclo de vida de um ticket (abertura, reivindicação
# e fechamento) gera um embed rico e cai no canal configurado com
# `m!setlogtickets #canal` — ou, se nada for configurado, direto no
# DEFAULT_TICKET_LOG_CHANNEL_ID. Funciona pra QUALQUER central (suporte,
# recrutamento ou uma central customizada criada com `m!novacentral`).

def _fmt_duracao(segundos: float) -> str:
    """Formata uma duração em segundos como algo tipo '1d 2h 14min'."""
    segundos = max(0, int(segundos))
    dias, resto = divmod(segundos, 86400)
    horas, resto = divmod(resto, 3600)
    minutos, _ = divmod(resto, 60)
    partes = []
    if dias:
        partes.append(f"{dias}d")
    if horas:
        partes.append(f"{horas}h")
    if minutos or not partes:
        partes.append(f"{minutos}min")
    return " ".join(partes)


def _contar_tickets_central(guild_id: int, central_key: str) -> int:
    """Quantos tickets (histórico completo, abertos + fechados) essa central já teve."""
    dados = _tickets_dados(guild_id)
    return sum(1 for info in dados.values() if info.get("central") == central_key)


async def log_ticket_evento(guild: discord.Guild, embed: discord.Embed, arquivo: discord.File = None) -> None:
    """Manda um embed (e opcionalmente um arquivo) de log de ticket pro canal configurado
    com `m!setlogtickets` (ou pro DEFAULT_TICKET_LOG_CHANNEL_ID)."""
    cfg = get_config(guild.id)
    canal_id = cfg.get("ticket_log_channel_id") or DEFAULT_TICKET_LOG_CHANNEL_ID
    if not canal_id:
        return
    canal = guild.get_channel(canal_id)
    if not canal:
        try:
            canal = await guild.fetch_channel(canal_id)
        except Exception:
            return
    try:
        if arquivo:
            await canal.send(embed=embed, file=arquivo)
        else:
            await canal.send(embed=embed)
    except Exception as ex:
        print(f"[tickets] falha ao enviar log: {ex!r}")


def _fmt_duracao_hms(segundos: float) -> str:
    """45h 46m 13s"""
    segundos = max(0, int(segundos))
    h, resto = divmod(segundos, 3600)
    m, s = divmod(resto, 60)
    return f"{h}h {m}m {s}s"


def _parse_iso(valor):
    if not valor:
        return None
    try:
        dt = datetime.fromisoformat(valor)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt
    except Exception:
        return None


async def gerar_transcript(canal: discord.TextChannel, info: dict, central: dict, fechado_por: discord.Member, fechado_em: datetime):
    """Lê o histórico do canal e monta o .txt do transcript.
    Devolve (bytes_do_arquivo, nome_do_arquivo, total_de_mensagens, participantes)
    onde participantes = {user_id: {"nome", "bot", "msgs"}} (na ordem de aparição)."""
    mensagens = [m async for m in canal.history(limit=TRANSCRIPT_LIMITE_MENSAGENS, oldest_first=True)]

    participantes: dict = {}
    corpo = []
    for m in mensagens:
        a = m.author
        p = participantes.setdefault(a.id, {"nome": str(a), "bot": a.bot, "msgs": 0})
        p["msgs"] += 1

        ts = m.created_at.astimezone(FUSO_BR).strftime("%d/%m/%Y %H:%M:%S")
        partes = []
        if m.reference and m.reference.message_id:
            partes.append(f"[respondendo a {m.reference.message_id}]")
        if m.content:
            partes.append(m.content)
        for anexo in m.attachments:
            partes.append(f"[anexo: {anexo.filename} -> {anexo.url}]")
        for emb in m.embeds:
            resumo = " | ".join(x for x in (emb.title, emb.description) if x)
            partes.append(f"[embed: {resumo[:300]}]" if resumo else "[embed]")
        for st in m.stickers:
            partes.append(f"[figurinha: {st.name}]")
        if not partes:
            partes.append("[mensagem sem texto]")

        texto = " ".join(partes).replace("\n", "\n    ")
        editada = " (editada)" if m.edited_at else ""
        corpo.append(f"[{ts}] {a} ({a.id}): {texto}{editada}")

    # ── cabeçalho do arquivo ──
    guild = canal.guild
    emoji, tipo_label, _d = (central or {}).get("tipos", {}).get(info.get("tipo"), ("🎫", info.get("tipo", "—"), ""))
    dono = guild.get_member(info.get("owner"))
    claimed = info.get("claimed_by")
    claimed_m = guild.get_member(claimed) if claimed else None
    aberto_em = _parse_iso(info.get("aberto_em")) or canal.created_at

    cabecalho = [
        "=" * 64,
        f"TRANSCRIPT — #{canal.name} ({canal.id})",
        "=" * 64,
        f"Central ........ {info.get('central', '?')}",
        f"Tipo ........... {tipo_label}",
        f"Aberto por ..... {dono or info.get('owner')} ({info.get('owner')})",
        f"Reivindicado ... {(claimed_m or claimed) if claimed else 'ninguém'}",
        f"Fechado por .... {fechado_por} ({fechado_por.id})",
        f"Aberto em ...... {aberto_em.astimezone(FUSO_BR).strftime('%d/%m/%Y %H:%M:%S')}",
        f"Fechado em ..... {fechado_em.astimezone(FUSO_BR).strftime('%d/%m/%Y %H:%M:%S')}",
        f"Duração ........ {_fmt_duracao_hms((fechado_em - aberto_em).total_seconds())}",
        f"Mensagens ...... {len(mensagens)}",
        "(horários no fuso de Brasília, UTC-3)",
        "=" * 64,
        "",
    ]

    conteudo = "\n".join(cabecalho + corpo) + "\n"
    return conteudo.encode("utf-8"), f"transcript-{canal.name}.txt", len(mensagens), participantes


def _central_label(central_key: str, central: dict = None) -> str:
    if central:
        return f"`{central_key}` — {central.get('titulo', central_key)}"
    return f"`{central_key}`"


def embed_log_ticket_criado(member: discord.Member, canal: discord.TextChannel, central_key: str, central: dict, tipo: str) -> discord.Embed:
    emoji, label, _desc = central["tipos"].get(tipo, ("🎫", tipo, ""))
    total = _contar_tickets_central(canal.guild.id, central_key)
    ts = int(datetime.now(timezone.utc).timestamp())

    e = discord.Embed(
        title=f"{emoji} Ticket Aberto",
        color=COR_OK,
        timestamp=datetime.now(timezone.utc),
    )
    e.set_author(name=f"{member} • abriu um ticket", icon_url=member.display_avatar.url)
    e.add_field(name="👤 Aberto por", value=f"{member.mention}\n`{member.id}`", inline=True)
    e.add_field(name="📁 Central", value=_central_label(central_key, central), inline=True)
    e.add_field(name="🏷️ Tipo", value=f"{emoji} {label}", inline=True)
    e.add_field(name="💬 Canal", value=f"{canal.mention}\n`#{canal.name}`", inline=True)
    e.add_field(name="🕒 Quando", value=f"<t:{ts}:F>\n<t:{ts}:R>", inline=True)
    e.add_field(name="📊 Nº nessa central", value=f"`{total}º` ticket", inline=True)
    e.set_thumbnail(url=member.display_avatar.url)
    e.set_footer(text=f"👹 Monstrão • Log de Tickets • ID do canal: {canal.id}")
    return e


def embed_log_ticket_reivindicado(member: discord.Member, canal: discord.TextChannel, info: dict, central: dict = None) -> discord.Embed:
    ts = int(datetime.now(timezone.utc).timestamp())
    e = discord.Embed(
        title="🙋 Ticket Reivindicado",
        color=COR_DOURADO,
        timestamp=datetime.now(timezone.utc),
    )
    e.set_author(name=f"{member} • assumiu o atendimento", icon_url=member.display_avatar.url)
    e.add_field(name="🙋 Reivindicado por", value=f"{member.mention}\n`{member.id}`", inline=True)
    e.add_field(name="👤 Dono do Ticket", value=f"<@{info.get('owner')}>", inline=True)
    e.add_field(name="📁 Central", value=_central_label(info.get("central", "?"), central), inline=True)
    e.add_field(name="🏷️ Tipo", value=f"`{info.get('tipo', '—')}`", inline=True)
    e.add_field(name="💬 Canal", value=f"{canal.mention}\n`#{canal.name}`", inline=True)
    e.add_field(name="🕒 Quando", value=f"<t:{ts}:F>\n<t:{ts}:R>", inline=True)
    e.set_thumbnail(url=member.display_avatar.url)
    e.set_footer(text=f"👹 Monstrão • Log de Tickets • ID do canal: {canal.id}")
    return e


def embed_log_ticket_fechado(
    member: discord.Member,
    canal: discord.TextChannel,
    info: dict,
    central: dict = None,
    total_msgs: int = 0,
    participantes: dict = None,
    fechado_em: datetime = None,
) -> discord.Embed:
    """🎫 Relatório de Ticket Fechado — no estilo do print de referência."""
    fechado_em = fechado_em or datetime.now(timezone.utc)
    aberto_em = _parse_iso(info.get("aberto_em")) or canal.created_at
    duracao = _fmt_duracao_hms((fechado_em - aberto_em).total_seconds())

    central_key = info.get("central", "?")
    emoji, tipo_label, _d = (central or {}).get("tipos", {}).get(info.get("tipo"), ("🎫", info.get("tipo", "—"), ""))
    claimed = info.get("claimed_by")

    e = discord.Embed(
        title="🎫 Relatório de Ticket Fechado",
        color=COR_ERRO,
        timestamp=fechado_em,
    )
    # linha 1
    e.add_field(name="Tipo", value=f"{emoji} {tipo_label}", inline=True)
    e.add_field(name="Canal", value=f"`#{canal.name}`", inline=True)
    e.add_field(name="ID do canal", value=f"`{canal.id}`", inline=True)
    # linha 2
    e.add_field(name="Aberto por", value=f"<@{info.get('owner')}>", inline=True)
    e.add_field(name="Fechado por", value=member.mention, inline=True)
    e.add_field(name="Reivindicado por", value=f"<@{claimed}>" if claimed else "*ninguém*", inline=True)
    # linha 3
    e.add_field(name="Aberto em", value=f"<t:{int(aberto_em.timestamp())}:F>", inline=True)
    e.add_field(name="Fechado em", value=f"<t:{int(fechado_em.timestamp())}:F>", inline=True)
    e.add_field(name="Duração", value=duracao, inline=True)
    # linha 4
    e.add_field(name="Central", value=_central_label(central_key, central), inline=True)
    e.add_field(name="Total de mensagens", value=str(total_msgs), inline=True)
    e.add_field(name="Nº nessa central", value=f"`{_contar_tickets_central(canal.guild.id, central_key)}º` ticket", inline=True)

    # participantes (ordenados por quem mais falou)
    if participantes:
        linhas = []
        for uid, p in sorted(participantes.items(), key=lambda kv: -kv[1]["msgs"]):
            nome = discord.utils.escape_markdown(p["nome"])
            tag = " 🤖" if p["bot"] else ""
            linhas.append(f"• {nome}{tag} (`{uid}`) — {p['msgs']} msg")
        total_part = len(linhas)
        while len("\n".join(linhas)) > 1000 and len(linhas) > 1:
            linhas.pop()
        if len(linhas) < total_part:
            linhas.append(f"• ...e mais {total_part - len(linhas)}")
        e.add_field(name=f"Participantes ({total_part})", value="\n".join(linhas), inline=False)

    e.set_footer(text="👹 Monstrão • Log de Tickets")
    return e


async def fechar_ticket_comum(interaction: discord.Interaction, central_padrao: str):
    """Lógica ÚNICA de fechamento, usada pelos dois botões de fechar.
    Gera o transcript ANTES de apagar o canal, manda o log e só depois deleta."""
    canal = interaction.channel
    guild = interaction.guild
    dados = _tickets_dados(guild.id)
    info = dados.get(str(canal.id))
    if not info:
        await interaction.response.send_message(embed=embed_erro("esse canal não é um ticket controlado pelo Monstrão!!"), ephemeral=True)
        return

    eh_dono = interaction.user.id == info["owner"]
    eh_staff = interaction.user.guild_permissions.manage_channels
    if not (eh_dono or eh_staff):
        await interaction.response.send_message(embed=embed_erro("só quem abriu o ticket ou a staff pode fechar!! 👹"), ephemeral=True)
        return

    if canal.id in _TICKETS_FECHANDO:
        await interaction.response.send_message(embed=embed_erro("esse ticket já está sendo fechado!! 👹"), ephemeral=True)
        return
    _TICKETS_FECHANDO.add(canal.id)

    await interaction.response.send_message(embed=embed_ok(
        "🔒 Ticket Fechado!!", "tô salvando o transcript e esse canal vai sumir já já!! valeu por passar na CSI!! 👹🔥"
    ))

    fechado_em = datetime.now(timezone.utc)
    info["aberto"] = False
    info["fechado_por"] = interaction.user.id
    info["fechado_em"] = fechado_em.isoformat()
    dados[str(canal.id)] = info
    _tickets_salvar(guild.id, dados)

    # 📋 transcript + relatório
    central = get_central(guild.id, info.get("central", central_padrao))
    conteudo = nome_arquivo = None
    total_msgs, participantes = 0, {}
    try:
        conteudo, nome_arquivo, total_msgs, participantes = await gerar_transcript(
            canal, info, central, interaction.user, fechado_em
        )
    except Exception as ex:
        print(f"[tickets] falha ao gerar transcript de #{canal.name}: {ex!r}")

    try:
        arquivo = discord.File(io.BytesIO(conteudo), filename=nome_arquivo) if conteudo else None
        await log_ticket_evento(
            guild,
            embed_log_ticket_fechado(interaction.user, canal, info, central, total_msgs, participantes, fechado_em),
            arquivo,
        )
    except Exception as ex:
        print(f"[tickets] falha ao logar fechamento: {ex!r}")

    # 📩 (opcional) cópia do transcript na DM de quem abriu
    if ENVIAR_TRANSCRIPT_DM_DONO and conteudo:
        dono = guild.get_member(info["owner"])
        if dono:
            try:
                await dono.send(
                    content=f"📄 aqui está o transcript do seu ticket **#{canal.name}** na CSI!! 👹",
                    file=discord.File(io.BytesIO(conteudo), filename=nome_arquivo),
                )
            except Exception:
                pass  # DM fechada

    await asyncio.sleep(3)
    try:
        await canal.delete(reason=f"Ticket fechado por {interaction.user}")
    except Exception:
        pass
    finally:
        _TICKETS_FECHANDO.discard(canal.id)


class TicketFecharView(discord.ui.View):
    """Botão persistente pra fechar um ticket (funciona pra qualquer central)."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Fechar Ticket", emoji="🔒", style=discord.ButtonStyle.red, custom_id="monstrao_ticket_fechar")
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await fechar_ticket_comum(interaction, "suporte")


class TicketFecharReivindicarView(discord.ui.View):
    """Fechar + Reivindicar — usado nos tickets da central de Recrutamento, pros
    cargos definidos em RECRUTAMENTO_STAFF_ROLE_IDS conseguirem assumir o atendimento."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Fechar Ticket", emoji="🔒", style=discord.ButtonStyle.red, custom_id="monstrao_ticket_fechar")
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await fechar_ticket_comum(interaction, "recrutamento")

    @discord.ui.button(label="Reivindicar", emoji="🙋", style=discord.ButtonStyle.green, custom_id="monstrao_ticket_reivindicar")
    async def reivindicar(self, interaction: discord.Interaction, button: discord.ui.Button):
        canal = interaction.channel
        guild = interaction.guild
        dados = _tickets_dados(guild.id)
        info = dados.get(str(canal.id))
        if not info:
            await interaction.response.send_message(embed=embed_erro("esse canal não é um ticket controlado pelo Monstrão!!"), ephemeral=True)
            return

        membro = interaction.user
        tem_cargo = any(r.id in RECRUTAMENTO_STAFF_ROLE_IDS for r in membro.roles)
        if not (tem_cargo or membro.guild_permissions.manage_channels):
            await interaction.response.send_message(embed=embed_erro("só a staff de recrutamento pode reivindicar esse ticket!! 👹"), ephemeral=True)
            return

        if info.get("claimed_by"):
            dono_atual = guild.get_member(info["claimed_by"])
            nome_atual = dono_atual.mention if dono_atual else "alguém"
            await interaction.response.send_message(embed=embed_erro(f"esse ticket já foi reivindicado por {nome_atual}!! 🤔"), ephemeral=True)
            return

        info["claimed_by"] = membro.id
        dados[str(canal.id)] = info
        _tickets_salvar(guild.id, dados)
        await interaction.response.send_message(embed=embed_ok("🙋 Reivindicado!!", f"{membro.mention} vai cuidar desse atendimento a partir de agora!! 👹🔥"))

        # 📋 Log detalhado da reivindicação
        try:
            central = get_central(guild.id, info.get("central", "recrutamento"))
            await log_ticket_evento(guild, embed_log_ticket_reivindicado(membro, canal, info, central))
        except Exception:
            pass


class TicketSelect(discord.ui.Select):
    """Select genérico — cada central de ticket (suporte, recrutamento, etc.) usa uma instância
    própria, identificada por central_key, apontando pro TICKET_CENTRAIS (ou pra uma central
    custom) correspondente."""

    def __init__(self, central_key: str, central_para_options: dict = None):
        self.central_key = central_key
        central = central_para_options or resolver_central_para_view(central_key) or {"tipos": {}}
        tipos = central.get("tipos") or {"placeholder": ("❔", "Sem opções", "Ainda não há opções configuradas")}
        options = [
            discord.SelectOption(label=label, value=chave, description=desc, emoji=emoji)
            for chave, (emoji, label, desc) in tipos.items()
        ]
        super().__init__(
            placeholder="Selecione uma opção...",
            min_values=1, max_values=1,
            options=options,
            custom_id=f"monstrao_ticket_select_{central_key}",
        )

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        central = get_central(guild.id, self.central_key)
        if not central:
            await interaction.response.send_message(embed=embed_erro("essa central de ticket não existe mais!! avisa a staff!! 🤔"), ephemeral=True)
            return
        prefixo = central["nome_config"]
        tipo = self.values[0]
        if tipo not in central["tipos"]:
            await interaction.response.send_message(embed=embed_erro("essa opção não existe mais nessa central!! tenta de novo!! 🤔"), ephemeral=True)
            return
        emoji, label, _desc = central["tipos"][tipo]

        if self.central_key == "arb":
            await abrir_ticket_arb(interaction, tipo)
            return

        # 💌 Correio Elegante não vira canal: vira TÓPICO privado (ver abrir_correio_elegante)
        if tipo == CORREIO_TIPO:
            await abrir_correio_elegante(interaction, self.central_key, central, emoji, label)
            return

        dados = _tickets_dados(guild.id)

        # sem limite de "um ticket por vez" — o mesmo usuário pode abrir quantos
        # tickets quiser na mesma central, mesmo com outro(s) já aberto(s).

        cfg = get_config(guild.id)
        categoria_id = cfg.get(f"{prefixo}_categoria_id") or central["categoria_padrao_id"]
        categoria = guild.get_channel(categoria_id) if categoria_id else None
        if not categoria and categoria_id:
            try:
                categoria = await guild.fetch_channel(categoria_id)
            except Exception:
                categoria = None

        cargo_id = cfg.get(f"{prefixo}_cargo_id") or cfg.get("ticket_cargo_id")
        cargo = guild.get_role(cargo_id) if cargo_id else discord.utils.find(
            lambda r: r.name.lower() == "staff", guild.roles
        )

        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            member: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True, attach_files=True),
            guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, manage_channels=True,
                                                  read_message_history=True, attach_files=True, embed_links=True),
        }
        if cargo:
            overwrites[cargo] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

        # Central de Recrutamento: os cargos fixos definidos em RECRUTAMENTO_STAFF_ROLE_IDS
        # sempre enxergam esses tickets e podem reivindicar, além do cargo configurado (se houver).
        eh_recrutamento = self.central_key == "recrutamento"
        if eh_recrutamento:
            for role_id in RECRUTAMENTO_STAFF_ROLE_IDS:
                role = guild.get_role(role_id)
                if role:
                    overwrites[role] = discord.PermissionOverwrite(view_channel=True, send_messages=True)

        nome_canal = f"ticket-{tipo}-{member.name}".lower()[:95]
        try:
            canal = await guild.create_text_channel(
                nome_canal, category=categoria, overwrites=overwrites,
                reason=f"Ticket de {label} aberto por {member}"
            )
        except discord.Forbidden:
            await interaction.response.send_message(embed=embed_erro("sem permissão pra criar o canal do ticket!! 😢"), ephemeral=True)
            return

        dados[str(canal.id)] = {
            "owner": member.id,
            "tipo": tipo,
            "aberto": True,
            "central": self.central_key,
            "claimed_by": None,
            "aberto_em": datetime.now(timezone.utc).isoformat(),
        }
        _tickets_salvar(guild.id, dados)

        embed = embed_info(
            f"{emoji} Ticket de {label}",
            f"e aí, {member.mention}!! a equipe da CSI já foi avisada!! explica com calma o que precisa que a gente resolve isso rapidinho!! 👹🔥"
        )

        # 🔔 Marca (menciona) o cargo configurado + todos os cargos fixos de recrutamento
        mencoes = []
        if cargo:
            mencoes.append(cargo.mention)
        if eh_recrutamento:
            for role_id in RECRUTAMENTO_STAFF_ROLE_IDS:
                role = guild.get_role(role_id)
                if role and role.mention not in mencoes:
                    mencoes.append(role.mention)
        mencao_cargo = " ".join(mencoes)

        view_ticket = TicketFecharReivindicarView() if eh_recrutamento else TicketFecharView()
        try:
            await canal.send(
                content=f"{member.mention} {mencao_cargo}".strip(),
                embed=embed,
                view=view_ticket,
                allowed_mentions=discord.AllowedMentions(users=True, roles=True),
            )
        except Exception:
            pass

        # 📋 Log detalhado — registra a abertura do ticket no canal de logs
        try:
            await log_ticket_evento(guild, embed_log_ticket_criado(member, canal, self.central_key, central, tipo))
        except Exception:
            pass

        # Central de Recrutamento: manda a ficha certa automaticamente 10s depois.
        #  • Recrutamento / Recrutamento 2 → Ficha de Recrutamento (candidatura)
        #  • Parceria                      → Ficha de Parceria
        #  • Convidados                    → Ficha de Convidados
        #  • Mudança de Nick               → nenhuma ficha
        ficha_intro = ficha_embed = None
        if eh_recrutamento and tipo in TIPOS_QUE_RECEBEM_FICHA_RECRUTAMENTO:
            ficha_intro, ficha_embed = FICHA_RECRUTAMENTO_INTRO, embed_ficha_recrutamento()
        elif eh_recrutamento and tipo in TIPOS_QUE_RECEBEM_FICHA_PARCERIA:
            ficha_intro, ficha_embed = FICHA_PARCERIA_INTRO, embed_ficha_parceria()
        elif eh_recrutamento and tipo in TIPOS_QUE_RECEBEM_FICHA_CONVIDADOS:
            ficha_intro, ficha_embed = FICHA_CONVIDADOS_INTRO, embed_ficha_convidados()

        if ficha_embed:
            async def _enviar_ficha():
                await asyncio.sleep(10)
                try:
                    await canal.send(
                        content=ficha_intro.format(mention=member.mention),
                        embed=ficha_embed,
                        view=FichaPreencherView(),
                    )
                except Exception:
                    pass
            asyncio.create_task(_enviar_ficha())

        await interaction.response.send_message(embed=embed_ok("🎫 Ticket Criado!!", f"seu ticket foi aberto em {canal.mention}!!"), ephemeral=True)


class TicketPainelView(discord.ui.View):
    def __init__(self, central_key: str = "suporte", central_para_options: dict = None):
        super().__init__(timeout=None)
        self.central_key = central_key
        self.add_item(TicketSelect(central_key, central_para_options))


class TicketCog(commands.Cog, name="MonstraoTickets"):
    """👹 Centrais de Suporte, Recrutamento e outras (customizadas) da CSI — sistema de tickets."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # Trava pra publicar os painéis só 1x por processo. O discord.py pode disparar
        # on_ready mais de uma vez na vida do bot (ex: depois de uma reconexão) — sem essa
        # trava, cada reconexão rodava o loop de publicação de novo, o que (junto com
        # qualquer falhazinha de rede/timing no fetch_message) é a receita pra ir
        # acumulando painéis duplicados no canal a cada restart/reconexão.
        self._paineis_publicados = False

    async def _achar_canal_painel(self, guild: discord.Guild, cfg: dict, central: dict, canal: discord.TextChannel = None):
        """Resolve o canal onde o painel dessa central deve ficar, com fallback pro fetch caso não esteja em cache."""
        if canal:
            return canal
        canal_id = cfg.get(f"{central['nome_config']}_channel_id") or central.get("canal_padrao_id")
        if not canal_id:
            return None
        destino = guild.get_channel(canal_id)
        if not destino:
            try:
                destino = await guild.fetch_channel(canal_id)
            except Exception:
                destino = None
        return destino

    def _montar_embed(self, guild: discord.Guild, central: dict) -> discord.Embed:
        cfg = get_config(guild.id)
        linhas_tipos = "\n".join(
            f"{emoji} **{label}** — {desc}" for emoji, label, desc in central["tipos"].values()
        ) or "*(nenhuma opção configurada ainda)*"

        embed = discord.Embed(
            title=central["titulo"],
            description=f"{central['intro']}\n\n{linhas_tipos}",
            color=COR_VERDE,
        )
        if central.get("usar_imagens"):
            imagem_url = cfg.get("ticket_imagem_url") or DEFAULT_TICKET_IMG_URL
            thumb_url = cfg.get("ticket_thumb_url") or DEFAULT_TICKET_THUMB_URL
            embed.set_image(url=imagem_url)
            embed.set_thumbnail(url=thumb_url)
        embed.set_footer(text="🦇 Cuidado Sedutores da Internet")
        return embed

    async def publicar_painel(self, guild: discord.Guild, central_key: str, canal: discord.TextChannel = None):
        """Publica (ou ATUALIZA, se já existir) o painel de uma central específica.

        1) Se já tem uma mensagem de painel salva em CONFIG_FILE e ela ainda existe no
           Discord, o Monstrão EDITA ela em vez de mandar uma nova.
        2) Depois de garantir a mensagem certa, varre as últimas mensagens do canal e
           apaga qualquer OUTRO painel dessa mesma central que tenha sobrado por lá
           (de execuções antigas antes desse fix, ou de qualquer falhazinha) — assim
           só fica UM painel publicado, sempre, mesmo que já tenha duplicado antes."""
        if central_key == "arb":
            return await publicar_painel_arb(guild, canal)
        central = get_central(guild.id, central_key)
        if not central:
            return None
        prefixo = central["nome_config"]
        cfg = get_config(guild.id)
        destino = await self._achar_canal_painel(guild, cfg, central, canal)
        if not destino:
            return None

        embed = self._montar_embed(guild, central)
        view = TicketPainelView(central_key, central)

        msg_id = cfg.get(f"{prefixo}_panel_message_id")
        msg_final = None

        if msg_id:
            try:
                msg_existente = await destino.fetch_message(msg_id)
                # já existe e tá no mesmo canal -> edita em vez de duplicar
                await msg_existente.edit(embed=embed, view=view)
                set_config_value(guild.id, f"{prefixo}_channel_id", destino.id)
                msg_final = msg_existente
            except (discord.NotFound, discord.Forbidden, discord.HTTPException):
                pass  # painel antigo sumiu (ou mudou de canal) -> cai pra criar um novo

        if msg_final is None:
            set_config_value(guild.id, f"{prefixo}_channel_id", destino.id)
            try:
                msg_final = await destino.send(embed=embed, view=view)
            except discord.Forbidden:
                return None
            set_config_value(guild.id, f"{prefixo}_panel_message_id", msg_final.id)

        # 🧹 limpeza: apaga qualquer outro painel dessa central que tenha sobrado no
        # canal (mensagens do próprio bot com o mesmo título de embed), garantindo
        # que só fica UM painel no ar mesmo que já tenha duplicado antes desse fix.
        try:
            async for msg in destino.history(limit=50):
                if msg.id == msg_final.id or msg.author.id != guild.me.id:
                    continue
                if msg.embeds and msg.embeds[0].title == central["titulo"]:
                    try:
                        await msg.delete()
                    except Exception:
                        pass
        except Exception:
            pass

        return msg_final

    @commands.Cog.listener()
    async def on_ready(self):
        """Lança todos os painéis de ticket (fixos + customizados) sozinho assim que o bot
        liga — sem precisar rodar os comandos na mão. publicar_painel já cuida de editar
        em vez de duplicar caso o painel ainda exista (e limpa duplicatas antigas).

        Roda só uma vez por processo (ver self._paineis_publicados): o discord.py pode
        chamar on_ready de novo depois de reconexões, e sem essa trava esse loop rodava
        toda vez, o que era a causa dos painéis sendo remandados."""
        if self._paineis_publicados:
            return
        self._paineis_publicados = True
        for guild in self.bot.guilds:
            for central_key in get_todas_centrais(guild.id):
                await self.publicar_painel(guild, central_key)

    @commands.command(name="ticketpainel")
    @commands.has_permissions(manage_guild=True)
    async def ticket_painel(self, ctx: commands.Context, canal: discord.TextChannel = None):
        msg = await self.publicar_painel(ctx.guild, "suporte", canal)
        if not msg:
            await ctx.send(embed=embed_erro("não consegui publicar o painel!! confere se eu tenho permissão de ver/mandar mensagem nesse canal!! 😢"))
            return
        await ctx.send(embed=embed_ok("✅ Painel Atualizado!!", f"central de suporte no ar em {msg.channel.mention}!! 🎫👹"))

    @commands.command(name="ticketpainelrecrutamento", aliases=["painelrecrutamento"])
    @commands.has_permissions(manage_guild=True)
    async def ticket_painel_recrutamento(self, ctx: commands.Context, canal: discord.TextChannel = None):
        msg = await self.publicar_painel(ctx.guild, "recrutamento", canal)
        if not msg:
            await ctx.send(embed=embed_erro("não consegui publicar o painel!! confere se eu tenho permissão de ver/mandar mensagem nesse canal!! 😢"))
            return
        await ctx.send(embed=embed_ok("✅ Painel Atualizado!!", f"central de recrutamento no ar em {msg.channel.mention}!! 📋👹"))

    # ── Sistema genérico de centrais (crie quantas quiser!) ──────

    @commands.command(name="novacentral")
    @commands.has_permissions(manage_guild=True)
    async def nova_central(self, ctx: commands.Context, chave: str, *, titulo_e_intro: str):
        """Cria uma nova central de ticket do zero.
        Uso: m!novacentral <chave> <Título> | <texto de introdução>
        Ex.: m!novacentral eventos 🎉 Central de Eventos CSI | topa organizar um evento com a gente?? abre um ticket ali embaixo!!
        """
        chave = chave.lower().strip()
        if not re.fullmatch(r"[a-z0-9_]+", chave):
            await ctx.send(embed=embed_erro("a chave só pode ter letras minúsculas, números e `_` (sem espaço/acento)!! ex: `eventos`, `denuncia_staff` 🥲"))
            return
        if chave in get_todas_centrais(ctx.guild.id):
            await ctx.send(embed=embed_erro(f"já existe uma central com a chave `{chave}`!! usa outra ou apaga ela primeiro com `m!removercentral {chave}` 🤔"))
            return

        if "|" in titulo_e_intro:
            titulo, intro = titulo_e_intro.split("|", 1)
        else:
            titulo, intro = titulo_e_intro, "abre um ticket ali embaixo que a equipe da CSI já vem te atender!! 👹"

        nova = {
            "nome_config": f"ticket_{chave}",
            "titulo": titulo.strip(),
            "intro": intro.strip(),
            "canal_padrao_id": None,
            "categoria_padrao_id": None,
            "usar_imagens": False,
            "tipos": {},
        }
        customs = _centrais_custom(ctx.guild.id)
        customs[chave] = nova
        _centrais_custom_salvar(ctx.guild.id, customs)
        self.bot.add_view(TicketPainelView(chave, nova))  # já registra a view pra funcionar depois de restart

        await ctx.send(embed=embed_ok(
            "🎉 Central Criada!!",
            f"central **`{chave}`** criada!! agora:\n"
            f"1️⃣ `m!addtipoticket {chave} <tipo> <emoji> <label> | <descrição>` — adiciona pelo menos uma opção\n"
            f"2️⃣ `m!setcategoriaticket {chave} <categoria>` — categoria onde os canais nascem\n"
            f"3️⃣ `m!publicarcentral {chave} #canal` — publica o painel!! 👹🔥"
        ))

    @commands.command(name="addtipoticket")
    @commands.has_permissions(manage_guild=True)
    async def add_tipo_ticket(self, ctx: commands.Context, chave: str, tipo_id: str, emoji: str, *, label_e_desc: str):
        """Adiciona uma opção (tipo) ao select de uma central.
        Uso: m!addtipoticket <chave> <tipo_id> <emoji> <Label> | <descrição curta>
        """
        chave = chave.lower().strip()
        tipo_id = tipo_id.lower().strip()
        central = get_central(ctx.guild.id, chave)
        if not central:
            await ctx.send(embed=embed_erro(f"não existe central com a chave `{chave}`!! confere com `m!listarcentrais` 🤔"))
            return

        if "|" in label_e_desc:
            label, desc = label_e_desc.split("|", 1)
        else:
            label, desc = label_e_desc, "Selecione essa opção pra abrir esse tipo de ticket"

        if chave in TICKET_CENTRAIS:
            # centrais fixas ficam só em memória (não persistidas) — ok pro uso do dia a dia,
            # mas se reiniciar o bot elas voltam ao padrão do código.
            TICKET_CENTRAIS[chave]["tipos"][tipo_id] = (emoji, label.strip(), desc.strip())
        else:
            customs = _centrais_custom(ctx.guild.id)
            customs[chave]["tipos"][tipo_id] = (emoji, label.strip(), desc.strip())
            _centrais_custom_salvar(ctx.guild.id, customs)

        self.bot.add_view(TicketPainelView(chave, get_central(ctx.guild.id, chave)))
        await ctx.send(embed=embed_ok(
            "✅ Opção Adicionada!!",
            f"`{tipo_id}` adicionado na central **`{chave}`**!! roda `m!publicarcentral {chave}` pra atualizar o painel!! 👹"
        ))

    @commands.command(name="removertipoticket")
    @commands.has_permissions(manage_guild=True)
    async def remover_tipo_ticket(self, ctx: commands.Context, chave: str, tipo_id: str):
        chave, tipo_id = chave.lower().strip(), tipo_id.lower().strip()
        central = get_central(ctx.guild.id, chave)
        if not central or tipo_id not in central["tipos"]:
            await ctx.send(embed=embed_erro("não achei essa central/opção!! confere com `m!listarcentrais` 🤔"))
            return
        if chave in TICKET_CENTRAIS:
            del TICKET_CENTRAIS[chave]["tipos"][tipo_id]
        else:
            customs = _centrais_custom(ctx.guild.id)
            del customs[chave]["tipos"][tipo_id]
            _centrais_custom_salvar(ctx.guild.id, customs)
        await ctx.send(embed=embed_ok("🗑️ Opção Removida!!", f"`{tipo_id}` removido da central **`{chave}`**!! roda `m!publicarcentral {chave}` pra atualizar o painel!! 👹"))

    @commands.command(name="removercentral")
    @commands.has_permissions(manage_guild=True)
    async def remover_central(self, ctx: commands.Context, chave: str):
        chave = chave.lower().strip()
        if chave in TICKET_CENTRAIS:
            await ctx.send(embed=embed_erro("as centrais `suporte` e `recrutamento` são fixas e não podem ser removidas, só editadas!! 🤔"))
            return
        customs = _centrais_custom(ctx.guild.id)
        if chave not in customs:
            await ctx.send(embed=embed_erro(f"não existe central custom com a chave `{chave}`!! 🤔"))
            return
        del customs[chave]
        _centrais_custom_salvar(ctx.guild.id, customs)
        await ctx.send(embed=embed_ok("🗑️ Central Removida!!", f"central **`{chave}`** apagada!! (o painel antigo publicado precisa ser apagado manualmente no canal) 👹"))

    @commands.command(name="listarcentrais")
    async def listar_centrais(self, ctx: commands.Context):
        todas = get_todas_centrais(ctx.guild.id)
        if not todas:
            await ctx.send(embed=embed_info("📋 Centrais de Ticket", "nenhuma central configurada ainda!!"))
            return
        desc = "\n".join(
            f"• **`{chave}`** — {central['titulo']} (`{len(central['tipos'])}` opção(ões))"
            for chave, central in todas.items()
        )
        await ctx.send(embed=embed_info("📋 Centrais de Ticket", desc))

    @commands.command(name="publicarcentral")
    @commands.has_permissions(manage_guild=True)
    async def publicar_central(self, ctx: commands.Context, chave: str, canal: discord.TextChannel = None):
        """Publica (ou atualiza) o painel de QUALQUER central — fixa ou customizada."""
        chave = chave.lower().strip()
        central = get_central(ctx.guild.id, chave)
        if not central:
            await ctx.send(embed=embed_erro(f"não existe central com a chave `{chave}`!! confere com `m!listarcentrais` 🤔"))
            return
        if not central["tipos"]:
            await ctx.send(embed=embed_erro(f"a central `{chave}` ainda não tem nenhuma opção!! usa `m!addtipoticket {chave} ...` primeiro 🤔"))
            return
        msg = await self.publicar_painel(ctx.guild, chave, canal)
        if not msg:
            await ctx.send(embed=embed_erro("não consegui publicar!! confere se eu tenho permissão nesse canal (ou se você já rodou `m!setcategoriaticket`)!! 😢"))
            return
        await ctx.send(embed=embed_ok("✅ Painel Atualizado!!", f"central **`{chave}`** no ar em {msg.channel.mention}!! 👹🔥"))

    @commands.command(name="setcategoriaticket")
    @commands.has_permissions(manage_guild=True)
    async def set_categoria_ticket(self, ctx: commands.Context, chave: str, categoria: discord.CategoryChannel):
        """Funciona pra qualquer central (suporte, recrutamento ou uma custom)."""
        chave = chave.lower().strip()
        central = get_central(ctx.guild.id, chave)
        if not central:
            await ctx.send(embed=embed_erro(f"não existe central com a chave `{chave}`!! 🤔"))
            return
        set_config_value(ctx.guild.id, f"{central['nome_config']}_categoria_id", categoria.id)
        await ctx.send(embed=embed_ok("✅ Categoria Definida!!", f"os tickets de **`{chave}`** vão nascer dentro de **{categoria.name}**!! 👹"))

    @commands.command(name="setcargoticket")
    @commands.has_permissions(manage_guild=True)
    async def set_cargo_ticket(self, ctx: commands.Context, chave: str, cargo: discord.Role):
        """Funciona pra qualquer central (suporte, recrutamento ou uma custom)."""
        chave = chave.lower().strip()
        central = get_central(ctx.guild.id, chave)
        if not central:
            await ctx.send(embed=embed_erro(f"não existe central com a chave `{chave}`!! 🤔"))
            return
        set_config_value(ctx.guild.id, f"{central['nome_config']}_cargo_id", cargo.id)
        await ctx.send(embed=embed_ok("✅ Cargo Definido!!", f"{cargo.mention} vai poder ver e responder os tickets de **`{chave}`**!! 👹"))

    # ── Comandos antigos (mantidos por compatibilidade) ──────────

    @commands.command(name="setticketcategoria")
    @commands.has_permissions(manage_guild=True)
    async def set_ticket_categoria(self, ctx: commands.Context, categoria: discord.CategoryChannel):
        set_config_value(ctx.guild.id, "ticket_categoria_id", categoria.id)
        await ctx.send(embed=embed_ok("✅ Categoria de Tickets Definida!!", f"os tickets de **suporte** vão nascer dentro de **{categoria.name}**!! 👹"))

    @commands.command(name="setcategoriarecrutamento")
    @commands.has_permissions(manage_guild=True)
    async def set_categoria_recrutamento(self, ctx: commands.Context, categoria: discord.CategoryChannel):
        set_config_value(ctx.guild.id, "ticket_recrutamento_categoria_id", categoria.id)
        await ctx.send(embed=embed_ok("✅ Categoria de Recrutamento Definida!!", f"os tickets de **recrutamento** vão nascer dentro de **{categoria.name}**!! 👹"))

    @commands.command(name="setcargosuporte")
    @commands.has_permissions(manage_guild=True)
    async def set_cargo_suporte(self, ctx: commands.Context, cargo: discord.Role):
        set_config_value(ctx.guild.id, "ticket_cargo_id", cargo.id)
        await ctx.send(embed=embed_ok("✅ Cargo de Suporte Definido!!", f"{cargo.mention} vai poder ver e responder os tickets (suporte e, se não houver um cargo específico, recrutamento também)!! 👹"))

    @commands.command(name="setcargorecrutamento")
    @commands.has_permissions(manage_guild=True)
    async def set_cargo_recrutamento(self, ctx: commands.Context, cargo: discord.Role):
        set_config_value(ctx.guild.id, "ticket_recrutamento_cargo_id", cargo.id)
        await ctx.send(embed=embed_ok("✅ Cargo de Recrutamento Definido!!", f"{cargo.mention} vai poder ver e responder os tickets de recrutamento!! 👹"))

    @commands.command(name="setticketimagens")
    @commands.has_permissions(manage_guild=True)
    async def set_ticket_imagens(self, ctx: commands.Context, url_grande: str, url_pequena: str = None):
        set_config_value(ctx.guild.id, "ticket_imagem_url", url_grande)
        if url_pequena:
            set_config_value(ctx.guild.id, "ticket_thumb_url", url_pequena)
        await ctx.send(embed=embed_ok(
            "✅ Imagens Atualizadas!!",
            "as próximas vezes que você mandar `m!ticketpainel` vão usar essas imagens novas!! 👹\n"
            "(útil se o link antigo expirar, já que links do CDN do Discord vencem depois de um tempo)"
        ))

    @commands.command(name="setlogtickets")
    @commands.has_permissions(manage_guild=True)
    async def set_log_tickets(self, ctx: commands.Context, canal: discord.TextChannel):
        set_config_value(ctx.guild.id, "ticket_log_channel_id", canal.id)
        await ctx.send(embed=embed_ok("✅ Log de Tickets Definido!!", f"vou registrar abertura, fechamento e reivindicação de TODOS os tickets (qualquer central) em {canal.mention}!! 📋👹"))


# ══════════════════════════════════════════════════════════════════
#  🐲  EVENTOS GLOBAIS DO BOT
# ══════════════════════════════════════════════════════════════════

@bot.event
async def on_ready():
    print(f"\n{'═'*52}")
    print("  👹  MONSTRÃO BOT — ONLINE")
    print(f"  Logado como: {bot.user} ({bot.user.id})")
    print(f"  Servidores: {len(bot.guilds)}")
    print(f"{'═'*52}\n")

    await bot.change_presence(
        activity=discord.Activity(type=discord.ActivityType.watching, name="a CSI de olho, sempre alerta 👹🔥")
    )

    for guild in bot.guilds:
        cfg = get_config(guild.id)
        ch = guild.get_channel(cfg.get("log_chat_id")) if cfg.get("log_chat_id") else None
        if ch:
            embed = discord.Embed(
                description=(
                    "```\n"
                    "╔══════════════════════════════════════╗\n"
                    "║        👹  MONSTRÃO BOT  🔥          ║\n"
                    "║          — v1.0  ONLINE —            ║\n"
                    "║      Bot Oficial da CSI               ║\n"
                    "╚══════════════════════════════════════╝\n"
                    "```"
                ),
                color=COR_ROXO, timestamp=datetime.now(timezone.utc)
            )
            embed.set_author(name="MONSTRÃO • Sistemas Iniciados", icon_url=bot.user.display_avatar.url)
            embed.add_field(name="✅ Módulos Ativos", inline=False, value=(
                "🎙️ VoiceMaster — Calls Temporárias\n"
                "📋 Logs de Voz — entradas/saídas de call\n"
                "📝 Logs de Chat — msgs editadas/apagadas\n"
                "👋 Boas-Vindas — recepção de membros\n"
                "💌 Log de Convites — quem convidou quem\n"
                "🎂 Aniversários — parabéns automático\n"
                "💬 Diálogo — aprendizado conversacional\n"
                "🪤 Armadilha — canal-isca contra contas hackeadas"
            ))
            embed.set_footer(text="👹 Monstrão Bot • use m!configinfo pra ver os canais")
            try:
                await ch.send(embed=embed)
            except Exception:
                pass


# ══════════════════════════════════════════════════════════════════
#  🕵️  INVESTIGAR — alerta de contas com o mesmo IP (funciona no PV do bot)
# ══════════════════════════════════════════════════════════════════
#
# Uso (no PV do bot ou em qualquer canal):   m!investigar <id> e <id>
#
# IMPORTANTE: o Discord NÃO entrega IP de ninguém pra bots, então o Monstrão não
# consegue verificar o IP sozinho. O comando funciona como um "alerta manual":
# quem tem permissão confirma por outro meio (ex.: sistema de verificação, log do
# jogo, etc.) e o bot posta o aviso no canal CANAL_INVESTIGAR_ID, deixando claro
# quem fez a denúncia.

@bot.command(name="investigar", aliases=["investigar_ip", "mesmoip"])
async def investigar(ctx: commands.Context, *, ids: str = ""):
    # acha o canal de alertas (e o servidor dele) mesmo se o comando veio do PV
    try:
        canal = bot.get_channel(CANAL_INVESTIGAR_ID) or await bot.fetch_channel(CANAL_INVESTIGAR_ID)
    except Exception:
        await ctx.send(embed=embed_erro("não consegui acessar o canal de alertas!! confere se eu tenho permissão lá 😢"))
        return
    guild = canal.guild

    # só quem tem "Gerenciar Servidor" no servidor do canal pode usar
    membro = guild.get_member(ctx.author.id)
    if membro is None:
        try:
            membro = await guild.fetch_member(ctx.author.id)
        except Exception:
            membro = None
    if membro is None or not (membro.guild_permissions.manage_guild or membro.guild_permissions.administrator):
        await ctx.send(embed=embed_erro("você não tem permissão pra usar esse comando!! 👹"))
        return

    # aceita "m!investigar 111 222" ou "m!investigar 111 e 222"
    encontrados = list(dict.fromkeys(re.findall(r"\d{15,20}", ids)))
    if len(encontrados) != 2:
        await ctx.send(embed=embed_erro("manda exatamente dois IDs!! ex: `m!investigar 123456789012345678 e 987654321098765432` 🕵️"))
        return
    id1, id2 = (int(x) for x in encontrados)

    async def _info(uid: int):
        user = None
        try:
            user = await bot.fetch_user(uid)
        except Exception:
            pass
        m = guild.get_member(uid)
        if user is None and m is None:
            return f"❌ não achei ninguém com o ID `{uid}`"
        u = m or user
        linhas = [
            f"{u.mention} (`{u.name}`)",
            f"ID: `{uid}`",
            f"Conta criada: <t:{int(u.created_at.timestamp())}:R>",
        ]
        if m and m.joined_at:
            linhas.append(f"Entrou na CSI: <t:{int(m.joined_at.timestamp())}:R>")
        else:
            linhas.append("Não está no servidor")
        return "\n".join(linhas)

    info1, info2 = await _info(id1), await _info(id2)

    e = discord.Embed(
        title="🚨 Alerta — Contas com o Mesmo IP",
        description=(
            f"<@{id1}> e <@{id2}> foram apontadas como **duas contas com o mesmo IP**!! 🕵️👹\n\n"
            f"investigação aberta por {ctx.author.mention} — a staff precisa dar uma olhada nisso!!"
        ),
        color=COR_ERRO, timestamp=datetime.now(timezone.utc),
    )
    e.add_field(name="👤 Conta 1", value=info1, inline=True)
    e.add_field(name="👤 Conta 2", value=info2, inline=True)
    e.add_field(name="🕵️ Denunciado por", value=f"{ctx.author.mention} (`{ctx.author.id}`)", inline=False)
    e.set_footer(text="👹 Monstrão • Investigação (IP informado pela staff, não verificado pelo bot)")

    try:
        await canal.send(embed=e)
    except Exception:
        await ctx.send(embed=embed_erro("não consegui mandar o alerta no canal!! confere minhas permissões lá 😢"))
        return
    await ctx.send(embed=embed_ok("🕵️ Alerta Enviado!!", f"avisei em {canal.mention} sobre `{id1}` e `{id2}`!! 👹🔥"))


# ══════════════════════════════════════════════════════════════════
#  🕵️  CALLS PRIVADAS — quem fica, quanto tempo e em qual call
# ══════════════════════════════════════════════════════════════════

class PrivadoCog(commands.Cog, name="MonstraoPrivado"):
    """👹 Monitora o tempo que cada membro passa nas calls privadas."""

    LINHAS_POR_EMBED = 15      # membros por embed no m!privadotodos
    HISTORICO_MAX = 20         # sessões guardadas por pessoa

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # (guild_id, user_id) -> {"canal": id, "inicio": ts real, "cursor": ts do último salvamento}
        self.sessoes: dict[tuple[int, int], dict] = {}
        self._seeded = False
        self.salvar_periodico.start()

    def cog_unload(self):
        self.salvar_periodico.cancel()
        try:
            self._flush()
        except Exception as ex:
            print(f"[privado] falha ao salvar no desligamento: {ex!r}")

    # ── helpers de dados ──────────────────────────

    @staticmethod
    def _agora() -> float:
        return datetime.now(timezone.utc).timestamp()

    @staticmethod
    def _user(todos: dict, gid: int, uid: int) -> dict:
        g = todos.setdefault(str(gid), {})
        u = g.setdefault(str(uid), {})
        u.setdefault("canais", {})        # canal_id -> segundos
        u.setdefault("sessoes", 0)
        u.setdefault("maior", 0)          # maior sessão (segundos)
        u.setdefault("ultima_saida", None)
        u.setdefault("historico", [])     # [{"canal", "inicio", "dur"}]
        return u

    def _somar(self, todos: dict, gid: int, uid: int, canal_id: int, segundos: float):
        if segundos <= 0:
            return
        u = self._user(todos, gid, uid)
        k = str(canal_id)
        u["canais"][k] = u["canais"].get(k, 0) + segundos

    # ── contagem ──────────────────────────────────

    def _abrir(self, gid: int, uid: int, canal_id: int, agora: float):
        self.sessoes[(gid, uid)] = {"canal": canal_id, "inicio": agora, "cursor": agora}
        todos = _load(PRIVADO_FILE, {})
        self._user(todos, gid, uid)["sessoes"] += 1
        _save(PRIVADO_FILE, todos)

    def _fechar(self, gid: int, uid: int, agora: float):
        s = self.sessoes.pop((gid, uid), None)
        if not s:
            return
        todos = _load(PRIVADO_FILE, {})
        self._somar(todos, gid, uid, s["canal"], agora - s["cursor"])
        u = self._user(todos, gid, uid)
        duracao = max(0, agora - s["inicio"])
        u["maior"] = max(u["maior"], duracao)
        u["ultima_saida"] = agora
        u["historico"].append({"canal": s["canal"], "inicio": s["inicio"], "dur": duracao})
        u["historico"] = u["historico"][-self.HISTORICO_MAX:]
        _save(PRIVADO_FILE, todos)

    def _flush(self):
        """Grava o tempo acumulado de quem está em call privada agora (sem fechar a sessão)."""
        if not self.sessoes:
            return
        agora = self._agora()
        todos = _load(PRIVADO_FILE, {})
        for (gid, uid), s in self.sessoes.items():
            self._somar(todos, gid, uid, s["canal"], agora - s["cursor"])
            s["cursor"] = agora
        _save(PRIVADO_FILE, todos)

    def _semear(self):
        """Quando o bot liga, começa a contar quem já estava numa call privada."""
        agora = self._agora()
        for guild in self.bot.guilds:
            for cid in CALLS_PRIVADAS_IDS:
                vc = guild.get_channel(cid)
                if not vc:
                    continue
                for m in vc.members:
                    if not m.bot and (guild.id, m.id) not in self.sessoes:
                        self._abrir(guild.id, m.id, cid, agora)

    @commands.Cog.listener()
    async def on_ready(self):
        if not self._seeded:
            self._seeded = True
            self._semear()

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if member.bot:
            return
        antes = before.channel.id if before.channel and before.channel.id in CALLS_PRIVADAS_IDS else None
        depois = after.channel.id if after.channel and after.channel.id in CALLS_PRIVADAS_IDS else None
        if antes == depois:
            return   # mutou/desmutou/ligou câmera na mesma call, ou nenhuma é privada
        agora = self._agora()
        if antes:
            self._fechar(member.guild.id, member.id, agora)
        if depois:
            self._abrir(member.guild.id, member.id, depois, agora)

    @tasks.loop(seconds=60)
    async def salvar_periodico(self):
        try:
            self._flush()
        except Exception as ex:
            print(f"[privado] falha ao salvar tempo: {ex!r}")

    @salvar_periodico.before_loop
    async def before_salvar(self):
        await self.bot.wait_until_ready()
        if not self._seeded:
            self._seeded = True
            self._semear()

    # ── consulta (já somando a sessão em andamento) ──

    def _perfil(self, gid: int, uid: int):
        """Devolve um dict com os dados da pessoa, incluindo o tempo da sessão ao vivo.
        None se a pessoa nunca entrou em call privada."""
        todos = _load(PRIVADO_FILE, {})
        bruto = todos.get(str(gid), {}).get(str(uid))
        s = self.sessoes.get((gid, uid))
        if not bruto and not s:
            return None
        p = {
            "canais": dict((bruto or {}).get("canais", {})),
            "sessoes": (bruto or {}).get("sessoes", 0),
            "maior": (bruto or {}).get("maior", 0),
            "ultima_saida": (bruto or {}).get("ultima_saida"),
            "historico": list((bruto or {}).get("historico", [])),
            "ao_vivo": None,
        }
        if s:
            agora = self._agora()
            k = str(s["canal"])
            p["canais"][k] = p["canais"].get(k, 0) + max(0, agora - s["cursor"])
            p["maior"] = max(p["maior"], agora - s["inicio"])
            p["ao_vivo"] = s["canal"]
        p["total"] = sum(p["canais"].values())
        return p

    @staticmethod
    def _nome_canal(guild: discord.Guild, cid) -> str:
        ch = guild.get_channel(int(cid))
        return ch.mention if ch else f"`{cid}`"

    # ── comandos ──────────────────────────────────

    @commands.command(name="privado")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def privado(self, ctx: commands.Context, usuario: discord.User = None):
        if usuario is None:
            await ctx.send(embed=embed_erro("marca a pessoa!! ex: `m!privado @fulano` 🕵️"))
            return

        p = self._perfil(ctx.guild.id, usuario.id)
        if not p or p["total"] < 1:
            await ctx.send(embed=embed_info(
                "🕵️ Calls Privadas",
                f"{usuario.mention} ainda não ficou em nenhuma call privada desde que comecei a monitorar!! 👹",
                cor=COR_ROXO,
            ))
            return

        e = discord.Embed(
            title=f"🕵️ Calls Privadas — {usuario.display_name}",
            color=COR_LARANJA, timestamp=datetime.now(timezone.utc),
        )
        e.set_thumbnail(url=usuario.display_avatar.url)
        e.add_field(name="⏱️ Tempo total", value=f"`{_fmt_tempo_call(p['total'])}`", inline=True)
        e.add_field(name="🔁 Sessões", value=f"`{p['sessoes']}`", inline=True)
        e.add_field(name="🏅 Maior sessão", value=f"`{_fmt_tempo_call(p['maior'])}`", inline=True)

        if p["ao_vivo"]:
            agora_txt = f"🔊 {self._nome_canal(ctx.guild, p['ao_vivo'])}"
        else:
            agora_txt = "não"
        e.add_field(name="📍 Em call privada agora", value=agora_txt, inline=True)
        if p["ultima_saida"]:
            e.add_field(name="🚪 Última saída", value=f"<t:{int(p['ultima_saida'])}:R>", inline=True)

        por_call = sorted(p["canais"].items(), key=lambda kv: -kv[1])
        linhas = []
        for cid, seg in por_call:
            pct = (seg / p["total"] * 100) if p["total"] else 0
            linhas.append(f"{self._nome_canal(ctx.guild, cid)} — `{_fmt_tempo_call(seg)}` ({pct:.0f}%)")
        e.add_field(name="🎙️ Tempo por call", value="\n".join(linhas)[:1000] or "—", inline=False)

        if p["historico"]:
            ult = []
            for h in reversed(p["historico"][-5:]):
                ult.append(
                    f"• {self._nome_canal(ctx.guild, h['canal'])} — `{_fmt_tempo_call(h['dur'])}` — <t:{int(h['inicio'])}:R>"
                )
            e.add_field(name="🕒 Últimas sessões", value="\n".join(ult)[:1000], inline=False)

        e.set_footer(text="👹 Monstrão • Monitoramento de Calls Privadas")
        await ctx.send(embed=e)

    @commands.command(name="privadotodos")
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def privado_todos(self, ctx: commands.Context):
        todos = _load(PRIVADO_FILE, {})
        uids = {int(u) for u in todos.get(str(ctx.guild.id), {})}
        uids |= {uid for (gid, uid) in self.sessoes if gid == ctx.guild.id}

        perfis = []
        for uid in uids:
            p = self._perfil(ctx.guild.id, uid)
            if p and p["total"] >= 1:
                perfis.append((uid, p))
        perfis.sort(key=lambda x: -x[1]["total"])

        if not perfis:
            await ctx.send(embed=embed_info(
                "🕵️ Calls Privadas",
                "ninguém ficou em call privada desde que comecei a monitorar!! 👹",
                cor=COR_ROXO,
            ))
            return

        soma = sum(p["total"] for _u, p in perfis)
        em_call = sum(1 for _u, p in perfis if p["ao_vivo"])
        medalhas = ["🥇", "🥈", "🥉"]

        blocos = [perfis[i:i + self.LINHAS_POR_EMBED] for i in range(0, len(perfis), self.LINHAS_POR_EMBED)]
        embeds = []
        for n, bloco in enumerate(blocos):
            linhas = []
            for j, (uid, p) in enumerate(bloco):
                pos = n * self.LINHAS_POR_EMBED + j
                marca = medalhas[pos] if pos < 3 else f"**{pos + 1}º**"
                vivo = " 🔊" if p["ao_vivo"] else ""
                linhas.append(
                    f"{marca} <@{uid}> — `{_fmt_tempo_call(p['total'])}` • {p['sessoes']} sessão(ões){vivo}"
                )
                por_call = sorted(p["canais"].items(), key=lambda kv: -kv[1])
                detalhe = " • ".join(
                    f"{self._nome_canal(ctx.guild, cid)} `{_fmt_tempo_call(seg)}`" for cid, seg in por_call
                )
                linhas.append(f"-# {detalhe}")

            e = discord.Embed(
                title="🕵️ Calls Privadas — Todos" + (f" ({n + 1}/{len(blocos)})" if len(blocos) > 1 else ""),
                description="\n".join(linhas),
                color=COR_LARANJA, timestamp=datetime.now(timezone.utc),
            )
            if n == 0:
                e.add_field(name="👥 Pessoas", value=f"`{len(perfis)}`", inline=True)
                e.add_field(name="⏱️ Tempo somado", value=f"`{_fmt_tempo_call(soma)}`", inline=True)
                e.add_field(name="🔊 Em call agora", value=f"`{em_call}`", inline=True)
            e.set_footer(text="👹 Monstrão • 🔊 = está em call privada agora")
            embeds.append(e)

        for i in range(0, len(embeds), 10):   # limite do Discord: 10 embeds por mensagem
            await ctx.send(embeds=embeds[i:i + 10])

    async def cog_command_error(self, ctx: commands.Context, error: commands.CommandError):
        if isinstance(error, commands.MissingPermissions):
            await ctx.send(embed=embed_erro("só quem tem **Gerenciar Servidor** pode usar isso!! 👹"))
        elif isinstance(error, (commands.BadArgument, commands.UserNotFound)):
            await ctx.send(embed=embed_erro("não achei essa pessoa!! marca ela ou manda o ID certinho 🕵️"))
        elif isinstance(error, commands.NoPrivateMessage):
            pass
        else:
            raise error


# ══════════════════════════════════════════════════════════════════
#  📜  LISTA — quem usou "m!lista @nome" no canal da lista
# ══════════════════════════════════════════════════════════════════
#
# • No canal LISTA_CANAL_ID, qualquer pessoa manda:  m!lista @fulano
#   → o Monstrão salva quem mandou + o que ela colocou, e reage com ✅
# • O criador (CRIADOR_IDS) manda  m!lista  (sem nada depois), em qualquer canal
#   → aparece a lista de quem usou, e do lado há quanto tempo cada um
#     está no servidor.

LISTA_CANAL_ID = 1565392716521541653
LISTA_FILE = os.path.join(DATA_DIR, "monstrao_lista.json")

# IDs que podem VER a lista (além do dono do bot no Discord)
CRIADOR_IDS: set = {769951556388257812}

LISTA_POR_EMBED = 15


def _fmt_tempo_servidor(entrou_em) -> str:
    """'1a 2m 5d' (anos / meses / dias) ou 'hoje' / 'Xh' pra quem acabou de entrar."""
    if not entrou_em:
        return "?"
    delta = datetime.now(timezone.utc) - entrou_em
    dias = delta.days
    if dias < 1:
        horas = int(delta.total_seconds() // 3600)
        return f"{horas}h" if horas else "agora há pouco"
    anos, resto = divmod(dias, 365)
    meses, d = divmod(resto, 30)
    partes = []
    if anos:
        partes.append(f"{anos}a")
    if meses:
        partes.append(f"{meses}m")
    if d or not partes:
        partes.append(f"{d}d")
    return " ".join(partes)


class ListaCog(commands.Cog, name="MonstraoLista"):
    """👹 Registra quem usa m!lista no canal da lista."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot

    def _entradas(self, guild_id: int) -> list:
        return _load(LISTA_FILE, {}).get(str(guild_id), [])

    def _salvar_entrada(self, guild_id: int, entrada: dict) -> int:
        todos = _load(LISTA_FILE, {})
        lista = todos.setdefault(str(guild_id), [])
        lista.append(entrada)
        _save(LISTA_FILE, todos)
        return len(lista)

    async def _eh_criador(self, user: discord.abc.User) -> bool:
        if user.id in CRIADOR_IDS:
            return True
        try:
            return await self.bot.is_owner(user)
        except Exception:
            return False

    @commands.command(name="lista")
    @commands.guild_only()
    async def lista(self, ctx: commands.Context, *, texto: str = None):
        # ── Com texto: registra (só no canal da lista) ──
        if texto and texto.strip():
            if ctx.channel.id != LISTA_CANAL_ID:
                return   # fora do canal da lista, ignora
            self._salvar_entrada(ctx.guild.id, {
                "autor": ctx.author.id,
                "texto": texto.strip()[:200],
                "quando": datetime.now(timezone.utc).isoformat(),
            })
            try:
                await ctx.message.add_reaction("✅")
            except Exception:
                pass
            return

        # ── Sem texto: só o criador vê a lista ──
        if not await self._eh_criador(ctx.author):
            if ctx.channel.id == LISTA_CANAL_ID:
                await ctx.send(embed=embed_erro("use assim: `m!lista @nome` 👹"), delete_after=8)
            return

        entradas = self._entradas(ctx.guild.id)
        if not entradas:
            await ctx.send(embed=embed_info("📜 Lista", "ninguém usou o `m!lista` ainda!! 👹"))
            return

        # agrupa por pessoa (ordem de quem apareceu primeiro)
        por_autor: dict = {}
        for ent in entradas:
            por_autor.setdefault(ent["autor"], []).append(ent)

        linhas = []
        for n, (uid, ents) in enumerate(por_autor.items(), start=1):
            membro = ctx.guild.get_member(uid)
            if membro and membro.joined_at:
                tempo = f"no servidor há **{_fmt_tempo_servidor(membro.joined_at)}**"
            else:
                tempo = "**saiu do servidor**"
            colocou = " • ".join(discord.utils.escape_markdown(e["texto"][:60]) for e in ents[-3:])
            extra = f" (+{len(ents) - 3})" if len(ents) > 3 else ""
            linhas.append(f"**{n}.** <@{uid}> — {tempo}\n-# colocou: {colocou}{extra}")

        blocos = [linhas[i:i + LISTA_POR_EMBED] for i in range(0, len(linhas), LISTA_POR_EMBED)]
        embeds = []
        for i, bloco in enumerate(blocos):
            e = discord.Embed(
                title="📜 Lista" + (f" ({i + 1}/{len(blocos)})" if len(blocos) > 1 else ""),
                description="\n".join(bloco),
                color=COR_LARANJA, timestamp=datetime.now(timezone.utc),
            )
            if i == 0:
                e.add_field(name="👥 Pessoas na lista", value=f"`{len(por_autor)}`", inline=True)
                e.add_field(name="📝 Registros", value=f"`{len(entradas)}`", inline=True)
            e.set_footer(text="👹 Monstrão • Lista")
            embeds.append(e)

        for i in range(0, len(embeds), 10):
            await ctx.send(embeds=embeds[i:i + 10])


# ══════════════════════════════════════════════════════════════════
#  🧰  BAÚ MISTERIOSO — m!bau (funciona no PV do bot)
# ══════════════════════════════════════════════════════════════════
#
# • Você manda  m!bau  no PV do Monstrão
#   → ele lança no canal CANAL_BAU_ID uma mensagem misteriosa com a imagem do baú
#     e um botão embaixo.
# • O PRIMEIRO que clicar no botão leva: o baú abre, o botão trava e aparece
#   "Você achou um tesouro em robux!!" com o gif.

CANAL_BAU_ID = 1499002824627847299
CARGO_BAU_ID = 1522444449651626024   # Membro da CSI — só quem tem esse cargo consegue abrir o baú
IMAGEM_BAU_URL = "https://cdn.discordapp.com/attachments/926913851172204577/1570906451348689026/file_00000000e360820e96f6e9d2a7228694.png?ex=6af8cc24&is=6af77aa4&hm=c7e245bc4fbfa54b6500acff77180439dcd490d5506c3f0d241a8ff7e579b31b"
GIF_BAU_URL = "https://cdn.discordapp.com/attachments/926913851172204577/1570906444528754819/1794603646746.gif?ex=6af8cc22&is=6af77aa2&hm=4c55a47898d1da8c4937f4670100b383eab30505da8c20504f0a1ba02841fce9"

# Baús que já foram levados (id da mensagem). Evita que dois cliquem "ao mesmo tempo".
_BAUS_ABERTOS: set = set()


class BauView(discord.ui.View):
    """Botão persistente do baú (continua funcionando depois de reiniciar o bot)."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Abrir o baú", emoji="🧰", style=discord.ButtonStyle.green, custom_id="monstrao_bau_abrir")
    async def abrir(self, interaction: discord.Interaction, button: discord.ui.Button):
        msg_id = interaction.message.id

        # Só quem tem o cargo de Membro da CSI pode abrir o baú.
        # (checa ANTES de reservar o baú, pra um clique de quem não pode não "gastar" o prêmio)
        cargos_do_usuario = {r.id for r in getattr(interaction.user, "roles", [])}
        if CARGO_BAU_ID not in cargos_do_usuario:
            await interaction.response.send_message(
                embed=embed_erro(f"só quem é **Membro da CSI** (<@&{CARGO_BAU_ID}>) pode abrir esse baú!! 👹🔒"),
                ephemeral=True,
            )
            return

        # Tudo até o add() roda sem nenhum "await" no meio, então só UM clique passa.
        if msg_id in _BAUS_ABERTOS:
            await interaction.response.send_message(
                embed=embed_erro("alguém foi mais rápido e já levou esse baú!! 🥲🧰"), ephemeral=True
            )
            return
        _BAUS_ABERTOS.add(msg_id)

        # 1) trava o baú original (botão desativado + quem levou)
        original = interaction.message.embeds[0] if interaction.message.embeds else None
        e_aberto = discord.Embed(
            title="🔓 O baú foi aberto!!",
            description=f"{interaction.user.mention} foi o(a) mais rápido(a) e levou o tesouro!! 👹🔥",
            color=COR_DOURADO,
            timestamp=datetime.now(timezone.utc),
        )
        if original and original.image:
            e_aberto.set_image(url=original.image.url)
        e_aberto.set_footer(text="👹 Monstrão • CSI")

        view_travada = BauView()
        view_travada.abrir.disabled = True
        view_travada.abrir.label = "Baú aberto"
        view_travada.abrir.emoji = "🔓"
        view_travada.abrir.style = discord.ButtonStyle.gray

        try:
            await interaction.response.edit_message(embed=e_aberto, view=view_travada)
        except Exception as ex:
            print(f"[bau] falha ao travar o baú: {ex!r}")
            _BAUS_ABERTOS.discard(msg_id)
            return

        # 2) mensagem do prêmio, pública, com o gif
        e_premio = discord.Embed(
            title="💰 Você achou um tesouro em robux!!",
            description=(
                f"PARABÉNS, {interaction.user.mention}!! 🎉🔥\n\n"
                f"você foi o(a) primeiro(a) a abrir o baú do Monstrão e achou um **tesouro em robux**!! 👹💎"
            ),
            color=COR_OK,
            timestamp=datetime.now(timezone.utc),
        )
        e_premio.set_image(url=GIF_BAU_URL)
        e_premio.set_footer(text="👹 Monstrão • CSI")
        try:
            await interaction.followup.send(
                content=interaction.user.mention,
                embed=e_premio,
                allowed_mentions=discord.AllowedMentions(users=True),
            )
        except Exception as ex:
            print(f"[bau] falha ao enviar a mensagem do prêmio: {ex!r}")


@bot.command(name="bau", aliases=["baú"])
async def bau(ctx: commands.Context):
    """Lança o baú misterioso no canal CANAL_BAU_ID. Pode ser usado no PV do bot."""
    # só o criador (CRIADOR_IDS) ou o dono do bot no Discord
    autorizado = ctx.author.id in CRIADOR_IDS
    if not autorizado:
        try:
            autorizado = await bot.is_owner(ctx.author)
        except Exception:
            autorizado = False
    if not autorizado:
        await ctx.send(embed=embed_erro("só o criador do Monstrão pode soltar o baú!! 👹"))
        return

    try:
        canal = bot.get_channel(CANAL_BAU_ID) or await bot.fetch_channel(CANAL_BAU_ID)
    except Exception:
        await ctx.send(embed=embed_erro("não consegui acessar o canal do baú!! confere se eu tenho permissão lá 😢"))
        return

    e = discord.Embed(
        title="🧰 ??? Algo misterioso apareceu...",
        description=(
            "o Monstrão estava farejando por aí quando **esbarrou num baú misterioso**... 👀\n\n"
            "ninguém sabe o que tem dentro dele... pode ser nada, pode ser algo **MUITO** bom!! 💎🔥\n\n"
            "**seja o primeiro a abrir** e descubra o que o Monstrão encontrou!! 👹"
        ),
        color=COR_ROXO,
        timestamp=datetime.now(timezone.utc),
    )
    e.set_image(url=IMAGEM_BAU_URL)
    e.set_footer(text="👹 Monstrão • só o mais rápido leva!!")

    try:
        await canal.send(embed=e, view=BauView())
    except Exception as ex:
        print(f"[bau] falha ao enviar o baú: {ex!r}")
        await ctx.send(embed=embed_erro("não consegui mandar o baú no canal!! confere minhas permissões lá 😢"))
        return

    await ctx.send(embed=embed_ok("🧰 Baú Lançado!!", f"soltei o baú em {canal.mention}!! que vença o mais rápido!! 👹🔥"))


# ══════════════════════════════════════════════════════════════════
#  📋  COMANDOS GERAIS
# ══════════════════════════════════════════════════════════════════

@bot.command(name="help", aliases=["ajuda", "h"])
async def monstrao_help(ctx: commands.Context):
    embed = embed_info(
        "👹 Monstrão Bot — Ajuda",
        "e aí, guerreiro(a)!! sou o Monstrão, bot oficial da CSI!! olha tudo que eu sei fazer!! 🔥",
        cor=COR_ROXO
    )
    embed.add_field(name="🎙️ VoiceMaster (Calls)", inline=False, value=(
        "`m!vm setup [categoria]` — configura o lobby\n"
        "`m!vm reset [categoria]` — recria o lobby\n"
        "`m!vm setpainel #canal` — canal fixo do painel\n"
        "`m!vm info` — status do sistema\n"
        "*(use os botões do painel pra gerenciar sua call)*"
    ))
    embed.add_field(name="🏆 Ranking de Call", inline=False, value=(
        "`.vercallmembros` (ou `m!vercallmembros`) — top de quem mais ficou em call "
        "*(a mensagem some sozinha em 5 minutos)*\n"
        "`m!setrankingcall #canal` — troca o canal do **ranking fixo ao vivo**, que fica sempre no ar "
        "e se atualiza sozinho a cada minuto"
    ))
    embed.add_field(name="🕵️ Calls Privadas", inline=False, value=(
        "`m!privado @pessoa` — quanto tempo a pessoa ficou nas calls privadas, em qual call e as últimas sessões\n"
        "`m!privadotodos` — todo mundo que ficou em call privada e o tempo de cada um "
        "*(só staff com Gerenciar Servidor)*"
    ))
    embed.add_field(name="⚙️ Configuração", inline=False, value=(
        "`m!setlogvoz #canal` · `m!setlogchat #canal`\n"
        "`m!setwelcome #canal` · `m!setconvites #canal`\n"
        "`m!setaniversario #canal` · `m!setparceria #canal`\n"
        "`m!configinfo`"
    ))
    embed.add_field(name="💌 Convites", inline=False, value=(
        "o log de convites e o \"convidado por\" das boas-vindas são automáticos!!\n"
        "`m!convites [@pessoa]` — quantos convites alguém já tem"
    ))
    embed.add_field(name="🎂 Aniversários", inline=False, value=(
        "manda `DD/MM` no canal configurado pra registrar\n"
        "`m!meuniver [DD/MM]` · `m!proximosniver`"
    ))
    embed.add_field(name="🤝 Parcerias", inline=False, value=(
        "toda vez que o cargo de parceria é dado a alguém, eu já mando a mensagem "
        "com a imagem automaticamente no canal fixo de parcerias!!"
    ))
    embed.add_field(name="💬 Diálogo & Aprendizado", inline=False, value=(
        "`m!ensinar <gatilho> <resposta>` · `m!esquecer <gatilho>`\n"
        "`m!gatilhos` · `m!resposta <gatilho>` · `m!simular <texto>`"
    ))
    embed.add_field(name="🕵️ Investigação", inline=False, value=(
        "`m!investigar <id> e <id>` — (pode mandar no PV do bot) avisa no canal de alertas "
        "que duas contas foram apontadas como mesmo IP *(só staff com Gerenciar Servidor)*"
    ))
    embed.add_field(name="📜 Lista", inline=False, value=(
        "`m!lista @nome` — no canal da lista, registra o que você colocou\n"
        "`m!lista` (sem nada) — mostra quem usou e há quanto tempo está no servidor "
        "*(só o criador)*"
    ))
    embed.add_field(name="🚫 Moderação de Palavrões", inline=False, value=(
        "`m!palavrões on` / `m!palavrões off` — liga/desliga *(só staff com Gerenciar Servidor)*\n"
        "3 avisos (somem em 1 min) → no 4º palavrão ativa o castigo de **10 min**, "
        "e cada palavrão durante o castigo soma **+5 min**"
    ))
    embed.add_field(name="📋 Logs", inline=False, value="automático, assim que os canais forem configurados!!")
    embed.add_field(name="🎫 Tickets — Suporte & Recrutamento", inline=False, value=(
        "`m!ticketpainel [#canal]` — publica/atualiza o painel de suporte\n"
        "`m!ticketpainelrecrutamento [#canal]` — publica/atualiza o de recrutamento\n"
        "`m!setticketcategoria <categoria>` · `m!setcategoriarecrutamento <categoria>`\n"
        "`m!setcargosuporte @cargo` · `m!setcargorecrutamento @cargo`\n"
        "`m!setticketimagens <url_grande> [url_pequena]`\n"
        "`m!setlogtickets #canal` — canal que recebe o log detalhado de TODOS os tickets\n"
        "*(recrutamento manda a Ficha de Recrutamento automaticamente 10s depois de abrir, "
        "a opção Parceria manda a Ficha de Parceria, a opção Convidados manda a Ficha de Convidados, "
        "e os cargos fixos configurados podem ver, ser marcados e reivindicar esses tickets)*\n"
        "💌 **Correio Elegante** (opção do painel de suporte) abre um **tópico privado** — só quem abriu e o cargo do "
        "correio veem; quem clicar no ✅ no aviso assume; escrever `estou fechando aqui ok?` apaga o tópico em 5 min"
    ))
    embed.add_field(name="🆕 Tickets — Crie Suas Próprias Centrais!!", inline=False, value=(
        "`m!novacentral <chave> <Título> | <intro>` — cria uma central nova do zero\n"
        "`m!addtipoticket <chave> <tipo> <emoji> <Label> | <desc>` — adiciona uma opção\n"
        "`m!removertipoticket <chave> <tipo>` · `m!removercentral <chave>`\n"
        "`m!setcategoriaticket <chave> <categoria>` · `m!setcargoticket <chave> @cargo`\n"
        "`m!publicarcentral <chave> [#canal]` — publica/atualiza o painel\n"
        "`m!listarcentrais` — lista todas as centrais existentes\n"
        "*(todos os painéis sobem sozinhos quando o bot liga, sem duplicar — e todas as "
        "centrais, incluindo as suas customizadas, também caem no log de tickets)*"
    ))
    embed.set_footer(text="👹 Monstrão Bot • prefixo: m!")
    await ctx.send(embed=embed)


@bot.command(name="ping")
async def ping(ctx: commands.Context):
    latencia = round(bot.latency * 1000)
    cor = COR_OK if latencia < 100 else (COR_DOURADO if latencia < 200 else COR_ERRO)
    await ctx.send(embed=discord.Embed(title="🏓 Pong!!", description=f"latência: `{latencia}ms` 👹🔥", color=cor))


@bot.command(name="monstro", aliases=["monstrao"])
async def monstrao_info(ctx: commands.Context):
    embed = embed_info(
        "👹 Oi!! Sou o Monstrão!!",
        "o monstro oficial da CSI!! 🔥💪\n\n"
        "cuido das calls, guardo os logs, dou as boas-vindas e vou aprendendo a conversar com vocês aos poucos!! 👹\n\n"
        "manda `m!help` pra ver tudo que eu sei fazer!!",
        cor=COR_ROXO
    )
    await ctx.send(embed=embed)


# ══════════════════════════════════════════════════════════════════
#  🚫  MODERAÇÃO DE PALAVRÕES  (m!palavrões on / off)
# ══════════════════════════════════════════════════════════════════
#
#  Como funciona (por pessoa):
#    • 1º, 2º e 3º palavrão  → o Monstrão dá um AVISO (some sozinho em 1 minuto)
#    • 4º palavrão           → o castigo ATIVA: por 10 minutos todo palavrão
#                              que a pessoa falar é APAGADO
#    • palavrão durante o castigo → apaga e AUMENTA +5 minutos (e assim por diante)
#    • quando o tempo acaba  → o bot não avisa nada, só volta ao normal

PALAVROES_PROIBIDOS = [
    "puta", "puto", "putaria",
    "porra", "caralho", "carai", "krl", "kct",
    "merda", "bosta",
    "cu", "cuzão", "cuzao",
    "arrombado", "arrombada",
    "fdp", "filho da puta", "filha da puta",
    "desgraça", "desgracado", "desgraçada",
    "viado", "vtnc", "vsf",
    "vai se foder", "vai tomar no cu",
    "foda", "foder", "fodase", "foda-se", "fudido", "fudida",
    "cacete", "inferno", "pqp", "pnc",
    "buceta", "piroca", "rola",
    "corno", "corna", "babaca",
    "otário", "otaria", "idiota", "imbecil", "retardado",
    "vagabundo", "vagabunda", "lixo",
    "escroto", "escrota",
]

PALAVROES_AVISOS_MAX          = 3      # quantos avisos antes de ativar (o 4º palavrão ativa o castigo)
PALAVROES_AVISO_APAGA_EM      = 60     # segundos até o aviso do bot sumir (1 minuto)
PALAVROES_CASTIGO_INICIAL_MIN = 10     # minutos de castigo quando ativa
PALAVROES_CASTIGO_EXTRA_MIN   = 5      # minutos somados a cada palavrão durante o castigo
PALAVROES_APAGAR_NOS_AVISOS   = False  # True = também apaga a mensagem nos 3 primeiros avisos
PALAVROES_RESET_AVISOS_HORAS  = 24     # sem falar palavrão por esse tempo = avisos zerados

# troca de números/símbolos por letras ("p0rra", "m3rda", "put@")
_PALAVROES_LEET = str.maketrans({
    "0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "@": "a", "$": "s",
})


def _normalizar_palavrao(texto: str) -> str:
    """Minúsculo, sem acento, sem zero-width, leet destrinchado, símbolos viram espaço
    e letras repetidas viram uma só ('caralhooo' -> 'caralho')."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) not in ("Mn", "Cf"))
    texto = texto.translate(_PALAVROES_LEET)
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    texto = re.sub(r"([a-z0-9])\1+", r"\1", texto)
    return texto.strip()


_PALAVROES_NORMALIZADOS = sorted(
    {_normalizar_palavrao(p) for p in PALAVROES_PROIBIDOS if _normalizar_palavrao(p)},
    key=len, reverse=True,
)
# palavra inteira (não pega "curso", "computador"...), aceitando plural com "s"
_PALAVROES_REGEX = re.compile(
    r"(?<![a-z0-9])(?:" + "|".join(re.escape(p) for p in _PALAVROES_NORMALIZADOS) + r")s?(?![a-z0-9])"
)
# letras soltas separadas por espaço: "p u t a", "p.u.t.a"
_PALAVROES_LETRAS_SOLTAS = re.compile(r"(?<![a-z0-9])(?:[a-z0-9] ){2,}[a-z0-9](?![a-z0-9])")


def contem_palavrao(texto: str) -> bool:
    if not texto:
        return False
    # links, menções e emojis customizados não contam
    texto = re.sub(r"https?://\S+", " ", texto)
    texto = re.sub(r"<a?:\w+:\d+>|<[@#][&!]?\d+>", " ", texto)
    norm = _normalizar_palavrao(texto)
    if _PALAVROES_REGEX.search(norm):
        return True
    juntado = _PALAVROES_LETRAS_SOLTAS.sub(lambda m: m.group(0).replace(" ", ""), norm)
    return juntado != norm and bool(_PALAVROES_REGEX.search(juntado))


class ModeracaoCog(commands.Cog, name="MonstraoModeracao"):
    """👹 Apaga palavrões, dá avisos e aplica castigo progressivo."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._ativo: dict = {}     # guild_id -> bool (cache do on/off salvo no config)
        self._avisos: dict = {}    # (guild_id, user_id) -> {"n": int, "ultimo": datetime}
        self._castigos: dict = {}  # (guild_id, user_id) -> datetime (UTC) em que o castigo acaba

    # ───────────── estado on/off (salvo no monstrao_config.json) ─────────────

    def _esta_ativo(self, guild_id: int) -> bool:
        if guild_id not in self._ativo:
            self._ativo[guild_id] = bool(get_config(guild_id).get("palavroes_ativo", False))
        return self._ativo[guild_id]

    def _definir_ativo(self, guild_id: int, valor: bool) -> None:
        self._ativo[guild_id] = valor
        set_config_value(guild_id, "palavroes_ativo", valor)
        if not valor:  # desligou: zera avisos e castigos desse servidor
            self._avisos = {k: v for k, v in self._avisos.items() if k[0] != guild_id}
            self._castigos = {k: v for k, v in self._castigos.items() if k[0] != guild_id}

    # ───────────── comando ─────────────

    @commands.command(name="palavrões", aliases=["palavroes", "palavrão", "palavrao"])
    @commands.guild_only()
    @commands.has_permissions(manage_guild=True)
    async def palavroes_cmd(self, ctx: commands.Context, estado: str = None):
        estado = (estado or "").strip().lower()

        if estado in ("on", "ligar", "ligado", "ativar", "ativo"):
            self._definir_ativo(ctx.guild.id, True)
            await ctx.send(embed=embed_ok(
                "🚫 Moderação de Palavrões LIGADA!!",
                f"agora eu fico de olho em tudo!! 👹🔥\n\n"
                f"**1º ao {PALAVROES_AVISOS_MAX}º palavrão** → aviso (some em 1 minuto)\n"
                f"**{PALAVROES_AVISOS_MAX + 1}º palavrão** → castigo de **{PALAVROES_CASTIGO_INICIAL_MIN} min** "
                f"(palavrão fala = apagado)\n"
                f"**palavrão durante o castigo** → apago e somo **+{PALAVROES_CASTIGO_EXTRA_MIN} min**"
            ))
        elif estado in ("off", "desligar", "desligado", "desativar", "inativo"):
            self._definir_ativo(ctx.guild.id, False)
            await ctx.send(embed=embed_ok(
                "✅ Moderação de Palavrões DESLIGADA!!",
                "tá liberado o vocabulário colorido 😅 (avisos e castigos foram zerados)"
            ))
        else:
            status = "🟢 **ligada**" if self._esta_ativo(ctx.guild.id) else "🔴 **desligada**"
            await ctx.send(embed=embed_info(
                "🚫 Moderação de Palavrões",
                f"status: {status}\n\nuse `m!palavrões on` ou `m!palavrões off` 👹"
            ))

    # ───────────── ações do bot ─────────────

    async def _apagar(self, message: discord.Message) -> None:
        try:
            await message.delete()
        except discord.HTTPException:
            pass  # sem permissão ou já apagada

    async def _avisar(self, canal: discord.abc.Messageable, texto: str) -> None:
        try:
            await canal.send(texto, delete_after=PALAVROES_AVISO_APAGA_EM)
        except discord.HTTPException:
            pass

    # ───────────── lógica principal ─────────────

    async def _checar(self, message: discord.Message) -> None:
        if message.author.bot or not message.guild:
            return
        gid = message.guild.id
        if not self._esta_ativo(gid):
            return
        if not contem_palavrao(message.content):
            return

        # nunca pune o próprio comando de ligar/desligar
        if message.content.startswith(tuple(PREFIXOS)):
            ctx = await self.bot.get_context(message)
            if ctx.command and ctx.command.name == "palavrões":
                return

        chave = (gid, message.author.id)
        agora = datetime.now(timezone.utc)
        autor = message.author.mention

        # castigo que já acabou: limpa em silêncio (o bot não avisa)
        fim = self._castigos.get(chave)
        if fim and agora >= fim:
            self._castigos.pop(chave, None)
            self._avisos.pop(chave, None)
            fim = None

        # ── castigo ativo: apaga e aumenta o tempo ──
        if fim:
            await self._apagar(message)
            fim = fim + timedelta(minutes=PALAVROES_CASTIGO_EXTRA_MIN)
            self._castigos[chave] = fim
            await self._avisar(
                message.channel,
                f"{autor} insistiu, né?? 😤 apaguei de novo e o castigo aumentou "
                f"**+{PALAVROES_CASTIGO_EXTRA_MIN} min**!! termina <t:{int(fim.timestamp())}:R> 👹"
            )
            return

        # ── fase de avisos ──
        dados = self._avisos.get(chave)
        if dados and agora - dados["ultimo"] > timedelta(hours=PALAVROES_RESET_AVISOS_HORAS):
            dados = None
        n = (dados["n"] if dados else 0) + 1

        if n <= PALAVROES_AVISOS_MAX:
            self._avisos[chave] = {"n": n, "ultimo": agora}
            if PALAVROES_APAGAR_NOS_AVISOS:
                await self._apagar(message)
            restam = PALAVROES_AVISOS_MAX - n
            extra = (
                f"ainda tem **{restam}** aviso(s) antes do castigo!!"
                if restam > 0 else
                "**esse foi o último aviso!!** o próximo ativa o castigo 😈"
            )
            await self._avisar(
                message.channel,
                f"{autor} ei, guerreiro(a)!! sem palavrão aqui na CSI!! 👹🚫\n"
                f"⚠️ **aviso {n}/{PALAVROES_AVISOS_MAX}** — {extra}"
            )
            return

        # ── 4º palavrão: ATIVA o castigo ──
        self._avisos.pop(chave, None)
        fim = agora + timedelta(minutes=PALAVROES_CASTIGO_INICIAL_MIN)
        self._castigos[chave] = fim
        await self._apagar(message)
        await self._avisar(
            message.channel,
            f"{autor} estourou os {PALAVROES_AVISOS_MAX} avisos!! 🔥👹\n"
            f"⛔ castigo ativado por **{PALAVROES_CASTIGO_INICIAL_MIN} minutos** — "
            f"todo palavrão seu vai sumir, e se insistir eu somo **+{PALAVROES_CASTIGO_EXTRA_MIN} min**!! "
            f"termina <t:{int(fim.timestamp())}:R>"
        )

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        await self._checar(message)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message):
        # pega quem edita a mensagem pra colocar o palavrão depois
        if before.content == after.content:
            return
        await self._checar(after)


# ══════════════════════════════════════════════════════════════════
#  🪤  ARMADILHA — CANAL-ISCA CONTRA CONTAS HACKEADAS
# ══════════════════════════════════════════════════════════════════
#
#  Como funciona:
#    • ao ligar, o Monstrão publica (ou atualiza) o aviso fixo no canal armadilha
#    • o bot guarda (só em memória) os ids das mensagens de cada pessoa dos últimos minutos
#    • se alguém falar no canal armadilha:
#        1) mute de 24h  2) apaga tudo que a pessoa mandou nos últimos 5 min em QUALQUER canal
#        3) DM avisando pra falar com a staff  4) avisa no próprio canal quem caiu
#
#  Permissões que o bot precisa: Moderar Membros, Gerenciar Mensagens,
#  Ver Canais + Ler Histórico (em todos os canais) e o cargo dele precisa estar
#  ACIMA do cargo mais alto de quem for punido. Administradores não podem ser mutados
#  pelo Discord — nesse caso o bot só apaga a mensagem do canal e avisa que não deu.

class ArmadilhaCog(commands.Cog, name="MonstraoArmadilha"):
    """🪤 Canal-isca: castiga quem manda mensagem no canal armadilha."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # (guild_id, user_id) -> deque[(channel_id, message_id, datetime UTC)]
        self._msgs: dict = {}
        # (guild_id, user_id) -> datetime em que a pessoa caiu (evita punir 2x em sequência)
        self._pegos: dict = {}
        self._painel_publicado = False

    async def cog_load(self):
        self._limpar_memoria.start()

    def cog_unload(self):
        self._limpar_memoria.cancel()

    # ───────────── memória das mensagens recentes ─────────────

    def _registrar(self, message: discord.Message) -> None:
        chave = (message.guild.id, message.author.id)
        fila = self._msgs.get(chave)
        if fila is None:
            fila = deque(maxlen=ARMADILHA_MAX_MSGS_RASTREADAS)
            self._msgs[chave] = fila
        fila.append((message.channel.id, message.id, message.created_at))

    @tasks.loop(minutes=1)
    async def _limpar_memoria(self):
        agora = datetime.now(timezone.utc)
        corte = agora - timedelta(minutes=ARMADILHA_JANELA_MIN + 1)
        for chave in list(self._msgs):
            fila = self._msgs[chave]
            while fila and fila[0][2] < corte:
                fila.popleft()
            if not fila:
                del self._msgs[chave]
        for chave, quando in list(self._pegos.items()):
            if (agora - quando).total_seconds() > ARMADILHA_COOLDOWN_SEG:
                del self._pegos[chave]

    # ───────────── aviso fixo do canal (publica ao ligar) ─────────────

    def _embed_painel(self) -> discord.Embed:
        e = discord.Embed(
            title="🪤👹 Não manda mensagem nesse canal!!",
            description=(
                "quem mandar **qualquer mensagem** aqui vai ser **castigado automaticamente**!! 🔥\n\n"
                "esse canal é uma **armadilha** pra pegar contas hackeadas ou comprometidas!! "
                "normalmente elas mandam mensagens em massa em todos os canais do servidor ao mesmo tempo, "
                "e quando uma delas cai aqui, eu entro em ação!! 👹\n\n"
                f"⛔ a pessoa leva **mute de {ARMADILHA_MUTE_HORAS} horas**\n"
                f"🧹 eu apago tudo que ela mandou em **qualquer canal** nos últimos **{ARMADILHA_JANELA_MIN} minutos**\n"
                "📩 aviso ela no privado pra falar com a staff\n\n"
                "se você caiu aqui sem querer, calma!! é só chamar a staff da CSI pra tirar o mute, "
                "guerreiro(a)!! 💚"
            ),
            color=COR_ERRO,
        )
        e.set_thumbnail(url=IMAGEM_ARMADILHA_URL)
        e.set_footer(text=ARMADILHA_MARCA)
        return e

    async def _publicar_painel(self, guild: discord.Guild) -> None:
        canal = guild.get_channel(CANAL_ARMADILHA_ID)
        if canal is None:
            return  # esse canal é de outro servidor
        embed = self._embed_painel()

        msg = None
        # 1) tenta achar pelo id salvo (não duplica o painel a cada reinício)
        msg_id = get_config(guild.id).get("armadilha_painel_msg_id")
        if msg_id:
            try:
                msg = await canal.fetch_message(int(msg_id))
            except discord.HTTPException:
                msg = None
        # 2) senão procura no histórico recente pelo rodapé
        if msg is None:
            try:
                async for m in canal.history(limit=50):
                    if (
                        m.author.id == self.bot.user.id and m.embeds
                        and m.embeds[0].footer and m.embeds[0].footer.text == ARMADILHA_MARCA
                    ):
                        msg = m
                        break
            except discord.HTTPException:
                pass

        try:
            if msg is not None:
                await msg.edit(embed=embed)
            else:
                msg = await canal.send(embed=embed)
            set_config_value(guild.id, "armadilha_painel_msg_id", msg.id)
        except discord.HTTPException as ex:
            print(f"⚠️ Armadilha: não consegui publicar o aviso no canal {CANAL_ARMADILHA_ID}: {ex}")

    @commands.Cog.listener()
    async def on_ready(self):
        # roda só uma vez por processo (o discord.py chama on_ready de novo após reconexões)
        if self._painel_publicado:
            return
        self._painel_publicado = True
        for guild in self.bot.guilds:
            await self._publicar_painel(guild)

    # ───────────── detecção ─────────────

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not message.guild or message.author.bot or message.webhook_id:
            return
        self._registrar(message)
        if message.channel.id != CANAL_ARMADILHA_ID:
            return
        await self._cair_na_armadilha(message)

    # ───────────── ações ─────────────

    async def _apagar_no_canal(self, canal, ids: list) -> int:
        """Apaga as mensagens `ids` de um canal. Retorna quantas foram apagadas."""
        apagadas = 0
        for i in range(0, len(ids), 100):
            lote = ids[i:i + 100]
            try:
                if len(lote) == 1:
                    await canal.get_partial_message(lote[0]).delete()
                else:
                    await canal.delete_messages([discord.Object(id=x) for x in lote])
                apagadas += len(lote)
            except discord.Forbidden:
                break  # sem permissão nesse canal: não adianta insistir
            except discord.NotFound:
                continue
            except discord.HTTPException:
                # bulk falhou (ex.: msg velha demais) → tenta uma por uma
                for x in lote:
                    try:
                        await canal.get_partial_message(x).delete()
                        apagadas += 1
                    except discord.HTTPException:
                        pass
        return apagadas

    async def _apagar_mensagens(self, guild: discord.Guild, alvos: dict) -> tuple:
        """alvos: {channel_id: {message_ids}}. Retorna (total_apagado, canais_com_apagadas)."""
        tarefas = []
        for cid, ids in alvos.items():
            canal = guild.get_channel_or_thread(cid)
            if canal is None or not hasattr(canal, "get_partial_message"):
                continue
            tarefas.append(self._apagar_no_canal(canal, list(ids)))
        resultados = await asyncio.gather(*tarefas, return_exceptions=True)
        contagens = [r for r in resultados if isinstance(r, int)]
        return sum(contagens), sum(1 for r in contagens if r > 0)

    async def _cair_na_armadilha(self, message: discord.Message) -> None:
        guild = message.guild
        membro = message.author
        if not isinstance(membro, discord.Member):
            membro = guild.get_member(membro.id)
            if membro is None:
                try:
                    membro = await guild.fetch_member(message.author.id)
                except discord.HTTPException:
                    await self._apagar_no_canal(message.channel, [message.id])
                    return

        chave = (guild.id, membro.id)
        agora = datetime.now(timezone.utc)

        # quem manda várias de uma vez: a 1ª msg faz a punição, as outras só somem
        ultimo = self._pegos.get(chave)
        if ultimo and (agora - ultimo).total_seconds() < ARMADILHA_COOLDOWN_SEG:
            await self._apagar_no_canal(message.channel, [message.id])
            return
        self._pegos[chave] = agora

        # ── 1) MUTE primeiro (corta o spam o mais rápido possível) ──
        duracao = timedelta(hours=ARMADILHA_MUTE_HORAS)
        fim = agora + duracao
        mutado = False
        try:
            await membro.timeout(duracao, reason="🪤 Mandou mensagem no canal armadilha (possível conta hackeada)")
            mutado = True
        except discord.HTTPException as ex:
            print(f"⚠️ Armadilha: não consegui mutar {membro} ({membro.id}): {ex}")

        # ── 2) apaga mensagens ──
        # mutou → apaga tudo dos últimos 5 min (em qualquer canal) + a do canal armadilha
        # não conseguiu mutar → só apaga a mensagem do canal armadilha (não mexe no resto)
        alvos: dict = {message.channel.id: {message.id}}
        if mutado:
            limite = message.created_at - timedelta(minutes=ARMADILHA_JANELA_MIN)
            for cid, mid, quando in list(self._msgs.get(chave, ())):
                if quando >= limite:
                    alvos.setdefault(cid, set()).add(mid)
        self._msgs.pop(chave, None)
        total_apagadas, canais_limpos = await self._apagar_mensagens(guild, alvos)

        # ── 3) DM pra pessoa ──
        dm_ok = False
        if mutado:
            e_dm = discord.Embed(
                title="🪤 Ihh, você caiu na armadilha!!",
                description=(
                    f"e aí, **{membro.display_name}**!! você mandou uma mensagem no canal **armadilha** "
                    f"da **{guild.name}**, que serve pra pegar contas hackeadas. 👹\n\n"
                    f"⛔ por segurança você ficou **mutado por {ARMADILHA_MUTE_HORAS} horas** "
                    f"(termina <t:{int(fim.timestamp())}:R>)\n"
                    f"🧹 as mensagens que você mandou nos últimos **{ARMADILHA_JANELA_MIN} minutos** "
                    f"foram apagadas\n\n"
                    f"**se foi engano, ou se sua conta foi hackeada e você já recuperou, "
                    f"avise a staff** pra retirar o seu mute, guerreiro(a)!! 💚\n\n"
                    f"💡 se foi hackeada: troque a senha, ative a verificação em duas etapas e "
                    f"remova apps/sessões que você não reconhece."
                ),
                color=COR_ERRO, timestamp=datetime.now(timezone.utc),
            )
            e_dm.set_footer(text="👹 Monstrão • CSI")
            try:
                await membro.send(embed=e_dm)
                dm_ok = True
            except discord.HTTPException:
                dm_ok = False  # DM fechada / bloqueou o bot

        # ── 4) avisa no próprio canal armadilha ──
        if mutado:
            linhas = [
                f"{membro.mention} (`{membro}` • `{membro.id}`) mandou mensagem no canal armadilha!! 👹🔥\n",
                f"⛔ **mutado por {ARMADILHA_MUTE_HORAS}h** — termina <t:{int(fim.timestamp())}:R>",
                f"🧹 **{total_apagadas}** mensagem(ns) apagada(s) em **{canais_limpos}** canal(is) "
                f"(últimos {ARMADILHA_JANELA_MIN} min)",
                "📩 DM enviada avisando pra falar com a staff" if dm_ok
                else "📪 não consegui mandar DM (privado fechado)",
                "\n🛡️ **staff:** se foi engano, é só remover o castigo (timeout) dessa pessoa.",
            ]
            e = discord.Embed(title="🪤👹 Caiu na armadilha!!", description="\n".join(linhas),
                              color=COR_ERRO, timestamp=datetime.now(timezone.utc))
        else:
            e = discord.Embed(
                title="🪤⚠️ Caiu na armadilha, mas eu não consegui mutar!!",
                description=(
                    f"{membro.mention} (`{membro}` • `{membro.id}`) mandou mensagem no canal armadilha, "
                    f"mas eu **não consegui aplicar o mute** 😢\n\n"
                    f"provavelmente o cargo da pessoa é **maior que o meu** (ou ela é administradora). "
                    f"apaguei só a mensagem dela aqui.\n\n"
                    f"🛡️ **staff:** dá uma olhada nessa conta agora!!"
                ),
                color=COR_LARANJA, timestamp=datetime.now(timezone.utc),
            )
        e.set_thumbnail(url=membro.display_avatar.url)
        e.set_footer(text="👹 Monstrão • CSI")
        try:
            await message.channel.send(
                content=membro.mention, embed=e,
                allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False),
            )
        except discord.HTTPException:
            pass


# ══════════════════════════════════════════════════════════════════
#  💌  CORREIO ELEGANTE — tópicos privados
# ══════════════════════════════════════════════════════════════════

_CORREIO_CANAL_LOCK = asyncio.Lock()   # evita criar 2 canais-pai se dois cliques chegarem juntos


def _norm_texto(s: str) -> str:
    """minúsculo, sem acento e sem pontuação — 'Estou fechando aqui, ok?' -> 'estou fechando aqui ok'"""
    s = unicodedata.normalize("NFKD", (s or "").lower())
    s = "".join(c for c in s if not unicodedata.combining(c))
    s = re.sub(r"[^a-z0-9 ]+", " ", s)
    return " ".join(s.split())


def eh_topico_correio(canal) -> bool:
    """True se o canal é privado (Correio ou ARB)."""
    if not getattr(canal, "guild", None):
        return False
    info = _tickets_dados(canal.guild.id).get(str(canal.id))
    return bool(info and (info.get("tipo") == CORREIO_TIPO or info.get("central") == "arb"))


def _tem_cargo_correio(membro) -> bool:
    return any(r.id == CORREIO_CARGO_ID for r in getattr(membro, "roles", []))


async def _canal_ou_none(guild: discord.Guild, canal_id: int):
    canal = guild.get_channel_or_thread(canal_id)
    if canal:
        return canal
    try:
        return await guild.fetch_channel(canal_id)
    except Exception:
        return None


async def _achar_canal_correio(guild: discord.Guild):
    """Canal-pai onde os tópicos nascem. Se não existir, cria na categoria do correio.
    Todo mundo enxerga o canal, mas ninguém escreve nele nem cria tópico: os tópicos
    são privados e só o Monstrão consegue abrir."""
    async with _CORREIO_CANAL_LOCK:
        cid = get_config(guild.id).get("correio_canal_id")
        canal = guild.get_channel(cid) if cid else None
        if isinstance(canal, discord.TextChannel):
            return canal

        categoria = await _canal_ou_none(guild, CORREIO_CATEGORIA_ID)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(
                view_channel=True, read_message_history=True,
                send_messages=False, add_reactions=False,
                create_public_threads=False, create_private_threads=False,
                send_messages_in_threads=True,   # precisa ficar True: é o que deixa falar DENTRO do tópico
            ),
            guild.me: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, read_message_history=True,
                create_private_threads=True, send_messages_in_threads=True,
                manage_threads=True, embed_links=True, add_reactions=True,
            ),
        }
        canal = await guild.create_text_channel(
            CORREIO_CANAL_NOME,
            category=categoria if isinstance(categoria, discord.CategoryChannel) else None,
            overwrites=overwrites,
            topic="💌 Correio Elegante da CSI — os tópicos daqui são privados.",
            reason="Canal-pai dos tópicos do Correio Elegante",
        )
        set_config_value(guild.id, "correio_canal_id", canal.id)
        return canal


async def _adicionar_cargo_no_topico(topico: discord.Thread, cargo: discord.Role):
    """Põe, em segundo plano, todo mundo que tem o cargo dentro do tópico privado."""
    for m in list(cargo.members):
        if m.bot:
            continue
        try:
            await topico.add_user(m)
        except discord.HTTPException:
            pass
        await asyncio.sleep(0.4)   # folga pro rate limit


async def abrir_correio_elegante(interaction: discord.Interaction, central_key: str,
                                 central: dict, emoji: str, label: str):
    guild, member = interaction.guild, interaction.user
    await interaction.response.defer(ephemeral=True)   # criar tópico + avisos pode passar de 3s

    cargo = guild.get_role(CORREIO_CARGO_ID)
    if not cargo:
        await interaction.followup.send(embed=embed_erro("não achei o cargo do correio elegante!! avisa a staff!! 🤔"), ephemeral=True)
        return

    try:
        canal_pai = await _achar_canal_correio(guild)
    except discord.Forbidden:
        await interaction.followup.send(embed=embed_erro("sem permissão pra criar o canal do correio!! 😢"), ephemeral=True)
        return

    nome = f"correio-{member.name}"[:100]
    try:
        try:
            topico = await canal_pai.create_thread(
                name=nome, type=discord.ChannelType.private_thread, invitable=False,
                auto_archive_duration=10080, reason=f"Correio Elegante aberto por {member}",
            )
        except discord.Forbidden:
            raise
        except discord.HTTPException:   # servidor sem a duração de 7 dias liberada
            topico = await canal_pai.create_thread(
                name=nome, type=discord.ChannelType.private_thread, invitable=False,
                auto_archive_duration=1440, reason=f"Correio Elegante aberto por {member}",
            )
    except discord.HTTPException:
        await interaction.followup.send(embed=embed_erro("não consegui criar o tópico!! confere minhas permissões no canal do correio 😢"), ephemeral=True)
        return

    try:
        await topico.add_user(member)
    except discord.HTTPException:
        pass

    dados = _tickets_dados(guild.id)
    dados[str(topico.id)] = {
        "owner": member.id,
        "tipo": CORREIO_TIPO,
        "aberto": True,
        "central": central_key,
        "claimed_by": None,
        "topico": True,
        "aberto_em": datetime.now(timezone.utc).isoformat(),
        "fechar_em": None,
        "aviso_canal_id": None,
        "aviso_msg_id": None,
    }
    _tickets_salvar(guild.id, dados)

    # quem tem o cargo entra no tópico (em segundo plano, não segura o usuário)
    asyncio.create_task(_adicionar_cargo_no_topico(topico, cargo))

    # mensagem de abertura dentro do tópico (sem marcar o cargo)
    try:
        await topico.send(
            content=member.mention,
            embed=embed_info(
                f"{emoji} {label}",
                f"e aí, {member.mention}!! escreve aqui o seu correio elegante com calma que a equipe vai te responder!! 💚🦇\n\n"
                f"🔒 só você e a equipe do correio veem esse tópico.\n"
                f"🧹 quando terminar, escreve **estou fechando aqui ok?** e o tópico some em "
                f"{CORREIO_FECHAR_APOS_SEG // 60} minutos."
            ),
            allowed_mentions=discord.AllowedMentions(users=True, roles=False),
        )
    except Exception:
        pass

    # 📣 aviso pra equipe: alguém criou um tópico, quem vai responder?
    try:
        aviso_canal = await _canal_ou_none(guild, CORREIO_AVISO_CANAL_ID)
        if aviso_canal:
            aviso = await aviso_canal.send(
                content=cargo.mention if CORREIO_MARCAR_CARGO else None,
                embed=embed_info(
                    "💌 Novo Correio Elegante!!",
                    f"{member.mention} criou um tópico: {topico.mention}\n\n"
                    f"**quem vai responder?** clica no {CORREIO_EMOJI_ASSUMIR} aqui embaixo pra assumir!! 👹",
                    COR_VERDE,
                ),
                allowed_mentions=discord.AllowedMentions(users=True, roles=True),
            )
            await aviso.add_reaction(CORREIO_EMOJI_ASSUMIR)
            dados = _tickets_dados(guild.id)
            if str(topico.id) in dados:
                dados[str(topico.id)]["aviso_canal_id"] = aviso_canal.id
                dados[str(topico.id)]["aviso_msg_id"] = aviso.id
                _tickets_salvar(guild.id, dados)
    except Exception as ex:
        print(f"[correio] falha ao enviar aviso pra equipe: {ex!r}")

    await interaction.followup.send(
        embed=embed_ok("💌 Tópico Criado!!", f"seu correio elegante foi aberto em {topico.mention}!!"), ephemeral=True
    )


class CorreioCog(commands.Cog, name="MonstraoCorreio"):
    """💌 Assumir (✅), fechar por frase e apagar tópicos do Correio Elegante."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._lock = asyncio.Lock()
        self._fechar_pendentes.start()

    def cog_unload(self):
        self._fechar_pendentes.cancel()

    # ───────────── assumir com o ✅ ─────────────

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.channel_id != CORREIO_AVISO_CANAL_ID or not payload.guild_id:
            return
        if payload.user_id == self.bot.user.id or str(payload.emoji) != CORREIO_EMOJI_ASSUMIR:
            return
        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return
        membro = payload.member or guild.get_member(payload.user_id)
        if not membro or membro.bot:
            return

        async def _tirar_reacao():
            try:
                canal = await _canal_ou_none(guild, payload.channel_id)
                await canal.get_partial_message(payload.message_id).remove_reaction(payload.emoji, membro)
            except Exception:
                pass

        async with self._lock:
            dados = _tickets_dados(guild.id)
            topico_id = next((tid for tid, i in dados.items()
                              if i.get("tipo") == CORREIO_TIPO and i.get("aviso_msg_id") == payload.message_id), None)
            if not topico_id:
                return
            info = dados[topico_id]

            pode = _tem_cargo_correio(membro) or membro.guild_permissions.administrator
            if CORREIO_SO_CARGO_ASSUME and not pode:
                await _tirar_reacao()
                return
            if not info.get("aberto") or info.get("claimed_by"):
                await _tirar_reacao()    # já foi assumido por outra pessoa
                return

            info["claimed_by"] = membro.id
            dados[topico_id] = info
            _tickets_salvar(guild.id, dados)

        # fora do lock: mexe no tópico e na mensagem de aviso
        topico = await _canal_ou_none(guild, int(topico_id))
        if isinstance(topico, discord.Thread):
            try:
                if topico.archived:
                    await topico.edit(archived=False)
                await topico.add_user(membro)
                await topico.send(
                    embed=embed_ok("🙋 Assumido!!", f"{membro.mention} vai responder esse correio a partir de agora!! 👹🔥"),
                    allowed_mentions=discord.AllowedMentions(users=True, roles=False),
                )
            except Exception as ex:
                print(f"[correio] falha ao colocar {membro} no tópico: {ex!r}")

        try:
            canal = await _canal_ou_none(guild, payload.channel_id)
            msg = canal.get_partial_message(payload.message_id)
            await msg.edit(
                content=None,
                embed=embed_info(
                    "💌 Correio Elegante — Assumido!!",
                    f"{topico.mention if topico else 'tópico'} agora é de {membro.mention}!! 🙋\n"
                    f"*(só ele(a), quem criou e o cargo do correio veem o tópico)*",
                    COR_OK,
                ),
            )
            await msg.clear_reactions()
        except Exception:
            pass

        try:
            await log_ticket_evento(guild, embed_info(
                "🙋 Correio Elegante Assumido",
                f"{membro.mention} assumiu {topico.mention if topico else f'`{topico_id}`'} "
                f"(dono: <@{info['owner']}>) — conteúdo da conversa não é registrado.",
                COR_VERDE,
            ))
        except Exception:
            pass

    # ───────────── frase de fechar ─────────────

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild or not isinstance(message.channel, discord.Thread):
            return
        if CORREIO_FRASE_FECHAR not in _norm_texto(message.content):
            return

        guild, topico, autor = message.guild, message.channel, message.author
        async with self._lock:
            dados = _tickets_dados(guild.id)
            info = dados.get(str(topico.id))
            if not info or info.get("tipo") != CORREIO_TIPO or not info.get("aberto"):
                return
            if not (autor.id == info["owner"] or _tem_cargo_correio(autor)):
                return                      # só quem abriu e o cargo fecham
            if info.get("fechar_em"):
                return                      # já tem fechamento agendado
            fechar_em = datetime.now(timezone.utc) + timedelta(seconds=CORREIO_FECHAR_APOS_SEG)
            info["fechar_em"] = fechar_em.isoformat()
            info["fechar_por"] = autor.id
            dados[str(topico.id)] = info
            _tickets_salvar(guild.id, dados)

        try:
            await topico.send(embed=embed_info(
                "🧹 Fechando o Correio",
                f"valeu, {autor.mention}!! esse tópico vai sumir <t:{int(fechar_em.timestamp())}:R> 👹💚"
            ), allowed_mentions=discord.AllowedMentions(users=True, roles=False))
        except Exception:
            pass

    # ───────────── apaga quando o prazo vence ─────────────

    @tasks.loop(seconds=15)
    async def _fechar_pendentes(self):
        agora = datetime.now(timezone.utc)
        for guild in self.bot.guilds:
            for tid, info in list(_tickets_dados(guild.id).items()):
                if info.get("tipo") != CORREIO_TIPO or not info.get("aberto") or not info.get("fechar_em"):
                    continue
                try:
                    quando = datetime.fromisoformat(info["fechar_em"])
                except ValueError:
                    continue
                if quando <= agora:
                    await self._apagar_topico(guild, int(tid))

    @_fechar_pendentes.before_loop
    async def _antes_fechar(self):
        await self.bot.wait_until_ready()

    async def _apagar_topico(self, guild: discord.Guild, topico_id: int):
        dados = _tickets_dados(guild.id)
        info = dados.get(str(topico_id))
        if not info or not info.get("aberto"):
            return
        info["aberto"] = False
        info["fechado_por"] = info.get("fechar_por")
        info["fechado_em"] = datetime.now(timezone.utc).isoformat()
        dados[str(topico_id)] = info
        _tickets_salvar(guild.id, dados)

        # atualiza o aviso da equipe (se ainda existir)
        if info.get("aviso_canal_id") and info.get("aviso_msg_id"):
            try:
                canal = await _canal_ou_none(guild, info["aviso_canal_id"])
                await canal.get_partial_message(info["aviso_msg_id"]).edit(
                    content=None,
                    embed=embed_info("💌 Correio Elegante — Encerrado", f"o tópico de <@{info['owner']}> foi fechado e apagado 🧹", COR_ERRO),
                )
                await canal.get_partial_message(info["aviso_msg_id"]).clear_reactions()
            except Exception:
                pass

        try:
            topico = await _canal_ou_none(guild, topico_id)
            if topico:
                await topico.delete(reason="Correio Elegante fechado")
        except discord.NotFound:
            pass
        except Exception as ex:
            print(f"[correio] falha ao apagar tópico {topico_id}: {ex!r}")


# ══════════════════════════════════════════════════════════════════
#  🔍  MODO DE ANÁLISE — CANAL ESPECIAL + PONTE DE LÓGICA
# ══════════════════════════════════════════════════════════════════
#
#  Como funciona:
#    • no canal CANAL_ANALISE_ID, qualquer mensagem de uma pessoa coloca o
#      Monstrão em MODO DE ANÁLISE pra ela, por 10 minutos (mesmo timer do castigo)
#    • durante o modo de análise ele faz VÁRIOS TIPOS de interação a cada mensagem
#      (reações, "analisando..." que vira resultado, mini-relatório, comentários)
#    • falar "pare" no canal encerra o modo de análise de quem falou
#    • quando os 10 minutos acabam o bot NÃO avisa nada (igual ao castigo);
#      a próxima mensagem da pessoa abre um novo modo de análise
#    • frase mágica (em qualquer canal):
#          "Monstrão, conecte sua ponte de lógica aqui ok"
#      → ele responde, manda 3 linhas de letras e números tipo código
#        e depois diz "concluído."
#
#  COLE este bloco no monstrao_bot.py (antes da seção 🚀 INICIALIZAÇÃO) e adicione
#  na _main():   await bot.add_cog(AnaliseCog(bot))

CANAL_ANALISE_ID        = 1581262509506306178
ANALISE_DURACAO_MIN     = 10     # minutos do modo de análise (por pessoa)
ANALISE_CHANCE_RESPOSTA = 0.6    # chance de responder com texto (reação é sempre)
ANALISE_DELAY_PONTE_SEG = 2      # pausa entre o código da ponte e o "concluído."

FRASE_PONTE = "monstrao conecte sua ponte de logica aqui ok"
FRASES_PARAR = {"pare", "monstrao pare"}   # encerra o modo de análise da pessoa

_ANALISE_REACOES = ["🔍", "👀", "🧠", "📡", "🧬", "⚙️"]
_ANALISE_ETAPAS = ["lendo", "decodificando", "cruzando dados", "calculando padrões"]
_ANALISE_COMENTARIOS = [
    "hmm, interessante isso aí... 🧐",
    "anotei tudo aqui no meu banco de dados!! 📝👹",
    "padrão detectado... continua que eu tô gostando 👀",
    "processando... meu cérebro de monstro tá fritando 🧠🔥",
    "isso aí vai pro relatório, guerreiro(a)!! 📊",
    "análise em andamento, não pisca!! 👹",
]


def _normalizar_frase(texto: str) -> str:
    """minúsculo, sem acento, sem pontuação, espaços únicos."""
    texto = unicodedata.normalize("NFKD", texto.lower())
    texto = "".join(c for c in texto if unicodedata.category(c) != "Mn")
    texto = re.sub(r"[^a-z0-9]+", " ", texto)
    return texto.strip()


def _gerar_linha_codigo(tamanho: int = 24) -> str:
    """Linha de letras MAIÚSCULAS e números, em blocos de 4: 'A7F2-9KQ1-...'"""
    alfabeto = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
    bruto = "".join(random.choice(alfabeto) for _ in range(tamanho))
    return "-".join(bruto[i:i + 4] for i in range(0, tamanho, 4))


class AnaliseCog(commands.Cog, name="MonstraoAnalise"):
    """🔍 Modo de análise no canal especial + frase mágica da ponte de lógica."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        # (guild_id, user_id) -> datetime UTC em que o modo de análise acaba
        self._sessoes: dict = {}

    # ───────────── ponte de lógica ─────────────

    async def _ponte(self, message: discord.Message) -> None:
        codigo = "\n".join(_gerar_linha_codigo() for _ in range(3))
        try:
            await message.channel.send(
                f"{message.author.mention} conectando a ponte de lógica... 🌉⚙️\n```\n{codigo}\n```"
            )
            await asyncio.sleep(ANALISE_DELAY_PONTE_SEG)
            await message.channel.send("concluído.")
        except discord.HTTPException:
            pass

    # ───────────── interações do modo de análise ─────────────

    async def _reagir(self, message: discord.Message) -> None:
        try:
            await message.add_reaction(random.choice(_ANALISE_REACOES))
        except discord.HTTPException:
            pass

    async def _interagir_analisando(self, message: discord.Message) -> None:
        """'analisando...' que vai trocando de etapa e termina num resultado."""
        try:
            msg = await message.reply(f"🔍 {_ANALISE_ETAPAS[0]}...", mention_author=False)
            for etapa in _ANALISE_ETAPAS[1:]:
                await asyncio.sleep(1.2)
                await msg.edit(content=f"🔍 {etapa}...")
            await asyncio.sleep(1.2)
            await msg.edit(content="✅ análise concluída!! 👹")
        except discord.HTTPException:
            pass

    async def _interagir_relatorio(self, message: discord.Message) -> None:
        texto = message.content or ""
        palavras = len(texto.split())
        letras = sum(c.isalpha() for c in texto)
        numeros = sum(c.isdigit() for c in texto)
        mencoes = len(message.mentions)
        anexos = len(message.attachments)
        e = embed_info(
            "📊 Mini-relatório do Monstrão",
            f"**palavras:** `{palavras}`\n"
            f"**letras:** `{letras}` · **números:** `{numeros}`\n"
            f"**menções:** `{mencoes}` · **anexos:** `{anexos}`",
            cor=COR_AZUL,
        )
        try:
            await message.reply(embed=e, mention_author=False)
        except discord.HTTPException:
            pass

    async def _interagir_comentario(self, message: discord.Message) -> None:
        try:
            await message.reply(random.choice(_ANALISE_COMENTARIOS), mention_author=False)
        except discord.HTTPException:
            pass

    # ───────────── listener principal ─────────────

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return

        # frase mágica funciona em qualquer canal
        if FRASE_PONTE in _normalizar_frase(message.content):
            await self._ponte(message)
            return

        if message.channel.id != CANAL_ANALISE_ID:
            return
        # não analisa comandos do próprio bot (m!...)
        if message.content.startswith(tuple(PREFIXOS)):
            return

        chave = (message.guild.id, message.author.id)
        agora = datetime.now(timezone.utc)
        fim = self._sessoes.get(chave)

        # "pare": encerra o modo de análise dessa pessoa na hora
        if _normalizar_frase(message.content) in FRASES_PARAR:
            ativa = bool(fim and agora < fim)
            self._sessoes.pop(chave, None)
            try:
                await message.reply(
                    "✋👹 ok, parei de analisar!!" if ativa
                    else "não tô analisando nada agora não, guerreiro(a)!! 😅",
                    mention_author=False,
                )
            except discord.HTTPException:
                pass
            return

        # sessão expirada: limpa em silêncio (o bot não avisa)
        if fim and agora >= fim:
            self._sessoes.pop(chave, None)
            fim = None

        # primeira mensagem: ENTRA em modo de análise por 10 min
        if not fim:
            fim = agora + timedelta(minutes=ANALISE_DURACAO_MIN)
            self._sessoes[chave] = fim
            try:
                await message.reply(
                    f"👹🔍 **modo de análise ativado** pra {message.author.mention}!! "
                    f"termina <t:{int(fim.timestamp())}:R>",
                    mention_author=False,
                )
            except discord.HTTPException:
                pass
            await self._reagir(message)
            return

        # modo de análise ativo: reação sempre + interação variada às vezes
        await self._reagir(message)
        if random.random() > ANALISE_CHANCE_RESPOSTA:
            return
        interacao = random.choice([
            self._interagir_analisando,
            self._interagir_relatorio,
            self._interagir_comentario,
        ])
        await interacao(message)


# ══════════════════════════════════════════════════════════════════
#  📸  SEDUTORES - by Shin — fotos estilo Instagram + vencedor da semana
# ══════════════════════════════════════════════════════════════════
#  • Foto no CANAL_ID é guardada e apagada; no canal fica só "Continuar postagem".
#    Só o autor usa: a prévia e a edição (Descrição / Instagram / Enviar /
#    Cancelar) acontecem numa mensagem que só ele vê.
#  • Post com Curtir, Comentar, Compartilhar, Opções e link do Instagram.
#  • Domingo 18h (Brasília): premia o mais curtido e apaga os posts.
#    O canal fica pausado até segunda 10h.
#  • /addemoji (só administradores) troca os emojis dos botões.
#  • /debug (só administradores) anula o resultado de um teste e reabre o canal
#    até o próximo domingo às 18h.
#
#  Permissões do bot: Ver Canal, Enviar Mensagens, Inserir Links, Anexar Arquivos,
#  Ler Histórico, Gerenciar Mensagens e Gerenciar Cargos (o cargo do bot precisa
#  ficar ACIMA do cargo de vencedor).

SED_DB_FILE = os.path.join(DATA_DIR, "sedutores.db")
SED_CARD_EXPIRA_SEG = 600          # 10 minutos
SED_EXTENSOES = (".png", ".jpg", ".jpeg", ".gif", ".webp")
SED_COR = 0xE1306C                 # rosa Instagram
SED_ID_CONTINUAR = "sedutores:continuar"
SED_EMOJIS_PADRAO = {
    "curtir": "❤️",
    "comentar": "💬",
    "compartilhar": "📤",
    "opcoes": "⚙️",
    "instagram": "📸",
}
_SED_IG_RESERVADOS = {"p", "reel", "reels", "stories", "explore", "tv"}


class SedutoresDB:
    """Acesso ao SQLite do módulo (fica no DATA_DIR, sobrevive a restarts)."""

    def __init__(self, caminho: str):
        self.con = sqlite3.connect(caminho)
        self.con.row_factory = sqlite3.Row
        antigo = "msg" in [c[1] for c in self.con.execute("PRAGMA table_info(posts)")]
        if antigo:   # banco da versão anterior do Sedutores
            self.con.executescript(
                "ALTER TABLE posts RENAME TO posts_antigo; ALTER TABLE likes RENAME TO likes_antigo;")
        self.con.executescript("""
            CREATE TABLE IF NOT EXISTS posts (
                msg_id     INTEGER PRIMARY KEY,
                autor_id   INTEGER NOT NULL,
                autor_nome TEXT NOT NULL,
                avatar_url TEXT NOT NULL,
                arquivo    TEXT NOT NULL,
                descricao  TEXT NOT NULL DEFAULT '',
                instagram  TEXT NOT NULL DEFAULT '',
                status     TEXT NOT NULL,          -- 'card' ou 'post'
                criado     REAL NOT NULL
            );
            CREATE TABLE IF NOT EXISTS curtidas (
                msg_id  INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (msg_id, user_id)
            );
            CREATE TABLE IF NOT EXISTS comentarios (
                id      INTEGER PRIMARY KEY AUTOINCREMENT,
                msg_id  INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                texto   TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS denuncias (
                msg_id  INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                PRIMARY KEY (msg_id, user_id)
            );
            CREATE TABLE IF NOT EXISTS pendentes (msg_id INTEGER PRIMARY KEY, foto BLOB NOT NULL);
            CREATE TABLE IF NOT EXISTS emojis (tipo TEXT PRIMARY KEY, valor TEXT NOT NULL);
            CREATE TABLE IF NOT EXISTS estado (chave TEXT PRIMARY KEY, valor TEXT NOT NULL);
        """)
        self.con.commit()
        if self.um("SELECT 1 FROM sqlite_master WHERE name='posts_antigo'"):
            self._migrar()

    def _migrar(self) -> None:
        """Traz posts, curtidas e o ciclo da versão anterior. Nome, foto e descrição
        são lidos das próprias mensagens depois (arquivo='' marca os pendentes)."""
        with self.con:
            self.con.execute(
                "INSERT OR IGNORE INTO posts (msg_id, autor_id, autor_nome, avatar_url, arquivo, instagram, "
                "status, criado) SELECT msg, autor, '', '', '', COALESCE(insta, ''), 'post', criado "
                "FROM posts_antigo")
            self.con.execute("INSERT OR IGNORE INTO curtidas SELECT msg, user FROM likes_antigo")
            domingo = self.estado("data")
            if domingo:
                reabriu = self.estado("reabriu")   # segunda-feira da última reabertura
                liberado = ""
                if reabriu:
                    liberado = (datetime.fromisoformat(reabriu) - timedelta(days=1)).date().isoformat()
                for chave, valor in (("fechamento", domingo), ("liberado", liberado)):
                    self.con.execute("INSERT OR REPLACE INTO estado VALUES (?, ?)", (chave, valor))
            self.con.execute("DROP TABLE posts_antigo")
            self.con.execute("DROP TABLE likes_antigo")

    def run(self, sql: str, *args) -> int:
        cur = self.con.execute(sql, args)
        self.con.commit()
        return cur.rowcount

    def um(self, sql: str, *args):
        return self.con.execute(sql, args).fetchone()

    def todos(self, sql: str, *args) -> list:
        return self.con.execute(sql, args).fetchall()

    def post(self, msg_id: int):
        return self.um("SELECT * FROM posts WHERE msg_id=?", msg_id)

    def apagar_post(self, msg_id: int) -> None:
        for tabela in ("posts", "pendentes", "curtidas", "comentarios", "denuncias"):
            self.run(f"DELETE FROM {tabela} WHERE msg_id=?", msg_id)

    def curtidas(self, msg_id: int) -> int:
        return self.um("SELECT COUNT(*) FROM curtidas WHERE msg_id=?", msg_id)[0]

    def estado(self, chave: str):
        linha = self.um("SELECT valor FROM estado WHERE chave=?", chave)
        return linha[0] if linha else None

    def set_estado(self, chave: str, valor) -> None:
        self.run("INSERT OR REPLACE INTO estado VALUES (?, ?)", chave, str(valor))

    def emoji(self, tipo: str) -> str:
        linha = self.um("SELECT valor FROM emojis WHERE tipo=?", tipo)
        return linha[0] if linha else SED_EMOJIS_PADRAO[tipo]


# ── Funções de apoio ──────────────────────────────

def _sed_agora() -> datetime:
    return datetime.now(FUSO_BR)


def _sed_ultimo_fechamento(agora: datetime) -> datetime:
    """O domingo às 18h mais recente (horário de Brasília)."""
    dias = (agora.weekday() - 6) % 7          # domingo = 6
    corte = (agora - timedelta(days=dias)).replace(hour=18, minute=0, second=0, microsecond=0)
    if corte > agora:
        corte -= timedelta(days=7)
    return corte


def _sed_pausado(agora: datetime) -> bool:
    return agora < _sed_ultimo_fechamento(agora) + timedelta(hours=16)   # até segunda 10h


def _sed_instagram(texto: str):
    """Aceita link do perfil ou @usuario. Retorna o usuário, '' se vazio ou None se inválido."""
    texto = (texto or "").strip()
    if not texto:
        return ""
    m = re.fullmatch(r"(?:https?://)?(?:www\.)?instagram\.com/([A-Za-z0-9._]{1,30})/?(?:\?\S*)?", texto, re.I)
    if not m:
        m = re.fullmatch(r"@?([A-Za-z0-9._]{1,30})", texto)
    if not m or m.group(1).lower() in _SED_IG_RESERVADOS:
        return None
    return m.group(1)


def _sed_limpo(texto: str) -> str:
    return discord.utils.escape_mentions(discord.utils.escape_markdown(" ".join(texto.split())))


async def _sed_aviso(interaction: discord.Interaction, texto: str, **kwargs) -> None:
    """Resposta que só quem clicou enxerga."""
    if interaction.response.is_done():
        await interaction.followup.send(texto, ephemeral=True, **kwargs)
    else:
        await interaction.response.send_message(texto, ephemeral=True, **kwargs)


# ── Formulários ───────────────────────────────────

class SedCampoModal(discord.ui.Modal):
    """Formulário de um campo só; chama `ao_enviar(interaction, valor)`."""

    def __init__(self, titulo: str, rotulo: str, ao_enviar, *, atual: str = "", limite: int = 200,
                 obrigatorio: bool = False, paragrafo: bool = False, dica: str = None):
        super().__init__(title=titulo)
        self.ao_enviar = ao_enviar
        self.campo = discord.ui.TextInput(
            label=rotulo, default=atual or None, max_length=limite, required=obrigatorio,
            placeholder=dica,
            style=discord.TextStyle.paragraph if paragrafo else discord.TextStyle.short,
        )
        self.add_item(self.campo)

    async def on_submit(self, interaction: discord.Interaction):
        await self.ao_enviar(interaction, self.campo.value.strip())


# ── Botão no canal (a foto não aparece) ───────────

def _sed_card_valido(post) -> bool:
    return bool(post) and post["status"] == "card" and time.time() - post["criado"] < SED_CARD_EXPIRA_SEG


class SedContinuarView(discord.ui.View):
    """Persistente: continua funcionando se o bot reiniciar dentro dos 10 minutos."""

    def __init__(self, cog):
        super().__init__(timeout=None)
        self.cog = cog

    @discord.ui.button(label="Continuar postagem", style=discord.ButtonStyle.primary,
                       custom_id=SED_ID_CONTINUAR)
    async def continuar(self, interaction: discord.Interaction, button: discord.ui.Button):
        post = self.cog.db.post(interaction.message.id)
        if not _sed_card_valido(post):
            await _sed_aviso(interaction, "essa postagem expirou!! manda a foto de novo 📸")
            return
        if interaction.user.id != post["autor_id"]:
            await _sed_aviso(interaction, "só quem enviou a foto pode usar esse botão!! manda a sua no canal 📸")
            return
        await self.cog.abrir_previa(interaction, post)


# ── Prévia e edição (só o autor vê) ───────────────

class SedCardView(discord.ui.View):
    def __init__(self, cog, card_id: int):
        super().__init__(timeout=SED_CARD_EXPIRA_SEG)
        self.cog = cog
        self.card_id = card_id     # ID da mensagem com o botão "Continuar postagem"

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if not _sed_card_valido(self.cog.db.post(self.card_id)):
            await _sed_aviso(interaction, "essa postagem expirou!! manda a foto de novo 📸")
            return False
        return True

    async def _atualizar(self, interaction: discord.Interaction, coluna: str, valor: str):
        if not self.cog.db.run(f"UPDATE posts SET {coluna}=? WHERE msg_id=? AND status='card'",
                               valor, self.card_id):
            await _sed_aviso(interaction, "essa postagem expirou!! manda a foto de novo 📸")
            return
        await interaction.response.edit_message(embed=self.cog.embed_card(self.cog.db.post(self.card_id)))

    @discord.ui.button(label="Descrição", emoji="📝", style=discord.ButtonStyle.secondary)
    async def descricao(self, interaction: discord.Interaction, button: discord.ui.Button):
        post = self.cog.db.post(self.card_id)

        async def salvar(i, valor):
            await self._atualizar(i, "descricao", valor)

        await interaction.response.send_modal(SedCampoModal(
            "Descrição", "Descrição (opcional)", salvar,
            atual=post["descricao"], limite=1000, paragrafo=True))

    @discord.ui.button(label="@ do Instagram", emoji="📸", style=discord.ButtonStyle.secondary)
    async def instagram(self, interaction: discord.Interaction, button: discord.ui.Button):
        post = self.cog.db.post(self.card_id)

        async def salvar(i, valor):
            usuario = _sed_instagram(valor)
            if usuario is None:
                await _sed_aviso(i, "Instagram inválido!! manda o **@usuario** ou o link do perfil.")
                return
            await self._atualizar(i, "instagram", usuario)

        await interaction.response.send_modal(SedCampoModal(
            "Instagram", "Link ou @ (opcional)", salvar,
            atual=post["instagram"], limite=100, dica="@seuperfil"))

    @discord.ui.button(label="Enviar", emoji="✅", style=discord.ButtonStyle.success)
    async def enviar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if self.cog.pausado(_sed_agora()):
            await _sed_aviso(interaction, "as postagens estão pausadas até segunda às 10h ⏸️")
            return
        # 'enviando' trava o card: clique duplo não publica duas vezes
        if not self.cog.db.run("UPDATE posts SET status='enviando' WHERE msg_id=? AND status='card'",
                               self.card_id):
            await _sed_aviso(interaction, "essa postagem não está mais disponível.")
            return
        await interaction.response.defer()
        await self.cog.publicar(interaction, self.card_id)

    @discord.ui.button(label="Cancelar", emoji="✖️", style=discord.ButtonStyle.danger)
    async def cancelar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await self.cog.descartar(interaction.channel, self.card_id)


# ── Post publicado (persistente) ──────────────────

class SedPostView(discord.ui.View):
    """Botões com custom_id fixo: o post é identificado pelo ID da mensagem."""

    def __init__(self, cog, post=None):
        super().__init__(timeout=None)
        self.cog = cog
        self.curtir.emoji = cog.db.emoji("curtir")
        self.curtir.label = str(cog.db.curtidas(post["msg_id"]) if post else 0)
        self.comentar.emoji = cog.db.emoji("comentar")
        self.compartilhar.emoji = cog.db.emoji("compartilhar")
        self.opcoes.emoji = cog.db.emoji("opcoes")
        if post and post["instagram"]:
            self.add_item(discord.ui.Button(
                label="Instagram", emoji=cog.db.emoji("instagram"),
                url=f"https://www.instagram.com/{post['instagram']}/"))

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        post = self.cog.db.post(interaction.message.id)
        if not post or post["status"] != "post":
            await _sed_aviso(interaction, "esse post não existe mais 🥲")
            return False
        return True

    @discord.ui.button(style=discord.ButtonStyle.secondary, custom_id="sedutores:curtir")
    async def curtir(self, interaction: discord.Interaction, button: discord.ui.Button):
        msg_id, uid = interaction.message.id, interaction.user.id
        # um like por pessoa; clicar de novo descurte
        if not self.cog.db.run("DELETE FROM curtidas WHERE msg_id=? AND user_id=?", msg_id, uid):
            self.cog.db.run("INSERT OR IGNORE INTO curtidas VALUES (?, ?)", msg_id, uid)
        post = self.cog.db.post(msg_id)
        await interaction.response.edit_message(
            embed=self.cog.embed_post(post), view=SedPostView(self.cog, post))

    @discord.ui.button(label="Comentar", style=discord.ButtonStyle.secondary, custom_id="sedutores:comentar")
    async def comentar(self, interaction: discord.Interaction, button: discord.ui.Button):
        msg_id = interaction.message.id

        async def salvar(i, texto):
            post = self.cog.db.post(msg_id)
            if not post or not texto:
                await _sed_aviso(i, "não deu pra comentar (post apagado ou texto vazio).")
                return
            self.cog.db.run("INSERT INTO comentarios (msg_id, user_id, texto) VALUES (?, ?, ?)",
                            msg_id, i.user.id, texto)
            await i.response.edit_message(embed=self.cog.embed_post(post), view=SedPostView(self.cog, post))

        await interaction.response.send_modal(SedCampoModal(
            "Comentar", "Seu comentário", salvar, limite=200, obrigatorio=True, paragrafo=True))

    @discord.ui.button(label="Compartilhar", style=discord.ButtonStyle.secondary,
                       custom_id="sedutores:compartilhar")
    async def compartilhar(self, interaction: discord.Interaction, button: discord.ui.Button):
        await _sed_aviso(interaction, f"🔗 link do post:\n{interaction.message.jump_url}")

    @discord.ui.button(label="Opções", style=discord.ButtonStyle.secondary, custom_id="sedutores:opcoes")
    async def opcoes(self, interaction: discord.Interaction, button: discord.ui.Button):
        await _sed_aviso(interaction, "o que você quer fazer?",
                         view=SedOpcoesView(self.cog, interaction.message))


# ── Menu de opções (só quem clicou vê) ────────────

class SedOpcoesView(discord.ui.View):
    def __init__(self, cog, mensagem: discord.Message):
        super().__init__(timeout=300)
        self.cog = cog
        self.mensagem = mensagem

    async def _post(self, interaction: discord.Interaction):
        post = self.cog.db.post(self.mensagem.id)
        if not post:
            await _sed_aviso(interaction, "esse post não existe mais 🥲")
        return post

    def _eh_staff(self, interaction: discord.Interaction) -> bool:
        return self.mensagem.channel.permissions_for(interaction.user).manage_messages

    @discord.ui.button(label="Editar Instagram", emoji="✏️", style=discord.ButtonStyle.secondary)
    async def editar(self, interaction: discord.Interaction, button: discord.ui.Button):
        post = await self._post(interaction)
        if not post:
            return
        if interaction.user.id != post["autor_id"]:
            await _sed_aviso(interaction, "só o dono do post pode editar o Instagram.")
            return

        async def salvar(i, valor):
            usuario = _sed_instagram(valor)
            if usuario is None:
                await _sed_aviso(i, "Instagram inválido!! manda o **@usuario** ou o link do perfil.")
                return
            if not await self._post(i):
                return
            self.cog.db.run("UPDATE posts SET instagram=? WHERE msg_id=?", usuario, self.mensagem.id)
            await i.response.defer(ephemeral=True)
            await self.cog.atualizar_post(self.mensagem.id)
            await _sed_aviso(i, "Instagram atualizado ✅")

        await interaction.response.send_modal(SedCampoModal(
            "Editar Instagram", "Link ou @ (vazio remove)", salvar,
            atual=post["instagram"], limite=100, dica="@seuperfil"))

    @discord.ui.button(label="Apagar", emoji="🗑️", style=discord.ButtonStyle.danger)
    async def apagar(self, interaction: discord.Interaction, button: discord.ui.Button):
        post = await self._post(interaction)
        if not post:
            return
        if interaction.user.id != post["autor_id"] and not self._eh_staff(interaction):
            await _sed_aviso(interaction, "só o dono do post ou a staff pode apagar.")
            return
        await interaction.response.defer(ephemeral=True)
        try:
            await self.mensagem.delete()
        except discord.NotFound:
            pass
        except discord.HTTPException:
            await _sed_aviso(interaction, "não consegui apagar, confere minhas permissões.")
            return
        self.cog.db.apagar_post(self.mensagem.id)
        await _sed_aviso(interaction, "post apagado 🗑️")

    @discord.ui.button(label="Ver comentários", emoji="💬", style=discord.ButtonStyle.secondary)
    async def ver(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not await self._post(interaction):
            return
        linhas = self.cog.db.todos(
            "SELECT user_id, texto FROM comentarios WHERE msg_id=? ORDER BY id DESC LIMIT 15",
            self.mensagem.id)
        if not linhas:
            await _sed_aviso(interaction, "ainda não tem comentários.")
            return
        blocos = [""]
        for c in reversed(linhas):
            linha = f"<@{c['user_id']}>: {_sed_limpo(c['texto'])}\n"
            if len(blocos[-1]) + len(linha) > 4000:
                blocos.append("")
            blocos[-1] += linha
        for bloco in blocos:
            e = discord.Embed(title="💬 Últimos comentários", description=bloco, color=SED_COR)
            await _sed_aviso(interaction, "", embed=e)

    @discord.ui.button(label="Denunciar", emoji="🚨", style=discord.ButtonStyle.danger)
    async def denunciar(self, interaction: discord.Interaction, button: discord.ui.Button):
        post = await self._post(interaction)
        if not post:
            return
        await interaction.response.defer(ephemeral=True)
        canal = await _canal_ou_none(interaction.guild, CANAL_STAFF_ID) if CANAL_STAFF_ID else None
        if canal is None:
            await _sed_aviso(interaction, "o canal da staff não está configurado.")
            return
        if not self.cog.db.run("INSERT OR IGNORE INTO denuncias VALUES (?, ?)",
                               self.mensagem.id, interaction.user.id):
            await _sed_aviso(interaction, "você já denunciou esse post.")
            return
        e = discord.Embed(title="🚨 Post denunciado", color=COR_ERRO, timestamp=datetime.now(timezone.utc))
        e.add_field(name="Autor do post", value=f"<@{post['autor_id']}>")
        e.add_field(name="Denunciado por", value=interaction.user.mention)
        e.add_field(name="Link", value=f"[abrir post]({self.mensagem.jump_url})", inline=False)
        if post["descricao"]:
            e.add_field(name="Descrição", value=post["descricao"][:1024], inline=False)
        try:
            await canal.send(embed=e)
        except discord.HTTPException:
            self.cog.db.run("DELETE FROM denuncias WHERE msg_id=? AND user_id=?",
                            self.mensagem.id, interaction.user.id)
            await _sed_aviso(interaction, "não consegui avisar a staff, tenta de novo.")
            return
        await _sed_aviso(interaction, "denúncia enviada pra staff ✅")


# ── Confirmação do /debug (só o admin vê) ─────────

class SedDebugView(discord.ui.View):
    def __init__(self, cog):
        super().__init__(timeout=60)
        self.cog = cog

    @discord.ui.button(label="Confirmar anulação", emoji="⚠️", style=discord.ButtonStyle.danger)
    async def confirmar(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not interaction.user.guild_permissions.administrator:
            await _sed_aviso(interaction, "só administradores podem usar esse comando.")
            return
        if self.is_finished():      # clique duplo
            return
        self.stop()
        await interaction.response.edit_message(content="⏳ anulando o teste...", view=None)
        try:
            resumo = await self.cog.anular_teste()
        except Exception as ex:
            print(f"⚠️ Sedutores: erro no /debug: {ex!r}")
            resumo = "❌ deu erro no meio da anulação. Olha o log do bot e roda /debug de novo."
        await interaction.edit_original_response(content=resumo)


# ── Cog ───────────────────────────────────────────

class SedutoresCog(commands.Cog, name="SedutoresByShin"):
    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self.db = SedutoresDB(SED_DB_FILE)
        self._sincronizado = False
        self._previas = {}   # card_id -> (interaction, view) da prévia aberta
        self._trava = asyncio.Lock()   # o relógio e o /debug não rodam ao mesmo tempo

    async def cog_load(self):
        self.bot.add_view(SedPostView(self))   # botões continuam funcionando após reiniciar
        self.bot.add_view(SedContinuarView(self))
        # envio interrompido por um restart volta a ser um card
        self.db.run("UPDATE posts SET status='card' WHERE status='enviando'")
        self.relogio.start()

    async def cog_unload(self):
        self.relogio.cancel()
        self.db.con.close()

    # ───────────── embeds ─────────────

    def embed_card(self, post) -> discord.Embed:
        e = discord.Embed(
            title="📸 Seu post está quase pronto!",
            description=(
                f"**Descrição:** {post['descricao'] or '*nenhuma*'}\n"
                f"**Instagram:** {('@' + _sed_limpo(post['instagram'])) if post['instagram'] else '*nenhum*'}\n\n"
                f"expira <t:{int(post['criado']) + SED_CARD_EXPIRA_SEG}:R>"
            ),
            color=SED_COR,
        )
        e.set_author(name=post["autor_nome"], icon_url=post["avatar_url"])
        e.set_image(url=f"attachment://{post['arquivo']}")
        return e

    def embed_post(self, post) -> discord.Embed:
        msg_id = post["msg_id"]
        total = self.db.curtidas(msg_id)
        partes = [f"{self.db.emoji('curtir')} **{total}** curtida{'' if total == 1 else 's'}"]
        if post["descricao"]:
            partes.append(f"**{_sed_limpo(post['autor_nome'])}** {post['descricao']}")
        ultimos = self.db.todos(
            "SELECT user_id, texto FROM comentarios WHERE msg_id=? ORDER BY id DESC LIMIT 3", msg_id)
        if ultimos:
            partes.append("\n".join(f"<@{c['user_id']}> {_sed_limpo(c['texto'])}" for c in reversed(ultimos)))
        e = discord.Embed(description="\n\n".join(partes)[:4096], color=SED_COR)
        e.set_author(name=post["autor_nome"], icon_url=post["avatar_url"])
        e.set_image(url=f"attachment://{post['arquivo']}")
        return e

    async def atualizar_post(self, msg_id: int) -> None:
        post = self.db.post(msg_id)
        canal = self.bot.get_channel(CANAL_ID)
        if not post or post["status"] != "post" or canal is None:
            return
        try:
            await canal.get_partial_message(msg_id).edit(
                embed=self.embed_post(post), view=SedPostView(self, post))
        except discord.NotFound:
            self.db.apagar_post(msg_id)
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui atualizar o post {msg_id}: {ex}")

    # ───────────── prévia e publicação ─────────────

    def _arquivo_pendente(self, card_id: int, nome: str):
        linha = self.db.um("SELECT foto FROM pendentes WHERE msg_id=?", card_id)
        return discord.File(io.BytesIO(linha["foto"]), filename=nome) if linha else None

    async def fechar_previa(self, card_id: int) -> None:
        previa = self._previas.pop(card_id, None)
        if previa:
            interaction, view = previa
            view.stop()
            try:
                await interaction.delete_original_response()
            except discord.HTTPException:
                pass   # a pessoa já dispensou a mensagem

    async def abrir_previa(self, interaction: discord.Interaction, post) -> None:
        card_id = post["msg_id"]
        # o upload da foto pode passar dos 3s que o Discord dá pra responder
        await interaction.response.defer(ephemeral=True, thinking=True)
        await self.fechar_previa(card_id)     # só uma prévia aberta por foto
        arquivo = self._arquivo_pendente(card_id, post["arquivo"])
        if arquivo is None:
            await interaction.edit_original_response(content="essa postagem expirou!! manda a foto de novo 📸")
            return
        view = SedCardView(self, card_id)
        self._previas[card_id] = (interaction, view)
        try:
            await interaction.edit_original_response(
                embed=self.embed_card(post), attachments=[arquivo], view=view)
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui abrir a prévia: {ex}")
            await self.fechar_previa(card_id)
            await _sed_aviso(interaction, "não consegui abrir a prévia, clica no botão de novo.")
            return
        if not self.db.post(card_id):     # expirou enquanto a foto subia
            await self.fechar_previa(card_id)

    async def descartar(self, canal, card_id: int) -> None:
        """Apaga a foto guardada, o botão do canal e a prévia."""
        self.db.apagar_post(card_id)
        await self._apagar(canal.get_partial_message(card_id))
        await self.fechar_previa(card_id)

    async def publicar(self, interaction: discord.Interaction, card_id: int) -> None:
        canal = interaction.channel
        post = dict(self.db.post(card_id))
        post["criado"] = time.time()
        try:
            arquivo = self._arquivo_pendente(card_id, post["arquivo"])
            mensagem = await canal.send(
                embed=self.embed_post(post), file=arquivo, view=SedPostView(self, post))
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui publicar: {ex}")
            self.db.run("UPDATE posts SET status='card' WHERE msg_id=? AND status='enviando'", card_id)
            await _sed_aviso(interaction, "não consegui publicar, tenta clicar em Enviar de novo.")
            return
        # o post passa a ser identificado pelo ID da mensagem publicada
        if not self.db.run("UPDATE posts SET msg_id=?, status='post', criado=? "
                           "WHERE msg_id=? AND status='enviando'", mensagem.id, post["criado"], card_id):
            await self._apagar(mensagem)   # o card foi apagado durante o envio
        await self.descartar(canal, card_id)

    # ───────────── canal de fotos ─────────────

    async def _apagar(self, message) -> None:
        try:
            await message.delete()
        except discord.HTTPException:
            pass

    async def _recado(self, canal, texto: str) -> None:
        # sempre em embed: texto solto do próprio bot é apagado pelo listener abaixo
        try:
            await canal.send(embed=discord.Embed(description=texto, color=SED_COR), delete_after=8)
        except discord.HTTPException:
            pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if not CANAL_ID or message.channel.id != CANAL_ID:
            return
        if message.author.id == self.bot.user.id:
            # posts e anúncios têm embed, o card é só o botão; respostas soltas de outros módulos saem
            botao = any(getattr(item, "custom_id", None) == SED_ID_CONTINUAR
                        for linha in message.components for item in getattr(linha, "children", []))
            if not message.embeds and not botao:
                await self._apagar(message)
            return

        foto = next((a for a in message.attachments if a.filename.lower().endswith(SED_EXTENSOES)), None)
        if message.author.bot or message.webhook_id or foto is None:
            await self._apagar(message)
            return
        if self.pausado(_sed_agora()):
            await self._apagar(message)
            await self._recado(message.channel,
                               f"{message.author.mention}, as postagens voltam **segunda às 10h** ⏸️")
            return
        if foto.size > message.guild.filesize_limit:
            await self._apagar(message)
            await self._recado(message.channel, f"{message.author.mention}, essa foto é grande demais!!")
            return

        nome = "foto" + os.path.splitext(foto.filename)[1].lower()
        try:
            dados = await foto.read()      # baixa ANTES de apagar a mensagem original
        except discord.HTTPException:
            await self._apagar(message)
            await self._recado(message.channel, f"{message.author.mention}, não consegui baixar a foto.")
            return
        await self._apagar(message)        # a foto sai do canal assim que é guardada
        try:
            card = await message.channel.send(view=SedContinuarView(self))
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui criar o card: {ex}")
            await self._recado(message.channel, f"{message.author.mention}, deu erro, manda a foto de novo.")
            return
        self.db.run("INSERT INTO pendentes VALUES (?, ?)", card.id, dados)
        self.db.run(
            "INSERT INTO posts (msg_id, autor_id, autor_nome, avatar_url, arquivo, status, criado) "
            "VALUES (?, ?, ?, ?, ?, 'card', ?)",
            card.id, message.author.id, message.author.display_name,
            message.author.display_avatar.url, nome, time.time())

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload: discord.RawMessageDeleteEvent):
        if payload.channel_id == CANAL_ID:
            self.db.apagar_post(payload.message_id)
            await self.fechar_previa(payload.message_id)

    # ───────────── ciclo semanal ─────────────

    def pausado(self, agora: datetime) -> bool:
        """Pausa normal, a menos que o /debug tenha reaberto o canal."""
        if agora.timestamp() < float(self.db.estado("reaberto_ate") or 0):
            return False
        return _sed_pausado(agora)

    @tasks.loop(seconds=30)
    async def relogio(self):
        try:
            async with self._trava:
                await self._tique(_sed_agora())
        except Exception as ex:
            print(f"⚠️ Sedutores: erro no relógio: {ex!r}")

    @relogio.before_loop
    async def _antes_do_relogio(self):
        await self.bot.wait_until_ready()

    async def _tique(self, agora: datetime) -> None:
        canal = self.bot.get_channel(CANAL_ID)
        if canal is None:
            return

        # cards vencidos (inclusive os que sobraram de antes de um restart)
        for card in self.db.todos("SELECT msg_id FROM posts WHERE status='card' AND criado<=?",
                                  time.time() - SED_CARD_EXPIRA_SEG):
            await self._remover(canal, card["msg_id"])

        for post in self.db.todos("SELECT msg_id FROM posts WHERE status='post' AND arquivo=''"):
            await self._converter_antigo(canal, post["msg_id"])

        corte = _sed_ultimo_fechamento(agora)
        semana = corte.date().isoformat()
        if self.db.estado("fechamento") is None:
            # primeira vez que o módulo roda: não fecha semana retroativa
            self.db.set_estado("fechamento", semana)
            self.db.set_estado("liberado", "" if self.pausado(agora) else semana)

        if self.db.estado("fechamento") < semana:
            await self._premiar(canal, corte.timestamp())
            self.db.set_estado("fechamento", semana)

        # apaga tudo da semana encerrada (se algo falhar, tenta de novo no próximo tique)
        fechado = datetime.fromisoformat(self.db.estado("fechamento")).replace(hour=18, tzinfo=FUSO_BR)
        for post in self.db.todos("SELECT msg_id FROM posts WHERE criado<?", fechado.timestamp()):
            await self._remover(canal, post["msg_id"])

        if not self.pausado(agora) and self.db.estado("liberado") != semana:
            await canal.send(embed=discord.Embed(
                title="📸 Postagens liberadas!",
                description="manda sua foto aqui no canal e boa sorte essa semana!! 🔥",
                color=SED_COR))
            self.db.set_estado("liberado", semana)

    async def _converter_antigo(self, canal, msg_id: int) -> None:
        try:
            msg = await canal.fetch_message(msg_id)
            embed = msg.embeds[0]
            if msg.attachments:
                arquivo = msg.attachments[0].filename
            else:   # anexo usado no embed não aparece em attachments
                arquivo = embed.image.url.split("?")[0].rsplit("/", 1)[-1]
            self.db.run("UPDATE posts SET autor_nome=?, avatar_url=?, arquivo=?, descricao=? WHERE msg_id=?",
                        embed.author.name or "membro", embed.author.icon_url or canal.guild.me.display_avatar.url,
                        arquivo, embed.description or "", msg_id)
        except (discord.NotFound, IndexError, AttributeError):
            self.db.apagar_post(msg_id)
            return
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui converter o post {msg_id}: {ex}")
            return
        await self.atualizar_post(msg_id)

    async def _remover(self, canal, msg_id: int) -> None:
        await self.fechar_previa(msg_id)
        # posts da versão anterior tinham tópico de comentários
        try:
            topico = await canal.guild.fetch_channel(msg_id)
            if isinstance(topico, discord.Thread):
                await topico.delete()
        except discord.HTTPException:
            pass
        try:
            await canal.get_partial_message(msg_id).delete()
        except discord.NotFound:
            pass
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui apagar {msg_id}: {ex}")
            return
        self.db.apagar_post(msg_id)

    async def _premiar(self, canal, corte: float) -> None:
        guild = canal.guild
        cargo = guild.get_role(CARGO_VENCEDOR_ID)

        anterior = self.db.estado("vencedor")
        if cargo and anterior:
            membro = await self._membro(guild, int(anterior))
            if membro:
                try:
                    await membro.remove_roles(cargo, reason="Sedutores: nova semana")
                except discord.HTTPException as ex:
                    print(f"⚠️ Sedutores: não consegui tirar o cargo: {ex}")

        # mais curtido (mínimo 1 curtida); empate → quem postou primeiro
        ranking = self.db.todos(
            "SELECT p.msg_id, COUNT(c.user_id) AS total FROM posts p "
            "JOIN curtidas c ON c.msg_id = p.msg_id "
            "WHERE p.status='post' AND p.criado<? "
            "GROUP BY p.msg_id ORDER BY total DESC, p.criado ASC", corte)
        if not ranking:
            await canal.send(embed=discord.Embed(
                title="🏆 Fim da semana",
                description="ninguém recebeu curtidas essa semana 🥲\npostagens voltam **segunda às 10h**.",
                color=COR_DOURADO))
            self.db.set_estado("vencedor", "")
            self.db.set_estado("anuncio", "")
            return

        post = self.db.post(ranking[0]["msg_id"])
        total = ranking[0]["total"]
        membro = await self._membro(guild, post["autor_id"])
        ganhou_cargo = False
        if membro and cargo:
            try:
                await membro.add_roles(cargo, reason="Sedutores: post mais curtido da semana")
                ganhou_cargo = True
            except discord.HTTPException as ex:
                print(f"⚠️ Sedutores: não consegui dar o cargo: {ex}")

        texto = f"<@{post['autor_id']}> teve o post mais curtido, com **{total}** curtida(s)!! 🎉"
        if ganhou_cargo:
            texto += f"\nganhou o cargo {cargo.mention}"
        if post["descricao"]:
            texto += f"\n\n*{_sed_limpo(post['descricao'])}*"
        texto += "\n\npostagens voltam **segunda às 10h**."
        e = discord.Embed(title="🏆 Vencedor(a) da semana!", description=texto[:4096], color=COR_DOURADO)

        # reanexa a foto, porque o post original vai ser apagado
        extra = {}
        try:
            original = await canal.fetch_message(post["msg_id"])
            if original.attachments:
                dados = await original.attachments[0].read()
            else:   # anexo usado no embed: baixa pela URL da imagem
                async with aiohttp.ClientSession() as sessao:
                    async with sessao.get(original.embeds[0].image.url) as resposta:
                        resposta.raise_for_status()
                        dados = await resposta.read()
            extra["file"] = discord.File(io.BytesIO(dados), filename=post["arquivo"])
            e.set_image(url=f"attachment://{post['arquivo']}")
        except (discord.HTTPException, aiohttp.ClientError, IndexError):
            pass

        anuncio = await canal.send(
            content=f"<@{post['autor_id']}>", embed=e, **extra,
            allowed_mentions=discord.AllowedMentions(users=True, roles=False, everyone=False))
        self.db.set_estado("vencedor", post["autor_id"])
        self.db.set_estado("anuncio", anuncio.id)   # usado pelo /debug

    @staticmethod
    async def _membro(guild: discord.Guild, user_id: int):
        membro = guild.get_member(user_id)
        if membro:
            return membro
        try:
            return await guild.fetch_member(user_id)
        except discord.HTTPException:
            return None

    # ───────────── /debug ─────────────

    async def anular_teste(self) -> str:
        """Desfaz o resultado de um teste. Devolve o resumo para o administrador."""
        async with self._trava:
            canal = self.bot.get_channel(CANAL_ID)
            if canal is None:
                return "❌ não encontrei o canal do Sedutores."
            guild = canal.guild
            linhas, falhou = [], False

            # 1. cargo e registro do vencedor (o registro só sai se o cargo sair)
            vencedor = self.db.estado("vencedor")
            if not vencedor:
                linhas.append("• não havia vencedor registrado")
            else:
                try:
                    cargo = guild.get_role(CARGO_VENCEDOR_ID)
                    if cargo:
                        membro = (guild.get_member(int(vencedor))
                                  or await guild.fetch_member(int(vencedor)))
                        await membro.remove_roles(cargo, reason="Sedutores: teste anulado (/debug)")
                    linhas.append(f"• <@{vencedor}>: cargo removido e registro apagado"
                                  if cargo else "• cargo não encontrado; registro apagado")
                    self.db.set_estado("vencedor", "")
                except discord.NotFound:
                    linhas.append("• o vencedor saiu do servidor; registro apagado")
                    self.db.set_estado("vencedor", "")
                except discord.HTTPException as ex:
                    print(f"⚠️ Sedutores: não consegui tirar o cargo: {ex}")
                    linhas.append("• ❌ não consegui tirar o cargo (confere as permissões do bot)")
                    falhou = True

            # 2. anúncio do vencedor (sem ID salvo, ignora)
            anuncio = self.db.estado("anuncio")
            if anuncio:
                try:
                    await canal.get_partial_message(int(anuncio)).delete()
                    linhas.append("• anúncio do vencedor apagado")
                    self.db.set_estado("anuncio", "")
                except discord.NotFound:
                    self.db.set_estado("anuncio", "")
                except discord.HTTPException as ex:
                    print(f"⚠️ Sedutores: não consegui apagar o anúncio: {ex}")
                    linhas.append("• ❌ não consegui apagar o anúncio")
                    falhou = True

            # 3. posts e cards restantes, com curtidas, comentários e denúncias
            posts = [p["msg_id"] for p in self.db.todos("SELECT msg_id FROM posts")]
            for msg_id in posts:
                await self._remover(canal, msg_id)
            restantes = sum(1 for msg_id in posts if self.db.post(msg_id))
            linhas.append(f"• {len(posts) - restantes} post(s) de teste apagado(s)")
            if restantes:
                linhas.append(f"• ❌ {restantes} post(s) não puderam ser apagados")
                falhou = True

            # 4. reabre até o próximo domingo 18h; a semana atual conta como encerrada
            ultimo = _sed_ultimo_fechamento(_sed_agora())
            proximo = ultimo + timedelta(days=7)
            self.db.set_estado("fechamento", ultimo.date().isoformat())
            self.db.set_estado("reaberto_ate", proximo.timestamp())
            linhas.append(f"• canal aberto; próximo sorteio <t:{int(proximo.timestamp())}:F>")

            titulo = "⚠️ teste anulado com pendências, roda /debug de novo:" if falhou else "✅ teste anulado:"
            return "\n".join([titulo] + linhas)

    @app_commands.command(name="debug", description="Anula o resultado de um teste do Sedutores")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def debug(self, interaction: discord.Interaction):
        canal = self.bot.get_channel(CANAL_ID)
        # o comando é global: só vale para admin do servidor onde fica o canal
        if (canal is None or interaction.guild_id != canal.guild.id
                or not interaction.user.guild_permissions.administrator):
            await _sed_aviso(interaction, "só administradores podem usar esse comando.")
            return
        total = self.db.um("SELECT COUNT(*) FROM posts")[0]
        await _sed_aviso(
            interaction,
            "⚠️ **Anular o teste?** Isso não tem volta:\n"
            "• tira o cargo do vencedor atual e apaga o registro dele\n"
            "• apaga o anúncio do vencedor\n"
            f"• apaga **todos** os posts que estão no canal ({total} agora), com curtidas e comentários\n"
            "• reabre o canal até o próximo domingo às 18h",
            view=SedDebugView(self))

    # ───────────── /addemoji ─────────────

    @commands.Cog.listener()
    async def on_ready(self):
        if self._sincronizado:
            return
        try:
            await self.bot.tree.sync()
            self._sincronizado = True
        except discord.HTTPException as ex:
            print(f"⚠️ Sedutores: não consegui sincronizar o /addemoji: {ex}")

    @app_commands.command(name="addemoji", description="Troca o emoji de um botão do Sedutores")
    @app_commands.describe(emoji="Emoji personalizado", tipo="Qual botão recebe o emoji")
    @app_commands.choices(tipo=[
        app_commands.Choice(name="Curtir", value="curtir"),
        app_commands.Choice(name="Comentar", value="comentar"),
        app_commands.Choice(name="Compartilhar", value="compartilhar"),
        app_commands.Choice(name="Opções", value="opcoes"),
        app_commands.Choice(name="Instagram", value="instagram"),
    ])
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def addemoji(self, interaction: discord.Interaction, emoji: str, tipo: app_commands.Choice[str]):
        if not interaction.user.guild_permissions.administrator:
            await _sed_aviso(interaction, "só administradores podem usar esse comando.")
            return
        m = re.fullmatch(r"<(a?):(\w{2,32}):(\d{15,25})>", emoji.strip())
        if not m:
            await _sed_aviso(interaction, "manda um emoji **personalizado** (de servidor).")
            return
        await interaction.response.defer(ephemeral=True)
        url = f"https://cdn.discordapp.com/emojis/{m.group(3)}.{'gif' if m.group(1) else 'png'}"
        try:
            async with aiohttp.ClientSession() as sessao:
                async with sessao.get(url) as resposta:
                    resposta.raise_for_status()
                    imagem = await resposta.read()
            novo = await self.bot.create_application_emoji(
                name=f"sed_{tipo.value}_{int(time.time())}", image=imagem)
        except (aiohttp.ClientError, discord.HTTPException, ValueError) as ex:
            await _sed_aviso(interaction, f"não consegui copiar o emoji: {ex}"[:1900])
            return

        antigo = discord.PartialEmoji.from_str(self.db.emoji(tipo.value))
        self.db.run("INSERT OR REPLACE INTO emojis VALUES (?, ?)", tipo.value, str(novo))
        for post in self.db.todos("SELECT msg_id FROM posts WHERE status='post'"):
            await self.atualizar_post(post["msg_id"])
        if antigo.id:     # remove a cópia anterior, já sem uso
            try:
                await (await self.bot.fetch_application_emoji(antigo.id)).delete()
            except discord.HTTPException:
                pass
        await _sed_aviso(interaction, f"emoji de **{tipo.name}** atualizado: {novo}")


# ══════════════════════════════════════════════════════════════════
#  👁️  VIGIA DE CANAIS — avisa quando alguém com o cargo vigiado acessa canais proibidos
# ══════════════════════════════════════════════════════════════════
#
# O Discord NÃO avisa bots quando alguém só "abre/lê" um canal de texto.
# Por isso o aviso dispara quando a pessoa com o cargo:
#   • ENTRA na call (canal de voz)
#   • MANDA MENSAGEM no canal (canal de texto)
#   • REAGE a uma mensagem no canal (canal de texto)
#   • COMEÇA A DIGITAR no canal (canal de texto)
#
# Pra IMPEDIR de ver (em vez de só avisar):  m!blindarcanais  (nega "Ver Canal" pro cargo).
# Comando extra:  m!quemvê  → lista quem tem o cargo E ainda consegue ver os canais.

CARGO_VIGIADO_ID     = 1499002653546385499   # cargo (a "tag") que NÃO devia ver esses canais
CANAL_AVISO_VIGIA_ID = 1304658654292869206   # canal onde o bot avisa
CANAIS_VIGIADOS_IDS  = {
    1571865426009395290,
    1571865926440067194,
    1571866498274689174,
    1578616923275403355,
}
VIGIA_COOLDOWN_SEG   = 60   # não avisa a mesma pessoa no mesmo canal mais de 1x por minuto


class VigiaCanalCog(commands.Cog, name="MonstraoVigiaCanal"):
    """👁️ Avisa quando alguém com o cargo vigiado acessa os canais proibidos."""

    def __init__(self, bot: commands.Bot):
        self.bot = bot
        self._ultimo_aviso: dict[tuple[int, int], float] = {}   # (user_id, canal_id) -> timestamp

    @staticmethod
    def _tem_cargo(membro) -> bool:
        return any(r.id == CARGO_VIGIADO_ID for r in getattr(membro, "roles", []))

    def _em_cooldown(self, user_id: int, canal_id: int) -> bool:
        agora = time.time()
        chave = (user_id, canal_id)
        if agora - self._ultimo_aviso.get(chave, 0) < VIGIA_COOLDOWN_SEG:
            return True
        self._ultimo_aviso[chave] = agora
        return False

    async def _avisar(self, membro: discord.Member, canal_id: int, acao: str):
        if self._em_cooldown(membro.id, canal_id):
            return
        try:
            canal_aviso = self.bot.get_channel(CANAL_AVISO_VIGIA_ID) or await self.bot.fetch_channel(CANAL_AVISO_VIGIA_ID)
        except Exception as ex:
            print(f"[vigia] não consegui acessar o canal de aviso: {ex!r}")
            return

        e = discord.Embed(
            title="🚨 Acesso Indevido a Canal",
            description=(
                f"{membro.mention} visualizou <#{canal_id}> e **não devia**!! 👹\n\n"
                f"**O que ele(a) fez:** {acao}"
            ),
            color=COR_ERRO, timestamp=datetime.now(timezone.utc),
        )
        e.add_field(name="👤 Pessoa", value=f"{membro.mention} (`{membro.id}`)", inline=True)
        e.add_field(name="🏷️ Cargo", value=f"<@&{CARGO_VIGIADO_ID}>", inline=True)
        e.add_field(name="📍 Canal", value=f"<#{canal_id}>", inline=True)
        e.set_thumbnail(url=membro.display_avatar.url)
        e.set_footer(text="👹 Monstrão • Vigia de Canais")
        try:
            await canal_aviso.send(embed=e, allowed_mentions=discord.AllowedMentions.none())
        except Exception as ex:
            print(f"[vigia] falha ao enviar aviso: {ex!r}")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member: discord.Member, before: discord.VoiceState, after: discord.VoiceState):
        if member.bot or not self._tem_cargo(member):
            return
        if after.channel and after.channel.id in CANAIS_VIGIADOS_IDS and (not before.channel or before.channel.id != after.channel.id):
            await self._avisar(member, after.channel.id, "entrou na call")

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message):
        if message.author.bot or not message.guild:
            return
        # cobre o canal em si e threads/posts dentro dele
        canal_id = message.channel.id
        if canal_id not in CANAIS_VIGIADOS_IDS:
            pai = getattr(message.channel, "parent_id", None)
            if pai not in CANAIS_VIGIADOS_IDS:
                return
            canal_id = pai
        if self._tem_cargo(message.author):
            await self._avisar(message.author, canal_id, "mandou mensagem no canal")

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload: discord.RawReactionActionEvent):
        if payload.channel_id not in CANAIS_VIGIADOS_IDS or not payload.guild_id:
            return
        guild = self.bot.get_guild(payload.guild_id)
        membro = payload.member or (guild.get_member(payload.user_id) if guild else None)
        if membro and not membro.bot and self._tem_cargo(membro):
            await self._avisar(membro, payload.channel_id, "reagiu a uma mensagem no canal")

    @commands.Cog.listener()
    async def on_typing(self, channel, user, when):
        if getattr(user, "bot", False) or not isinstance(user, discord.Member):
            return
        canal_id = channel.id
        if canal_id not in CANAIS_VIGIADOS_IDS:
            pai = getattr(channel, "parent_id", None)
            if pai not in CANAIS_VIGIADOS_IDS:
                return
            canal_id = pai
        if self._tem_cargo(user):
            await self._avisar(user, canal_id, "começou a digitar no canal")

    @commands.command(name="blindarcanais", aliases=["blindar"])
    @commands.has_permissions(administrator=True)
    async def blindar_canais(self, ctx: commands.Context):
        """Nega 'Ver Canal' pro cargo vigiado em todos os canais vigiados."""
        cargo = ctx.guild.get_role(CARGO_VIGIADO_ID)
        if not cargo:
            await ctx.send(embed=embed_erro("não achei o cargo vigiado nesse servidor!! 😢"))
            return
        ok, falhas = [], []
        for cid in CANAIS_VIGIADOS_IDS:
            canal = ctx.guild.get_channel(cid)
            if not canal:
                falhas.append(f"`{cid}` — não encontrei o canal")
                continue
            try:
                await canal.set_permissions(cargo, view_channel=False,
                                            reason=f"Blindagem pedida por {ctx.author} ({ctx.author.id})")
                ok.append(canal.mention)
            except Exception as ex:
                falhas.append(f"{canal.mention} — sem permissão ({type(ex).__name__})")
        desc = f"{cargo.mention} agora **não vê** estes canais:\n" + ("\n".join(f"• {c}" for c in ok) or "—")
        if falhas:
            desc += "\n\n⚠️ Falhou em:\n" + "\n".join(f"• {f}" for f in falhas)
        desc += "\n\n⚠️ Quem tem **Administrador** continua vendo tudo — o Discord não deixa bloquear isso."
        await ctx.send(embed=embed_ok("🔒 Canais Blindados!!", desc), allowed_mentions=discord.AllowedMentions.none())

    @commands.command(name="quemvê", aliases=["quemve", "vigia"])
    @commands.has_permissions(manage_guild=True)
    async def quem_ve(self, ctx: commands.Context):
        cargo = ctx.guild.get_role(CARGO_VIGIADO_ID)
        if not cargo:
            await ctx.send(embed=embed_erro("não achei o cargo vigiado nesse servidor!! 😢"))
            return

        linhas, total = [], 0
        for cid in CANAIS_VIGIADOS_IDS:
            canal = ctx.guild.get_channel(cid)
            if not canal:
                linhas.append(f"❓ `{cid}` — canal não encontrado")
                continue
            com_acesso = [m for m in cargo.members if not m.bot and canal.permissions_for(m).view_channel]
            total += len(com_acesso)
            if com_acesso:
                nomes = ", ".join(m.mention for m in com_acesso[:15])
                extra = f" … +{len(com_acesso) - 15}" if len(com_acesso) > 15 else ""
                linhas.append(f"⚠️ {canal.mention} — **{len(com_acesso)}** conseguem ver: {nomes}{extra}")
            else:
                linhas.append(f"✅ {canal.mention} — ninguém com o cargo consegue ver")

        e = discord.Embed(
            title="👁️ Quem Com o Cargo Consegue Ver os Canais",
            description=f"Cargo: {cargo.mention}\n\n" + "\n".join(linhas),
            color=COR_LARANJA if total else COR_OK,
        )
        e.set_footer(text="👹 Monstrão • Vigia de Canais")
        await ctx.send(embed=e, allowed_mentions=discord.AllowedMentions.none())


# ══════════════════════════════════════════════════════════════════
#  🎫  TICKET DA ARB  (cole ANTES da seção "🚀 INICIALIZAÇÃO")
# ══════════════════════════════════════════════════════════════════

ARB_CANAL_ID     = 1580529374870904882   # canal do painel
ARB_CATEGORIA_ID = 1580527640660672663   # categoria onde os tickets nascem
ARB_DONO_ID      = 769951556388257812    # Reality (confira se é o seu ID)
ARB_IMAGEM_URL   = "https://cdn.discordapp.com/attachments/926913851172204577/1582933706438479882/file_00000000934c820eb198f0fe2d1f4f46.png?ex=6b248d65&is=6b233be5&hm=653ab02965f32b0aa0c363f2f03f736c4639d203da5d6af2dde2b3909eeed93d&"
ARB_IMG_FILE     = os.path.join(DATA_DIR, "arb_painel.png")

TICKET_CENTRAIS["arb"] = {
    "nome_config": "ticket_arb",
    "titulo": "Ticket da ARB, peça já!",
    "intro": "escolhe uma opção ali embaixo pra abrir seu ticket!!",
    "canal_padrao_id": ARB_CANAL_ID,
    "categoria_padrao_id": ARB_CATEGORIA_ID,
    "usar_imagens": False,
    "tipos": {
        "ugcs": ("🧢", "UGCs", "Pedidos e dúvidas sobre UGCs"),
        "parcerias": ("🤝", "Parcerias", "Quer fechar uma parceria com a ARB"),
    },
}


async def publicar_painel_arb(guild: discord.Guild, canal: discord.TextChannel = None):
    cfg = get_config(guild.id)
    destino = canal or await _canal_ou_none(guild, cfg.get("ticket_arb_channel_id") or ARB_CANAL_ID)
    if not destino:
        return None

    # salva a imagem no /data, porque o link do Discord vence
    if not os.path.exists(ARB_IMG_FILE):
        try:
            async with aiohttp.ClientSession() as sessao:
                async with sessao.get(ARB_IMAGEM_URL) as resposta:
                    resposta.raise_for_status()
                    dados_img = await resposta.read()
            with open(ARB_IMG_FILE, "wb") as f:
                f.write(dados_img)
        except Exception as ex:
            print(f"[arb] não consegui baixar a imagem: {ex!r}")

    central = TICKET_CENTRAIS["arb"]
    linhas = "\n".join(f"{e} **{l}** — {d}" for e, l, d in central["tipos"].values())
    embed = discord.Embed(title=central["titulo"], description=f"{central['intro']}\n\n{linhas}", color=COR_VERDE)
    tem_img = os.path.exists(ARB_IMG_FILE)
    embed.set_image(url="attachment://arb.png" if tem_img else ARB_IMAGEM_URL)
    view = TicketPainelView("arb", central)

    def arquivos():
        return [discord.File(ARB_IMG_FILE, filename="arb.png")] if tem_img else []

    try:
        msg_id = cfg.get("ticket_arb_panel_message_id")
        if msg_id:
            try:
                msg = await destino.fetch_message(msg_id)
                await msg.edit(embed=embed, view=view, attachments=arquivos())
                set_config_value(guild.id, "ticket_arb_channel_id", destino.id)
                return msg
            except discord.NotFound:
                pass
        msg = await destino.send(embed=embed, view=view, files=arquivos())
    except discord.HTTPException as ex:
        print(f"[arb] não consegui publicar o painel: {ex!r}")
        return None
    set_config_value(guild.id, "ticket_arb_channel_id", destino.id)
    set_config_value(guild.id, "ticket_arb_panel_message_id", msg.id)
    return msg


async def abrir_ticket_arb(interaction: discord.Interaction, tipo: str):
    guild, member = interaction.guild, interaction.user
    emoji, label, _desc = TICKET_CENTRAIS["arb"]["tipos"][tipo]
    await interaction.response.defer(ephemeral=True)

    try:
        dono = guild.get_member(ARB_DONO_ID) or await guild.fetch_member(ARB_DONO_ID)
    except discord.HTTPException:
        dono = None
    categoria = await _canal_ou_none(guild, ARB_CATEGORIA_ID)
    if not dono or not isinstance(categoria, discord.CategoryChannel):
        await interaction.followup.send(embed=embed_erro("não achei o responsável ou a categoria da ARB!!"), ephemeral=True)
        return

    pode = discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True,
                                       attach_files=True, embed_links=True)
    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        member: pode,
        dono: pode,
        guild.me: discord.PermissionOverwrite(view_channel=True, send_messages=True, read_message_history=True,
                                              attach_files=True, embed_links=True, manage_channels=True),
    }
    try:
        canal = await guild.create_text_channel(
            f"arb-{tipo}-{member.name}".lower()[:95], category=categoria,
            overwrites=overwrites, reason=f"Ticket ARB de {member}")
    except discord.HTTPException:
        await interaction.followup.send(embed=embed_erro("não consegui criar o ticket!! confere minhas permissões 😢"), ephemeral=True)
        return

    dados = _tickets_dados(guild.id)
    dados[str(canal.id)] = {
        "owner": member.id, "tipo": tipo, "aberto": True, "central": "arb",
        "claimed_by": None, "aberto_em": datetime.now(timezone.utc).isoformat(),
    }
    _tickets_salvar(guild.id, dados)

    await canal.send(
        content=f"{member.mention} {dono.mention}",
        embed=embed_info(f"{emoji} Ticket de {label}",
                         f"e aí, {member.mention}!! explica aqui o que você precisa que o Reality já te responde!!"),
        view=ArbFecharView(),
        allowed_mentions=discord.AllowedMentions(users=True, roles=False),
    )
    await interaction.followup.send(embed=embed_ok("🎫 Ticket Criado!!", f"seu ticket foi aberto em {canal.mention}!!"), ephemeral=True)


class ArbFecharView(discord.ui.View):
    """Fecha o ticket da ARB e manda o transcript só na DM do Reality."""

    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Fechar Ticket", emoji="🔒", style=discord.ButtonStyle.red, custom_id="monstrao_arb_fechar")
    async def fechar(self, interaction: discord.Interaction, button: discord.ui.Button):
        canal, guild = interaction.channel, interaction.guild
        info = _tickets_dados(guild.id).get(str(canal.id))
        if not info or interaction.user.id not in (info["owner"], ARB_DONO_ID):
            await interaction.response.send_message(embed=embed_erro("só quem abriu ou o Reality pode fechar!!"), ephemeral=True)
            return
        if canal.id in _TICKETS_FECHANDO:
            await interaction.response.send_message(embed=embed_erro("já estou fechando!!"), ephemeral=True)
            return
        _TICKETS_FECHANDO.add(canal.id)
        try:
            await interaction.response.send_message("🔒 salvando e fechando o ticket...")
            agora = datetime.now(timezone.utc)
            try:
                conteudo, nome, total, _ = await gerar_transcript(
                    canal, info, TICKET_CENTRAIS["arb"], interaction.user, agora)
                dono = await interaction.client.fetch_user(ARB_DONO_ID)
                await dono.send(f"📄 ticket ARB **#{canal.name}** fechado ({total} mensagens)",
                                file=discord.File(io.BytesIO(conteudo), filename=nome))
            except Exception as ex:
                print(f"[arb] falha no transcript: {ex!r}")
                await canal.send("não consegui mandar o transcript na DM do Reality, então **não apaguei** o canal. "
                                 "Libera a DM e clica de novo.")
                return
            dados = _tickets_dados(guild.id)
            dados[str(canal.id)].update(aberto=False, fechado_por=interaction.user.id, fechado_em=agora.isoformat())
            _tickets_salvar(guild.id, dados)
            await asyncio.sleep(3)
            await canal.delete(reason=f"Ticket ARB fechado por {interaction.user}")
        finally:
            _TICKETS_FECHANDO.discard(canal.id)


# ══════════════════════════════════════════════════════════════════
#  🚀  INICIALIZAÇÃO
# ══════════════════════════════════════════════════════════════════

async def _main():
    async with bot:
        await bot.add_cog(VoiceMasterCog(bot))
        await bot.add_cog(ConfigCog(bot))
        await bot.add_cog(LogCog(bot))
        await bot.add_cog(CallRankingCog(bot))
        await bot.add_cog(WelcomeCog(bot))
        await bot.add_cog(DialogueCog(bot))
        await bot.add_cog(BirthdayCog(bot))
        await bot.add_cog(TicketCog(bot))
        await bot.add_cog(CorreioCog(bot))
        await bot.add_cog(PrivadoCog(bot))
        await bot.add_cog(ListaCog(bot))
        await bot.add_cog(ModeracaoCog(bot))
        await bot.add_cog(ArmadilhaCog(bot))
        await bot.add_cog(AnaliseCog(bot))
        await bot.add_cog(SedutoresCog(bot))
        await bot.add_cog(VigiaCanalCog(bot))

        # Registra as views persistentes (sobrevivem a restarts)
        bot.add_view(VMPainelView(bot.cogs["MonstraoVoiceMaster"]))
        for central_key in todas_chaves_centrais_existentes():
            bot.add_view(TicketPainelView(central_key, resolver_central_para_view(central_key)))
        bot.add_view(TicketFecharView())
        bot.add_view(TicketFecharReivindicarView())
        bot.add_view(FichaPreencherView())
        bot.add_view(BauView())
        bot.add_view(ArbFecharView())

        if not TOKEN:
            print("❌ ERRO: token não encontrado! Crie um .env com MONSTRAO_TOKEN=seu_token")
            return
        await bot.start(TOKEN)


if __name__ == "__main__":
    asyncio.run(_main())