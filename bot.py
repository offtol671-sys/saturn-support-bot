import discord
from discord import app_commands, ui

# === НАСТРОЙКИ (ВПИШИТЕ СВОИ ID И ТОКЕН) ===
GUILD_ID = 1501551009661583390           # ID вашего сервера
LOG_CHANNEL_ID = 1585750598207414373     # ID канала для логов верификации
REVIEWS_CHANNEL_ID = 1585769791526928434 # ID канала для отзывов о саппортах

SUPPORT_ROLE_ID = 1585045145236144330    # ID роли саппорта
MALE_ROLE_ID = 1585044740678750290       # ID роли "Мужской пол"
FEMALE_ROLE_ID = 1585044949790101694     # ID роли "Женский пол"
UNVERIFIED_ROLE_ID = 0                  # ID роли новичка (если нужно снимать, иначе 0)

BANNER_URL = "https://cdn.discordapp.com/attachments/1582440200435531937/1585772188009758750/image_95ec00fe.jpg?ex=6b2ee0ef&is=6b2d8f6f&hm=d419273fd2b6876371c41211d5306ba73f04bfea5216f37287010ce5e62a6d87&" # Ссылка на баннер
import os
TOKEN = os.getenv("TOKEN")
# ==========================================

class MyBot(discord.Client):
    def __init__(self):
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(intents=intents)
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        await self.tree.sync()

bot = MyBot()

class ReviewTextModal(ui.Modal):
    comment = ui.TextInput(
        label="Ваш комментарий о работе саппорта",
        placeholder="Напишите, как прошла верификация (можно оставить пустым)...",
        style=discord.TextStyle.paragraph,
        required=False,
        max_length=500
    )

    def __init__(self, rating: int, moderator: discord.Member, guild: discord.Guild, original_message: discord.Message):
        super().__init__(title=f"Отзыв • Оценка: {rating} из 5")
        self.rating = rating
        self.moderator = moderator
        self.guild = guild
        self.original_message = original_message

    async def on_submit(self, interaction: discord.Interaction):
        reviews_channel = self.guild.get_channel(REVIEWS_CHANNEL_ID)
        if not reviews_channel:
            try:
                reviews_channel = await self.guild.fetch_channel(REVIEWS_CHANNEL_ID)
            except Exception as e:
                await interaction.response.send_message(f"❌ Ошибка: не найден канал отзывов (`{e}`). Проверьте REVIEWS_CHANNEL_ID.", ephemeral=True)
                return

        comment_text = self.comment.value.strip() if self.comment.value else "Без комментария"
        stars = "⭐" * self.rating
        embed = discord.Embed(title="Новый отзыв о саппорте", color=discord.Color.gold())
        embed.set_thumbnail(url=self.moderator.display_avatar.url)
        embed.add_field(name="Саппорт", value=f"{self.moderator.mention} (`{self.moderator.id}`)", inline=True)
        embed.add_field(name="Оценка", value=f"{stars} ({self.rating}/5)", inline=True)
        embed.add_field(name="Комментарий участника", value=f"{interaction.user.mention}:\n{comment_text}", inline=False)

        try:
            await reviews_channel.send(embed=embed)
        except Exception as e:
            await interaction.response.send_message(f"❌ Бот не смог отправить отзыв в канал: `{e}`. Дайте боту права в этом канале!", ephemeral=True)
            return

        await self.original_message.edit(
            content=f"✅ Спасибо! Ваша оценка (**{self.rating}/5** {'⭐' * self.rating}) и комментарий отправлены.",
            embed=None,
            view=None
        )
        await interaction.response.send_message("Ваш отзыв успешно опубликован!", ephemeral=True)

