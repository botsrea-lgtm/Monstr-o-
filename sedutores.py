"""Módulo do canal Sedutores. No bot principal: await bot.load_extension("sedutores")"""
import datetime as dt
import os
import re
import sqlite3

import discord
from discord.ext import commands, tasks

CANAL_ID = 1581205083910045807        # canal dos posts
CANAL_STAFF_ID = 1573875187689193634  # canal que recebe denúncias
CARGO_VENCEDOR_ID = 1581206505783300126  # ID do cargo "Sedutor da Semana"
BRASILIA = dt.timezone(dt.timedelta(hours=-3))

# banco na pasta persistente (volume do Railway), igual aos outros dados do Monstrão
DATA_DIR = os.getenv("DATA_DIR", "/data")
os.makedirs(DATA_DIR, exist_ok=True)
db = sqlite3.connect(os.path.join(DATA_DIR, "sedutores.db"))
db.executescript("""
CREATE TABLE IF NOT EXISTS posts(msg INTEGER PRIMARY KEY, autor INTEGER, insta TEXT, criado REAL);
CREATE TABLE IF NOT EXISTS likes(msg INTEGER, user INTEGER, PRIMARY KEY(msg, user));
CREATE TABLE IF NOT EXISTS estado(chave TEXT PRIMARY KEY, valor TEXT);
""")


def pausado():
    """Canal fechado de domingo 18h até segunda 10h (Brasília)."""
    a = dt.datetime.now(BRASILIA)
    return (a.weekday() == 6 and a.hour >= 18) or (a.weekday() == 0 and a.hour < 10)


def buscar(msg_id):
    return db.execute("SELECT autor, insta FROM posts WHERE msg=?", (msg_id,)).fetchone()


def total_likes(msg_id):
    return db.execute("SELECT COUNT(*) FROM likes WHERE msg=?", (msg_id,)).fetchone()[0]


def apagar_dados(msg_id):
    with db:
        db.execute("DELETE FROM posts WHERE msg=?", (msg_id,))
        db.execute("DELETE FROM likes WHERE msg=?", (msg_id,))


class InstaModal(discord.ui.Modal, title="Seu Instagram"):
    usuario = discord.ui.TextInput(label="Usuário (sem @, vazio para remover)",
                                   required=False, max_length=30)

    def __init__(self, msg):
        super().__init__()
        self.msg = msg

    async def on_submit(self, i: discord.Interaction):
        nome = self.usuario.value.strip().lstrip("@")
        if nome and not re.fullmatch(r"[A-Za-z0-9._]+", nome):
            return await i.response.send_message("Usuário inválido.", ephemeral=True)
        with db:
            db.execute("UPDATE posts SET insta=? WHERE msg=?", (nome or None, self.msg.id))
        await self.msg.edit(view=Post(total_likes(self.msg.id), nome))
        await i.response.send_message("Instagram atualizado.", ephemeral=True)


class Post(discord.ui.View):
    def __init__(self, likes=0, insta=None):
        super().__init__(timeout=None)
        self.curtir.label = str(likes)
        if insta:
            self.add_item(discord.ui.Button(label="Ver no Instagram",
                                            url=f"https://instagram.com/{insta}", row=1))

    async def interaction_check(self, i):
        if buscar(i.message.id):
            return True
        await i.response.send_message("Esse post não está mais disponível.", ephemeral=True)
        return False

    @discord.ui.button(emoji="❤️", style=discord.ButtonStyle.secondary, custom_id="sedutores_curtir")
    async def curtir(self, i, _):
        chave = (i.message.id, i.user.id)
        with db:
            if not db.execute("DELETE FROM likes WHERE msg=? AND user=?", chave).rowcount:
                db.execute("INSERT INTO likes VALUES(?,?)", chave)
        insta = buscar(i.message.id)[1]
        await i.response.edit_message(view=Post(total_likes(i.message.id), insta))

    @discord.ui.button(label="Meu Insta", emoji="📸", custom_id="sedutores_insta")
    async def insta(self, i, _):
        if i.user.id != buscar(i.message.id)[0]:
            return await i.response.send_message("Só o dono do post pode.", ephemeral=True)
        await i.response.send_modal(InstaModal(i.message))

    @discord.ui.button(emoji="🗑️", custom_id="sedutores_apagar")
    async def apagar(self, i, _):
        if i.user.id != buscar(i.message.id)[0] and not i.permissions.manage_messages:
            return await i.response.send_message("Sem permissão.", ephemeral=True)
        apagar_dados(i.message.id)
        await i.message.delete()

    @discord.ui.button(emoji="🚩", custom_id="sedutores_denunciar")
    async def denunciar(self, i, _):
        canal = i.client.get_channel(CANAL_STAFF_ID)
        if not canal:
            return await i.response.send_message("Chame a staff.", ephemeral=True)
        await canal.send(f"🚩 {i.user.mention} denunciou: {i.message.jump_url}")
        await i.response.send_message("Denúncia enviada.", ephemeral=True)


