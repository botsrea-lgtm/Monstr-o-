# ══════════════════════════════════════════════════════════════════
#  🔍  MODO DE ANÁLISE — CANAL ESPECIAL + PONTE DE LÓGICA
# ══════════════════════════════════════════════════════════════════
#
#  Como funciona:
#    • no canal CANAL_ANALISE_ID, qualquer mensagem de uma pessoa coloca o
#      Monstrão em MODO DE ANÁLISE pra ela, por 10 minutos (mesmo timer do castigo)
#    • durante o modo de análise ele faz VÁRIOS TIPOS de interação a cada mensagem
#      (reações, "analisando..." que vira resultado, mini-relatório, comentários)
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