class RatingView(ui.View):
    def __init__(self, moderator: discord.Member, guild: discord.Guild):
        super().__init__(timeout=86400)
        self.moderator = moderator
        self.guild = guild

    async def open_modal(self, interaction: discord.Interaction, rating: int):
        await interaction.response.send_modal(ReviewTextModal(rating, self.moderator, self.guild, interaction.message))

    @ui.button(label="1 ⭐", style=discord.ButtonStyle.secondary, row=0)
    async def rate_1(self, interaction: discord.Interaction, button: ui.Button):
        await self.open_modal(interaction, 1)

    @ui.button(label="2 ⭐", style=discord.ButtonStyle.secondary, row=0)
    async def rate_2(self, interaction: discord.Interaction, button: ui.Button):
        await self.open_modal(interaction, 2)

    @ui.button(label="3 ⭐", style=discord.ButtonStyle.secondary, row=0)
    async def rate_3(self, interaction: discord.Interaction, button: ui.Button):
        await self.open_modal(interaction, 3)

    @ui.button(label="4 ⭐", style=discord.ButtonStyle.secondary, row=0)
    async def rate_4(self, interaction: discord.Interaction, button: ui.Button):
        await self.open_modal(interaction, 4)

    @ui.button(label="5 ⭐", style=discord.ButtonStyle.success, row=0)
    async def rate_5(self, interaction: discord.Interaction, button: ui.Button):
        await self.open_modal(interaction, 5)

class VerifyPanel(ui.View):
    def __init__(self, target: discord.Member, moderator: discord.Member):
        super().__init__(timeout=300)
        self.target = target
        self.moderator = moderator
        self.selected_gender = None

    async def interaction_check(self, interaction: discord.Interaction) -> bool:
        if interaction.user.id != self.moderator.id:
            await interaction.response.send_message("Нажимать кнопки может только саппорт, открывший панель.", ephemeral=True)
            return False
        return True

    async def send_log(self, guild: discord.Guild, status: str, color: discord.Color):
        log_channel = guild.get_channel(LOG_CHANNEL_ID)
        if log_channel:
            embed = discord.Embed(title="Лог верификации", color=color)
            embed.add_field(name="Участник", value=f"{self.target.mention} (`{self.target.id}`)", inline=True)
            embed.add_field(name="Саппорт", value=f"{self.moderator.mention}", inline=True)
            embed.add_field(name="Итог", value=status, inline=False)
            await log_channel.send(embed=embed)

    @ui.button(label="Мужской", style=discord.ButtonStyle.secondary, row=0)
    async def male_btn(self, interaction: discord.Interaction, button: ui.Button):
        self.selected_gender = "Мужской"
        self.male_btn.style = discord.ButtonStyle.primary
        self.female_btn.style = discord.ButtonStyle.secondary
        self.verify_btn.disabled = False
        await interaction.response.edit_message(view=self)

    @ui.button(label="Женский", style=discord.ButtonStyle.secondary, row=0)
    async def female_btn(self, interaction: discord.Interaction, button: ui.Button):
        self.selected_gender = "Женский"
        self.female_btn.style = discord.ButtonStyle.primary
        self.male_btn.style = discord.ButtonStyle.secondary
        self.verify_btn.disabled = False
        await interaction.response.edit_message(view=self)

    @ui.button(label="Верифнуть", style=discord.ButtonStyle.success, row=0, disabled=True)
    async def verify_btn(self, interaction: discord.Interaction, button: ui.Button):
        if not self.selected_gender:
            await interaction.response.send_message("Сначала выберите пол участника!", ephemeral=True)
            return

        role_id = MALE_ROLE_ID if self.selected_gender == "Мужской" else FEMALE_ROLE_ID
        gender_role = interaction.guild.get_role(role_id)
        unverified_role = interaction.guild.get_role(UNVERIFIED_ROLE_ID) if UNVERIFIED_ROLE_ID else None

        if not gender_role:
            await interaction.response.send_message("❌ Ошибка: роль пола не найдена! Проверьте MALE_ROLE_ID и FEMALE_ROLE_ID в коде.", ephemeral=True)
            return

        try:
            await self.target.add_roles(gender_role, reason=f"Верифицирован ({self.selected_gender}): {interaction.user}")
            if unverified_role and unverified_role in self.target.roles:
                await self.target.remove_roles(unverified_role)
        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ Нет прав выдать роль! Перетащите роль бота ВЫШЕ ролей пола в Настройках сервера -> Роли.",
                ephemeral=True
            )
            return

        dm_status = "Запрос на отзыв (1–5 ⭐ + комментарий) отправлен в ЛС."
        try:
            dm_embed = discord.Embed(
                title="Верификация пройдена!",
                description=(
                    f"Вы успешно прошли верификацию на сервере **{interaction.guild.name}**.\n"
                    f"Вас проверял саппорт: {self.moderator.mention} (**{self.moderator.display_name}**).\n\n"
                    f"Выберите оценку от **1 до 5** ниже, чтобы оставить комментарий о его работе:"
                ),
                color=discord.Color.green()
            )
            await self.target.send(embed=dm_embed, view=RatingView(self.moderator, interaction.guild))
        except discord.Forbidden:
            dm_status = "⚠️ У участника закрыты ЛС (запрос на отзыв не доставлен)."

        await self.send_log(interaction.guild, f"✅ Верифицирован (Роль: {self.selected_gender})", discord.Color.green())
        await interaction.response.edit_message(
            content=f"✅ Участник {self.target.mention} успешно верифицирован (Пол: **{self.selected_gender}**).\n{dm_status}",
            embed=None,
            view=None
        )

    @ui.button(label="Недопуск", style=discord.ButtonStyle.danger, row=0)
    async def deny_btn(self, interaction: discord.Interaction, button: ui.Button):
        try:
            await self.target.send(f"Вы не прошли верификацию на сервере **{interaction.guild.name}**.")
        except discord.Forbidden:
            pass

        try:
            await self.target.kick(reason=f"Недопуск на верификации ({interaction.user})")
        except discord.Forbidden:
            await interaction.response.send_message(
                "❌ Не удалось кикнуть участника: у бота не хватает прав или роль участника выше роли бота.",
                ephemeral=True
            )
            return
            await self.send_log(interaction.guild, "❌ Недопуск (участник кикнут с сервера)", discord.Color.red())
        await interaction.response.edit_message(
            content=f"❌ Участник **{self.target}** (`{self.target.id}`) получил недопуск и был кикнут с сервера.",
            embed=None,
            view=None
        )