def ler_insta(texto):
    """Aceita @usuario ou link do perfil. "" = sem Instagram, None = inválido."""
    t = texto.strip()
    t = re.sub(r"^(https?://)?(www\.)?instagram\.com/", "", t, flags=re.I)
    t = t.split("?")[0].strip("/").lstrip("@")
    return t if not t or re.fullmatch(r"[A-Za-z0-9._]{1,30}", t) else None


class DetalhesModal(discord.ui.Modal, title="Seu post"):
    descricao = discord.ui.TextInput(label="Descrição (opcional)", required=False,
                                     max_length=500, style=discord.TextStyle.paragraph)
    perfil = discord.ui.TextInput(label="Link ou @ do Instagram (opcional)",
                                  required=False, max_length=200)

    def __init__(self, previa):
        super().__init__()
        self.previa = previa
        self.descricao.default = previa.embed.description
        self.perfil.default = previa.insta

    async def on_submit(self, i):
        insta = ler_insta(self.perfil.value)
        if insta is None:
            return await i.response.send_message("Link do Instagram inválido.", ephemeral=True)
        self.previa.insta = insta
        self.previa.embed.description = self.descricao.value
        self.previa.embed.set_image(url=f"attachment://{self.previa.foto}")
        await i.response.edit_message(embed=self.previa.embed)


class Previa(discord.ui.View):
    def __init__(self, autor, embed, foto):
        super().__init__(timeout=600)
        self.autor, self.embed, self.foto = autor, embed, foto
        self.insta = ""
        self.msg = None

    async def interaction_check(self, i):
        if i.user.id == self.autor.id:
            return True
        await i.response.send_message("Só quem enviou a foto pode usar.", ephemeral=True)
        return False

    async def on_timeout(self):
        try:
            await self.msg.delete()
        except discord.NotFound:
            pass

    @discord.ui.button(label="Descrição e Instagram", emoji="✏️")
    async def detalhes(self, i, _):
        await i.response.send_modal(DetalhesModal(self))

    @discord.ui.button(label="Enviar", emoji="✅", style=discord.ButtonStyle.success)
    async def publicar(self, i, _):
        if pausado():
            return await i.response.send_message(
                "O canal reabre segunda às 10h.", ephemeral=True)
        self.stop()
        with db:
            db.execute("INSERT INTO posts VALUES(?,?,?,?)",
                       (i.message.id, self.autor.id, self.insta or None,
                        i.created_at.timestamp()))
        self.embed.set_image(url=f"attachment://{self.foto}")
        await i.response.edit_message(content=None, embed=self.embed,
                                      view=Post(0, self.insta))
        await i.message.create_thread(
            name=f"💬 Comentários de {self.autor.display_name}"[:100])

    @discord.ui.button(label="Cancelar", emoji="✖️", style=discord.ButtonStyle.danger)
    async def cancelar(self, i, _):
        self.stop()
        await i.message.delete()


