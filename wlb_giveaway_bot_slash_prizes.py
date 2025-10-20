import os
import asyncio
import random
import discord
from discord import app_commands
from discord.ext import commands

TOKEN = os.environ.get("DISCORD_TOKEN")
if not TOKEN:
    raise SystemExit("Please set DISCORD_TOKEN environment variable.")

GIVEAWAYS_CHANNEL = os.environ.get("GIVEAWAYS_CHANNEL", "giveaways")
TARGET_GUILD_ID = os.environ.get("GUILD_ID")
TARGET_GUILD = discord.Object(id=int(TARGET_GUILD_ID)) if TARGET_GUILD_ID else None

INTENTS = discord.Intents.default()
INTENTS.guilds = True
INTENTS.members = True
INTENTS.reactions = True

EMOJI_COIN = "🪙"
EMBED_FIELD_LIMIT = 1024  # Discord embed field value limit

class WLBSlashBot(commands.Bot):
    def __init__(self):
        super().__init__(command_prefix="!", intents=INTENTS)
        self.prizes = []  # in-memory only

    async def setup_hook(self):
        self.tree.add_command(prizes_group)
        if TARGET_GUILD:
            await self.tree.sync(guild=TARGET_GUILD)
        else:
            await self.tree.sync()

bot = WLBSlashBot()

@bot.event
async def on_ready():
    print(f"Logged in as {bot.user} ({bot.user.id}) — Slash giveaway bot (prizes visible) ready.")
    if TARGET_GUILD:
        print(f"Commands synced to guild id: {TARGET_GUILD.id}")
    else:
        print("Commands synced globally.")

def in_giveaways_channel(interaction: discord.Interaction) -> bool:
    return isinstance(interaction.channel, discord.abc.GuildChannel) and interaction.channel.name == GIVEAWAYS_CHANNEL

def format_prize_field(items: list[str]) -> str:
    """Format prizes into a bulleted list that respects the 1024-char embed field limit.
    If it would overflow, truncate and show how many more."""
    if not items:
        return "No prizes set."
    lines = []
    total = 0
    for i, it in enumerate(items):
        line = f"- {it}"
        extra = len(line) + (1 if lines else 0)  # +newline if not first
        if total + extra > EMBED_FIELD_LIMIT:
            more = len(items) - i
            lines.append(f"... and {more} more")
            break
        lines.append(line)
        total += extra
    return "\n".join(lines)

# ---------------- Slash commands ----------------

@app_commands.default_permissions(manage_guild=True)
class Prizes(app_commands.Group):
    def __init__(self):
        super().__init__(name="prizes", description="Manage giveaway prizes")

    @app_commands.command(name="add", description="Add a comma-separated list of prizes")
    @app_commands.describe(items='Comma-separated list (e.g., "Ghost Costume, 5m cash, 5x Xanax")')
    async def add(self, interaction: discord.Interaction, items: str):
        bot: WLBSlashBot = interaction.client  # type: ignore
        bot.prizes = [p.strip() for p in items.split(",") if p.strip()]
        embed = discord.Embed(title="🎁 Prizes Updated", description=f"Set {len(bot.prizes)} prize(s).")
        embed.add_field(name="Possible Prizes", value=format_prize_field(bot.prizes), inline=False)
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="show", description="Show the current prize list")
    @app_commands.describe(public="Post publicly in this channel (default: no, ephemeral to you)")
    async def show(self, interaction: discord.Interaction, public: bool = False):
        bot: WLBSlashBot = interaction.client  # type: ignore
        embed = discord.Embed(title="🎁 Current Prizes")
        embed.add_field(name="Possible Prizes", value=format_prize_field(bot.prizes), inline=False)
        if public:
            if not in_giveaways_channel(interaction):
                return await interaction.response.send_message(
                    f"Please use public prize lists only in #{GIVEAWAYS_CHANNEL}.",
                    ephemeral=True
                )
            await interaction.response.send_message(embed=embed)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)

    @app_commands.command(name="clear", description="Clear all prizes")
    async def clear(self, interaction: discord.Interaction):
        bot: WLBSlashBot = interaction.client  # type: ignore
        bot.prizes = []
        await interaction.response.send_message("🧹 Cleared prizes.", ephemeral=True)

prizes_group = Prizes()

@app_commands.default_permissions(manage_guild=True)
@app_commands.describe(minutes="How long entries remain open (in minutes)")
@app_commands.command(name="start", description="Open a giveaway and draw a random winner + random prize")
async def start(interaction: discord.Interaction, minutes: app_commands.Range[int, 1, 1440] = 30):
    bot: WLBSlashBot = interaction.client  # type: ignore

    if not in_giveaways_channel(interaction):
        return await interaction.response.send_message(
            f"Please run this in #{GIVEAWAYS_CHANNEL}.",
            ephemeral=True
        )

    if not bot.prizes:
        return await interaction.response.send_message(
            "Add prizes first with `/prizes add ...`",
            ephemeral=True
        )

    embed = discord.Embed(
        title="🎃 WLB Grave-Giveaway",
        description=f"Click the {EMOJI_COIN} to enter.\nCloses in **{minutes}** minute(s).",
    )
    embed.add_field(name=f"Possible Prizes ({len(bot.prizes)})", value=format_prize_field(bot.prizes), inline=False)

    await interaction.response.send_message(embed=embed)
    msg = await interaction.original_response()

    try:
        await msg.add_reaction(EMOJI_COIN)
    except discord.HTTPException:
        await interaction.followup.send("Couldn't add reaction; check Add Reactions/Read History perms.", ephemeral=True)
        return

    await interaction.followup.send(f"Giveaway started for {minutes} minute(s).", ephemeral=True)

    try:
        await asyncio.sleep(minutes * 60)
    except asyncio.CancelledError:
        return

    channel = interaction.channel
    if not isinstance(channel, (discord.TextChannel, discord.Thread)):
        return
    try:
        msg = await channel.fetch_message(msg.id)
    except discord.NotFound:
        return

    entrants = set()
    for reaction in msg.reactions:
        if str(reaction.emoji) == EMOJI_COIN:
            try:
                async for user in reaction.users():
                    if user.bot:
                        continue
                    entrants.add(user)
            except discord.HTTPException:
                pass

    if not entrants:
        await channel.send("No valid entrants. The grave keeps its treasures tonight…")
        return

    winner = random.choice(list(entrants))
    prize = random.choice(bot.prizes)
    await channel.send(f"🕯️ **Winner:** {winner.mention}\n🎁 **Prize:** *{prize}*")

    try:
        await msg.clear_reaction(EMOJI_COIN)
    except (discord.Forbidden, discord.HTTPException):
        pass

if TARGET_GUILD:
    bot.tree.add_command(start, guild=TARGET_GUILD)

if __name__ == "__main__":
    bot.run(TOKEN)