@bot.tree.command(name="verify", description="Открыть панель верификации участника")
@app_commands.describe(member="Выберите участника для верификации")
async def verify(interaction: discord.Interaction, member: discord.Member):
    support_role = interaction.guild.get_role(SUPPORT_ROLE_ID)
    is_admin = interaction.user.guild_permissions.administrator

    if not is_admin and (not support_role or support_role not in interaction.user.roles):
        await interaction.response.send_message("У вас нет прав саппорта для использования этой команды.", ephemeral=True)
        return

    embed = discord.Embed(title="Панель верификации", color=discord.Color.blurple())
    embed.set_thumbnail(url=member.display_avatar.url)
    if BANNER_URL.startswith("http"):
        embed.set_image(url=BANNER_URL)
    embed.add_field(name="Участник", value=f"{member.mention} (`{member.id}`)", inline=False)
    embed.add_field(name="Аккаунт создан", value=discord.utils.format_dt(member.created_at, style="R"), inline=True)
    if member.joined_at:
        embed.add_field(name="Зашёл на сервер", value=discord.utils.format_dt(member.joined_at, style="R"), inline=True)

    await interaction.response.send_message(embed=embed, view=VerifyPanel(member, interaction.user), ephemeral=True)

@bot.event
async def on_ready():
    print(f"Бот {bot.user} успешно запущен!")

bot.run(TOKEN)