class Sedutores(commands.Cog):
    def __init__(self, bot):
        self.bot = bot
        self.semana.start()

    def cog_unload(self):
        self.semana.cancel()

    @commands.Cog.listener()
    async def on_message(self, m):
        if m.author.bot or m.channel.id != CANAL_ID:
            return
        foto = next((a for a in m.attachments
                     if (a.content_type or "").startswith("image/")), None)
        if not foto or pausado():
            return await m.delete()

        nome = "foto." + foto.filename.rsplit(".", 1)[-1].lower()
        arquivo = await foto.to_file(filename=nome)
        embed = discord.Embed(description=m.content[:500], color=0xE1306C)
        embed.set_author(name=m.author.display_name, icon_url=m.author.display_avatar.url)
        embed.set_image(url=f"attachment://{nome}")

        view = Previa(m.author, embed, nome)
        view.msg = await m.channel.send(
            f"{m.author.mention}, complete seu post e clique em **Enviar**.",
            embed=embed, file=arquivo, view=view)
        await m.delete()

    @commands.Cog.listener()
    async def on_raw_message_delete(self, payload):
        apagar_dados(payload.message_id)


    @tasks.loop(minutes=1)
    async def semana(self):
        agora = dt.datetime.now(BRASILIA)
        if agora.weekday() == 0 and agora.hour >= 10:
            await self.reabrir(agora.date().isoformat())
        if agora.weekday() != 6 or agora.hour < 18:  # domingo, a partir das 18h
            return
        hoje = agora.date().isoformat()
        if db.execute("SELECT 1 FROM estado WHERE chave='data' AND valor=?", (hoje,)).fetchone():
            return
        canal = self.bot.get_channel(CANAL_ID)
        if not canal:
            return
        corte = agora.replace(hour=18, minute=0, second=0, microsecond=0).timestamp()
        await self.anunciar(canal, corte)
        await self.limpar(canal, corte)
        with db:
            db.execute("INSERT OR REPLACE INTO estado VALUES('data',?)", (hoje,))

    async def reabrir(self, hoje):
        canal = self.bot.get_channel(CANAL_ID)
        if not canal or db.execute(
                "SELECT 1 FROM estado WHERE chave='reabriu' AND valor=?", (hoje,)).fetchone():
            return
        await canal.send(embed=discord.Embed(title="📸 Postagens liberadas!", color=0xE1306C))
        with db:
            db.execute("INSERT OR REPLACE INTO estado VALUES('reabriu',?)", (hoje,))

    async def anunciar(self, canal, corte):
        cargo = canal.guild.get_role(CARGO_VENCEDOR_ID)
        # tira o cargo do vencedor anterior, mesmo que não haja um novo
        anterior = db.execute("SELECT valor FROM estado WHERE chave='vencedor'").fetchone()
        if cargo and anterior:
            try:
                antigo = await canal.guild.fetch_member(int(anterior[0]))
                await antigo.remove_roles(cargo)
            except discord.NotFound:
                pass
        with db:
            db.execute("DELETE FROM estado WHERE chave='vencedor'")

        top = db.execute("""SELECT p.autor, COUNT(l.user) n FROM posts p
            JOIN likes l ON l.msg=p.msg WHERE p.criado<?
            GROUP BY p.msg ORDER BY n DESC, p.criado LIMIT 1""", (corte,)).fetchone()
        if not top:
            return
        autor_id, n = top
        if cargo:
            try:
                await (await canal.guild.fetch_member(autor_id)).add_roles(cargo)
            except discord.NotFound:
                pass
        embed = discord.Embed(title="🏆 Sedutor da Semana", color=0xE1306C,
                              description=f"<@{autor_id}> venceu com **{n}** ❤️")
        await canal.send(content=f"<@{autor_id}>", embed=embed)  # content notifica
        with db:
            db.execute("INSERT OR REPLACE INTO estado VALUES('vencedor',?)", (str(autor_id),))

    async def limpar(self, canal, corte):
        """Apaga os posts e seus tópicos de comentários."""
        for (msg_id,) in db.execute("SELECT msg FROM posts WHERE criado<?", (corte,)).fetchall():
            try:
                topico = await canal.guild.fetch_channel(msg_id)
                await topico.delete()
            except discord.NotFound:
                pass
            try:
                await canal.get_partial_message(msg_id).delete()
            except discord.NotFound:
                pass
            apagar_dados(msg_id)

    @semana.before_loop
    async def esperar(self):
        await self.bot.wait_until_ready()


async def setup(bot):
    bot.add_view(Post())  # botões continuam funcionando após reiniciar
    await bot.add_cog(Sedutores(bot))
