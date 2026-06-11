import sys
import subprocess

# ── Auto-install system packages ──────────────────────────────────────────────
try:
    subprocess.check_call(["apt-get", "update", "-q"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.check_call(["apt-get", "install", "-y", "-q", "libopus0"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
except Exception:
    pass

# ── Auto-install Python dependencies ─────────────────────────────────────────
_REQUIRED = [
    "discord.py>=2.4.0",
    "aiohttp>=3.9.0",
    "aiomysql>=0.2.0",
]
subprocess.check_call(
    [sys.executable, "-m", "pip", "install", "--quiet", "--upgrade"] + _REQUIRED,
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
)

import os as _os
import time
import uuid
import random as _random
import urllib.parse
import asyncio
import re
import aiohttp
import aiomysql
import discord
from datetime import timedelta
from discord.ext import commands, tasks
from discord import app_commands

# ── Token ─────────────────────────────────────────────────────────────────────
TOKEN = sys.argv[1] if len(sys.argv) > 1 else ""

# ── Database config ───────────────────────────────────────────────────────────
DB_HOST = _os.environ.get("DB_HOST", "176.100.37.77")
DB_PORT = int(_os.environ.get("DB_PORT", "3306"))
DB_USER = _os.environ.get("DB_USER", "u29468_ZoQEZpie6X")
DB_PASS = _os.environ.get("DB_PASS", "Em!hWBs.ulISvINZsZIQ7Ja!")
DB_NAME = _os.environ.get("DB_NAME", "s29468_giveaway_hangout")

# ── Constants ─────────────────────────────────────────────────────────────────
DEAD_CHAT_ROLE_ID   = 1482400559406518342
DEAD_CHAT_COOLDOWN  = 3 * 60 * 60
COOKIE_COOLDOWN     = 1 * 60 * 60
AI_COOLDOWN_SECS    = 7
AI_API_URL          = "https://ai-api-nerd.netlify.app/api/ai"
WELCOME_CHANNEL_ID  = 1482344134156222464
WELCOME_BG_URL      = "https://i.ibb.co/21SGgJbM/Chat-GPT-Image-May-17-2026-03-21-23-AM.png"
USER_AGENT          = (
    "Mozilla/5.0 (Linux; Android 10; Pixel 3 XL) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/140.0.7339.124 Mobile Safari/537.36 EdgA/139.0.3405.125"
)

# ── Economy constants ─────────────────────────────────────────────────────────
CURRENCY      = "🪙 Hangout Coins"
CURRENCY_SYM  = "🪙"
DAILY_AMOUNT  = 200
DAILY_CD      = 86400
WORK_CD       = 3600
WORK_AMOUNTS  = (50, 250)
ROB_CD        = 1800
ROB_WIN_CHANCE= 0.40
TRANSFER_TAX  = 0.05
GAMBLE_MIN    = 10

_WORK_MESSAGES = [
    "You cleaned the server halls", "You hosted a giveaway event",
    "You helped someone in chat", "You moderated some channels",
    "You organised the roles", "You wrote server announcements",
    "You designed a new banner", "You created invite links",
    "You welcomed new members", "You set up some bots",
]

# ── Bot setup ─────────────────────────────────────────────────────────────────
intents = discord.Intents.default()
intents.members         = True
intents.message_content = True

bot = commands.Bot(command_prefix="!", intents=intents)
ai_cooldown: dict[int, float] = {}

# ══════════════════════════════════════════════════════════════════════════════
# DATABASE
# ══════════════════════════════════════════════════════════════════════════════

async def get_db_pool():
    return await aiomysql.create_pool(
        host=DB_HOST, port=DB_PORT,
        user=DB_USER, password=DB_PASS,
        db=DB_NAME, autocommit=True,
    )

async def db_init(pool: aiomysql.Pool) -> None:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("""CREATE TABLE IF NOT EXISTS cooldowns (
                guild_id BIGINT NOT NULL, command VARCHAR(64) NOT NULL,
                last_used BIGINT NOT NULL, PRIMARY KEY (guild_id, command))""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS server_vars (
                guild_id BIGINT NOT NULL, var_key VARCHAR(64) NOT NULL,
                var_value BIGINT NOT NULL DEFAULT 0, PRIMARY KEY (guild_id, var_key))""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS user_vars (
                guild_id BIGINT NOT NULL, user_id BIGINT NOT NULL,
                var_key VARCHAR(64) NOT NULL, var_value BIGINT NOT NULL DEFAULT 0,
                PRIMARY KEY (guild_id, user_id, var_key))""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS reminders (
                id BIGINT AUTO_INCREMENT PRIMARY KEY, guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL, channel_id BIGINT NOT NULL,
                remind_at BIGINT NOT NULL, message TEXT NOT NULL)""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS afk_status (
                guild_id BIGINT NOT NULL, user_id BIGINT NOT NULL,
                reason TEXT, set_at BIGINT NOT NULL, PRIMARY KEY (guild_id, user_id))""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS giveaways (
                id BIGINT AUTO_INCREMENT PRIMARY KEY, guild_id BIGINT NOT NULL,
                channel_id BIGINT NOT NULL, message_id BIGINT, prize VARCHAR(255) NOT NULL,
                end_at BIGINT NOT NULL, winner_count INT NOT NULL DEFAULT 1,
                host_id BIGINT NOT NULL, ended TINYINT NOT NULL DEFAULT 0)""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS economy (
                guild_id BIGINT NOT NULL, user_id BIGINT NOT NULL,
                balance BIGINT NOT NULL DEFAULT 0, last_daily BIGINT NOT NULL DEFAULT 0,
                last_work BIGINT NOT NULL DEFAULT 0, PRIMARY KEY (guild_id, user_id))""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS store_items (
                id BIGINT AUTO_INCREMENT PRIMARY KEY, guild_id BIGINT NOT NULL,
                name VARCHAR(100) NOT NULL, role_id BIGINT NOT NULL, price BIGINT NOT NULL,
                UNIQUE KEY uq_store (guild_id, name))""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS warnings (
                id BIGINT AUTO_INCREMENT PRIMARY KEY, guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL, mod_id BIGINT NOT NULL,
                reason TEXT NOT NULL, created_at BIGINT NOT NULL)""")
            await cur.execute("""CREATE TABLE IF NOT EXISTS guild_settings (
                guild_id BIGINT NOT NULL, setting_key VARCHAR(64) NOT NULL,
                setting_val VARCHAR(255) NOT NULL, PRIMARY KEY (guild_id, setting_key))""")

async def server_var_get(pool: aiomysql.Pool, guild_id: int, key: str) -> int:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT var_value FROM server_vars WHERE guild_id=%s AND var_key=%s", (guild_id, key))
            row = await cur.fetchone()
            return row[0] if row else 0

async def server_var_set(pool: aiomysql.Pool, guild_id: int, key: str, value: int) -> None:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO server_vars (guild_id, var_key, var_value) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE var_value=%s",
                (guild_id, key, value, value),
            )

async def user_var_get(pool: aiomysql.Pool, guild_id: int, user_id: int, key: str) -> int:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT var_value FROM user_vars WHERE guild_id=%s AND user_id=%s AND var_key=%s", (guild_id, user_id, key))
            row = await cur.fetchone()
            return row[0] if row else 0

async def user_var_increment(pool: aiomysql.Pool, guild_id: int, user_id: int, key: str) -> None:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO user_vars (guild_id, user_id, var_key, var_value) VALUES (%s,%s,%s,1) ON DUPLICATE KEY UPDATE var_value=var_value+1",
                (guild_id, user_id, key),
            )

async def user_var_leaderboard(pool: aiomysql.Pool, guild_id: int, key: str, limit: int = 10) -> list[tuple[int, int]]:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT user_id, var_value FROM user_vars WHERE guild_id=%s AND var_key=%s ORDER BY var_value DESC LIMIT %s",
                (guild_id, key, limit),
            )
            return await cur.fetchall()

async def cooldown_get(pool: aiomysql.Pool, guild_id: int, command: str) -> int:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT last_used FROM cooldowns WHERE guild_id=%s AND command=%s", (guild_id, command))
            row = await cur.fetchone()
            return row[0] if row else 0

async def cooldown_set(pool: aiomysql.Pool, guild_id: int, command: str) -> None:
    now = int(time.time())
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO cooldowns (guild_id, command, last_used) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE last_used=%s",
                (guild_id, command, now, now),
            )

def fmt_remaining(seconds: float) -> tuple[int, int, int]:
    h = int(seconds // 3600)
    m = int((seconds % 3600) // 60)
    s = int(seconds % 60)
    return h, m, s

def gen_uuid() -> str:
    return str(uuid.uuid4())

def _parse_duration(s: str) -> int | None:
    m = re.fullmatch(r"(\d+)\s*([smhd]?)", s.strip().lower())
    if not m:
        return None
    val, unit = int(m.group(1)), m.group(2)
    return val * {"s": 1, "m": 60, "h": 3600, "d": 86400, "": 1}[unit]

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: dead chat
# ══════════════════════════════════════════════════════════════════════════════

async def _dead_chat(source, message_text: str, is_slash: bool) -> None:
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    guild_id = source.guild.id  # type: ignore[union-attr]
    last_used = await cooldown_get(pool, guild_id, "dead_chat")
    remaining = DEAD_CHAT_COOLDOWN - (int(time.time()) - last_used)
    if remaining > 0:
        h, m, s = fmt_remaining(remaining)
        msg = f"You can ping dead chat in next {h}h/{m}m/{s}s!"
        if is_slash: await source.response.send_message(msg, ephemeral=True)
        else: await source.reply(msg)
        return
    await cooldown_set(pool, guild_id, "dead_chat")
    username = source.user.display_name if is_slash else source.author.display_name
    content = (f"# Chat revival!\n{username} has called <@&{DEAD_CHAT_ROLE_ID}>!\n"
               f"He said {message_text}\n-# This command is on cooldown for next 3 hours.")
    if is_slash: await source.response.send_message(content)
    else: await source.send(content)

@bot.tree.command(name="dead_chat", description="Revive the dead chat (3-hour cooldown per server)")
@app_commands.describe(message="Your revival message")
async def slash_dead_chat(interaction: discord.Interaction, message: str):
    await _dead_chat(interaction, message, is_slash=True)

@bot.command(name="dead")
async def prefix_dead_chat(ctx: commands.Context, sub: str = "", *, rest: str = ""):
    if sub.lower() == "chat":
        await _dead_chat(ctx, rest, is_slash=False)

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: ping
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="ping", description="Check the bot's latency and database response time")
async def slash_ping(interaction: discord.Interaction):
    await interaction.response.defer()
    ws_ms = round(bot.latency * 1000)
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    t0 = time.perf_counter()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT 1")
    db_ms = round((time.perf_counter() - t0) * 1000)
    embed = discord.Embed(title="🏓 Pong!", color=0x5865F2)
    embed.add_field(name="WebSocket", value=f"`{ws_ms} ms`", inline=True)
    embed.add_field(name="Database",  value=f"`{db_ms} ms`", inline=True)
    await interaction.followup.send(embed=embed)

@bot.command(name="ping")
async def prefix_ping(ctx: commands.Context):
    ws_ms = round(bot.latency * 1000)
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    t0 = time.perf_counter()
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT 1")
    db_ms = round((time.perf_counter() - t0) * 1000)
    await ctx.send(f"🏓 Pong!\nWebSocket: `{ws_ms} ms` | Database: `{db_ms} ms`")

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: member count
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="member_count", description="Show the current server member count")
async def slash_member_count(interaction: discord.Interaction):
    await interaction.response.send_message(f"We have {interaction.guild.member_count} members in the server right now!")  # type: ignore[union-attr]

@bot.command(name="member")
async def prefix_member_count(ctx: commands.Context, sub: str = ""):
    if sub.lower() == "count":
        await ctx.send(f"We have {ctx.guild.member_count} members in the server right now!")  # type: ignore[union-attr]

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: whos (Roblox lookup)
# ══════════════════════════════════════════════════════════════════════════════

async def _whos(source, query: str, is_slash: bool) -> None:
    headers = {"User-Agent": USER_AGENT, "Accept": "application/json", "Origin": "https://www.roblox.com"}
    async with aiohttp.ClientSession() as session:
        if query.isdigit():
            uid = query
        else:
            enc = urllib.parse.quote(query, safe="")
            g_uuid = gen_uuid()
            url = (f"https://apis.roblox.com/search-api/omni-search"
                   f"?searchQuery={enc}&verticalType=user&pageToken=&globalSessionId={g_uuid}&sessionId={g_uuid}")
            try:
                async with session.get(url, headers=headers) as r:
                    data = await r.json()
                    results = data.get("searchResults", [])
                    if not results or not results[0].get("contents"):
                        raise ValueError("no results")
                    uid = str(results[0]["contents"][0]["contentId"])
            except Exception:
                msg = "Can't find the user."
                if is_slash: await source.followup.send(msg)
                else: await source.reply(msg)
                return
        av1 = av2 = None
        payload = [
            {"requestId": None, "type": "AvatarHeadShot", "targetId": int(uid), "format": "png", "size": "150x150"},
            {"requestId": None, "type": "Avatar",          "targetId": int(uid), "format": "png", "size": "352x352"},
        ]
        try:
            async with session.post("https://thumbnails.roblox.com/v1/batch",
                                    json=payload, headers={**headers, "Content-Type": "application/json"}) as r:
                tdata = await r.json()
                items = tdata.get("data", [])
                if items: av1 = items[0].get("imageUrl")
                if len(items) > 1: av2 = items[1].get("imageUrl")
        except Exception:
            pass
        try:
            async with session.get(f"https://users.roblox.com/v1/users/{uid}", headers={"User-Agent": USER_AGENT}) as r:
                profile = await r.json()
        except Exception:
            msg = "Can't find the user."
            if is_slash: await source.followup.send(msg)
            else: await source.reply(msg)
            return
        embed = discord.Embed(title=profile.get("displayName", ""), url=f"https://www.roblox.com/users/{uid}/profile",
                              description=profile.get("description") or "", color=0xA09FFF)
        embed.set_author(name=profile.get("name", ""), icon_url=av1 or discord.utils.MISSING)
        if av2: embed.set_thumbnail(url=av2)
        embed.set_footer(text=profile.get("created", ""),
                         icon_url="https://images.rbxcdn.com/7c5fe83dffa97250aaddd54178900ea7.png")
        if is_slash: await source.followup.send(embed=embed)
        else: await source.reply(embed=embed)

@bot.tree.command(name="whos", description="Look up a Roblox user by username or user ID")
@app_commands.describe(roblox_username="Roblox username or numeric user ID")
async def slash_whos(interaction: discord.Interaction, roblox_username: str):
    await interaction.response.defer()
    await _whos(interaction, roblox_username, is_slash=True)

@bot.command(name="whos")
async def prefix_whos(ctx: commands.Context, *, query: str = ""):
    if not query:
        await ctx.reply(f"Usage:\n```js\n{ctx.invoked_with} 140258990\n{ctx.invoked_with} kreekcraft\n```")
        return
    async with ctx.typing():
        await _whos(ctx, query, is_slash=False)

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: information
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="information", description="Display detailed server information")
async def slash_information(interaction: discord.Interaction):
    guild = interaction.guild
    if guild is None:
        await interaction.response.send_message("This command must be used inside a server.", ephemeral=True)
        return
    created_ts = int((guild.id / 4194304 + 1420070400000) / 1000)
    owner = guild.owner
    embed = discord.Embed(color=0xFFFFFF)
    embed.title = guild.name
    embed.description = "\n".join([
        f"*{guild.description or 'This server has no description.'}*", "",
        "### 📅 Creation Details",
        f"**Server created**: <t:{created_ts}:R>", f"**Exact date**: <t:{created_ts}:D>", "",
        "### 👑 Owner Details",
        f"**Username**: @{owner.name if owner else 'Unknown'}",
        f"**Display name**: {owner.display_name if owner else 'Unknown'}",
        f"**ID**: {guild.owner_id}", "",
        "### 🗂️ General Details",
        f"**Members**: {guild.member_count} members",
        f"**Roles**: {len(guild.roles)} roles",
        f"**Emojis**: {len(guild.emojis)} emojis",
    ])
    if guild.icon: embed.set_thumbnail(url=guild.icon.url)
    if guild.banner: embed.set_image(url=guild.banner.url)
    await interaction.response.send_message(embed=embed)

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: ai
# ══════════════════════════════════════════════════════════════════════════════

async def _ai(source, prompt: str, user_id: int, is_slash: bool, deferred: bool = False) -> None:
    now = time.time()
    if now - ai_cooldown.get(user_id, 0) < AI_COOLDOWN_SECS:
        remaining = AI_COOLDOWN_SECS - (now - ai_cooldown.get(user_id, 0))
        msg = f"*Hey, wait {remaining:.1f}s before trying again!*"
        if is_slash:
            fn = source.followup.send if deferred else source.response.send_message
            await fn(msg, ephemeral=True)
        else:
            await source.reply(msg)
        return
    ai_cooldown[user_id] = now
    encoded = urllib.parse.quote(prompt, safe="")
    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(AI_API_URL, json={"prompt": encoded},
                                    headers={"Content-Type": "application/json"}) as r:
                status = r.status
                result = await r.json()
        except Exception as exc:
            status = 500
            result = {"error": str(exc)}
    if status == 200:
        content = result.get("choices", [{}])[0].get("message", {}).get("content", "No response.")
        embed = discord.Embed(description=content, color=discord.Color.blurple())
    else:
        embed = discord.Embed(title="Error Encountered", color=discord.Color.red())
        embed.description = f"An error was encountered!\nError: {result.get('error', 'Unknown error')}"
    if is_slash:
        fn = source.followup.send if deferred else source.response.send_message
        await fn(embed=embed)
    else:
        await source.reply(embed=embed)

@bot.tree.command(name="ai", description="Chat with AI")
@app_commands.describe(message="Your prompt or question")
async def slash_ai(interaction: discord.Interaction, message: str):
    await interaction.response.defer()
    await _ai(interaction, message, interaction.user.id, is_slash=True, deferred=True)

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: cookie
# ══════════════════════════════════════════════════════════════════════════════

_DIGIT_EMOJI = {"0":"0️⃣","1":"1️⃣","2":"2️⃣","3":"3️⃣","4":"4️⃣","5":"5️⃣","6":"6️⃣","7":"7️⃣","8":"8️⃣","9":"9️⃣"}
def _to_digit_emoji(n: int) -> str:
    return "".join(_DIGIT_EMOJI[d] for d in str(n))

async def _cookie_eat(source, is_slash: bool) -> None:
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    guild_id = source.guild.id
    user_id  = source.user.id if is_slash else source.author.id
    last_used = await cooldown_get(pool, guild_id, f"cookie:{user_id}")
    remaining = COOKIE_COOLDOWN - (int(time.time()) - last_used)
    if remaining > 0:
        h, m, s = fmt_remaining(remaining)
        msg = f"You can eat cookie in {h}h or {m}m or {s}s! :("
        if is_slash: await source.response.send_message(msg, ephemeral=True)
        else: await source.reply(msg)
        return
    current = await server_var_get(pool, guild_id, "cookie")
    new_total = current + 1
    await server_var_set(pool, guild_id, "cookie", new_total)
    await user_var_increment(pool, guild_id, user_id, "cookie_uses")
    await cooldown_set(pool, guild_id, f"cookie:{user_id}")
    msg = f"We now have `{new_total}` cookie 🍪"
    if is_slash: await source.response.send_message(msg)
    else: await source.send(msg)

async def _cookie_count(source, is_slash: bool) -> None:
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    total = await server_var_get(pool, source.guild.id, "cookie")
    emoji_n = _to_digit_emoji(total) if total > 0 else "0️⃣"
    msg = f"🍪 This server has used `!cookie` {emoji_n} times!"
    if is_slash:
        await source.response.send_message(msg)
        msg_obj = await source.original_response()
        await msg_obj.add_reaction("🍪")
    else:
        sent = await source.send(msg)
        await sent.add_reaction("🍪")

async def _cookie_leaderboard(source, is_slash: bool) -> None:
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    rows = await user_var_leaderboard(pool, source.guild.id, "cookie_uses", limit=10)
    if not rows:
        msg = "Nobody has eaten a cookie yet! Use `!cookie` to start."
        if is_slash: await source.response.send_message(msg)
        else: await source.send(msg)
        return
    medals = ["🥇", "🥈", "🥉"]
    lines = []
    for rank, (uid, count) in enumerate(rows, start=1):
        medal = medals[rank-1] if rank <= 3 else f"`#{rank}`"
        member = source.guild.get_member(uid)
        name = member.display_name if member else f"<@{uid}>"
        lines.append(f"{medal} **{name}** — {count} 🍪")
    embed = discord.Embed(title="🍪 Cookie Leaderboard", description="\n".join(lines), color=0xD4A373)
    embed.set_footer(text="Who will be the cookie champion?")
    if is_slash: await source.response.send_message(embed=embed)
    else: await source.send(embed=embed)

@bot.tree.command(name="cookie", description="Eat a cookie! (1-hour cooldown per person)")
async def slash_cookie(interaction: discord.Interaction):
    await _cookie_eat(interaction, is_slash=True)

@bot.tree.command(name="cookie_count", description="See how many cookies the server has eaten in total")
async def slash_cookie_count(interaction: discord.Interaction):
    await _cookie_count(interaction, is_slash=True)

@bot.tree.command(name="cookie_leaderboard", description="See who has eaten the most cookies")
async def slash_cookie_leaderboard(interaction: discord.Interaction):
    await _cookie_leaderboard(interaction, is_slash=True)

@bot.command(name="cookie")
async def prefix_cookie(ctx: commands.Context, sub: str = ""):
    if sub.lower() == "count": await _cookie_count(ctx, is_slash=False)
    elif sub.lower() in ("leaderboard", "lb", "top"): await _cookie_leaderboard(ctx, is_slash=False)
    elif sub == "": await _cookie_eat(ctx, is_slash=False)
    else: await ctx.reply("Unknown subcommand. Try `!cookie`, `!cookie count`, or `!cookie leaderboard`.")

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: serverinfo / userinfo / avatar
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="serverinfo", description="Show detailed info about this server")
async def slash_serverinfo(interaction: discord.Interaction):
    g = interaction.guild
    if not g:
        await interaction.response.send_message("Use in a server.", ephemeral=True)
        return
    ts = int((g.id / 4194304 + 1420070400000) / 1000)
    embed = discord.Embed(title=g.name, color=0x5865F2)
    embed.add_field(name="Owner",   value=f"<@{g.owner_id}>",       inline=True)
    embed.add_field(name="Members", value=str(g.member_count),       inline=True)
    embed.add_field(name="Roles",   value=str(len(g.roles)),         inline=True)
    embed.add_field(name="Channels",value=str(len(g.channels)),      inline=True)
    embed.add_field(name="Boost",   value=f"Level {g.premium_tier}", inline=True)
    embed.add_field(name="Created", value=f"<t:{ts}:R>",             inline=True)
    if g.icon: embed.set_thumbnail(url=g.icon.url)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="userinfo", description="Show info about a user")
@app_commands.describe(member="Member to look up (default: yourself)")
async def slash_userinfo(interaction: discord.Interaction, member: discord.Member | None = None):
    m = member or interaction.user
    if not isinstance(m, discord.Member):
        await interaction.response.send_message("Use in a server.", ephemeral=True)
        return
    ts_joined = int(m.joined_at.timestamp()) if m.joined_at else 0
    ts_created = int((m.id / 4194304 + 1420070400000) / 1000)
    embed = discord.Embed(title=str(m), color=m.color if m.color != discord.Color.default() else 0x5865F2)
    embed.set_thumbnail(url=m.display_avatar.url)
    embed.add_field(name="Display Name", value=m.display_name,    inline=True)
    embed.add_field(name="ID",           value=str(m.id),          inline=True)
    embed.add_field(name="Bot?",         value="Yes" if m.bot else "No", inline=True)
    embed.add_field(name="Joined Server",value=f"<t:{ts_joined}:R>",  inline=True)
    embed.add_field(name="Account Created",value=f"<t:{ts_created}:R>",inline=True)
    embed.add_field(name="Top Role",     value=m.top_role.mention,  inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="avatar", description="Get a user's avatar")
@app_commands.describe(member="Member to get avatar for (default: yourself)")
async def slash_avatar(interaction: discord.Interaction, member: discord.Member | None = None):
    m = member or interaction.user
    embed = discord.Embed(title=f"{m.display_name}'s Avatar", color=0x5865F2)  # type: ignore[union-attr]
    embed.set_image(url=m.display_avatar.url)  # type: ignore[union-attr]
    await interaction.response.send_message(embed=embed)

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: roll / quote / meme / fact / 8ball / bored / trivia / translate
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="roll", description="Roll a dice e.g. 2d6, d20")
@app_commands.describe(dice="Dice notation e.g. d6, 2d10, d20")
async def slash_roll(interaction: discord.Interaction, dice: str = "d6"):
    m = re.fullmatch(r"(\d*)d(\d+)", dice.strip().lower())
    if not m:
        await interaction.response.send_message("Invalid dice. Try `d6`, `2d10`, `d20`.", ephemeral=True)
        return
    count, sides = int(m.group(1) or 1), int(m.group(2))
    count = min(count, 20)
    if sides < 2:
        await interaction.response.send_message("Sides must be at least 2.", ephemeral=True)
        return
    rolls = [_random.randint(1, sides) for _ in range(count)]
    total = sum(rolls)
    desc = " + ".join(str(r) for r in rolls)
    embed = discord.Embed(title=f"🎲 Rolling {dice.upper()}", color=0xE91E63)
    embed.add_field(name="Rolls", value=desc or "—", inline=False)
    if count > 1:
        embed.add_field(name="Total", value=str(total), inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="quote", description="Get an inspirational quote")
async def slash_quote(interaction: discord.Interaction):
    await interaction.response.defer()
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("https://zenquotes.io/api/random", timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = (await r.json())[0]
            embed = discord.Embed(description=f'*"{data["q"]}"*\n\n**— {data["a"]}**', color=0x57F287)
        except Exception:
            embed = discord.Embed(description="Could not fetch a quote right now.", color=0xFF0000)
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="meme", description="Get a random meme from Reddit")
async def slash_meme(interaction: discord.Interaction):
    await interaction.response.defer()
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("https://meme-api.com/gimme", timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
            embed = discord.Embed(title=data.get("title","Meme"), url=data.get("postLink",""), color=0xFF6B35)
            embed.set_image(url=data.get("url",""))
            embed.set_footer(text=f"👍 {data.get('ups',0)} | r/{data.get('subreddit','memes')}")
        except Exception:
            embed = discord.Embed(description="Could not fetch a meme right now.", color=0xFF0000)
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="fact", description="Get a random interesting fact")
async def slash_fact(interaction: discord.Interaction):
    await interaction.response.defer()
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("https://uselessfacts.jsph.pl/api/v2/facts/random?language=en",
                                   timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
            embed = discord.Embed(title="💡 Random Fact", description=data.get("text",""), color=0x00B4D8)
        except Exception:
            embed = discord.Embed(description="Could not fetch a fact right now.", color=0xFF0000)
    await interaction.followup.send(embed=embed)

@bot.tree.command(name="8ball", description="Ask the magic 8-ball a yes/no question")
@app_commands.describe(question="Your yes/no question")
async def slash_8ball(interaction: discord.Interaction, question: str):
    answers = [
        "It is certain.","It is decidedly so.","Without a doubt.","Yes definitely.",
        "You may rely on it.","As I see it, yes.","Most likely.","Outlook good.",
        "Yes.","Signs point to yes.","Reply hazy, try again.","Ask again later.",
        "Better not tell you now.","Cannot predict now.","Concentrate and ask again.",
        "Don't count on it.","My reply is no.","My sources say no.",
        "Outlook not so good.","Very doubtful.",
    ]
    embed = discord.Embed(title="🎱 Magic 8-Ball", color=0x2C2F33)
    embed.add_field(name="Question", value=question, inline=False)
    embed.add_field(name="Answer",   value=_random.choice(answers), inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="bored", description="Get a random activity idea when you're bored")
async def slash_bored(interaction: discord.Interaction):
    await interaction.response.defer()
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get("https://www.boredapi.com/api/activity", timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
            embed = discord.Embed(title="😴 Bored? Try this!", description=data.get("activity",""), color=0x57F287)
            embed.add_field(name="Type",         value=data.get("type","").capitalize(),           inline=True)
            embed.add_field(name="Participants", value=str(data.get("participants",1)),             inline=True)
            embed.add_field(name="Price",        value=f"${data.get('price',0):.2f}" if data.get("price",0) else "Free", inline=True)
        except Exception:
            embed = discord.Embed(description="Could not fetch an activity right now.", color=0xFF0000)
    await interaction.followup.send(embed=embed)

_TRIVIA_CACHE: list[dict] = []

@bot.tree.command(name="trivia", description="Answer a random trivia question")
async def slash_trivia(interaction: discord.Interaction):
    await interaction.response.defer()
    global _TRIVIA_CACHE
    if not _TRIVIA_CACHE:
        async with aiohttp.ClientSession() as session:
            try:
                async with session.get("https://opentdb.com/api.php?amount=20&type=multiple",
                                       timeout=aiohttp.ClientTimeout(total=10)) as r:
                    data = await r.json()
                    _TRIVIA_CACHE = data.get("results", [])
            except Exception:
                pass
    if not _TRIVIA_CACHE:
        await interaction.followup.send("Could not fetch a trivia question right now.", ephemeral=True)
        return
    q = _TRIVIA_CACHE.pop(0)

    def _decode(s: str) -> str:
        import html
        return html.unescape(s)

    question  = _decode(q.get("question",""))
    correct   = _decode(q.get("correct_answer",""))
    incorrect = [_decode(a) for a in q.get("incorrect_answers",[])]
    options   = incorrect + [correct]
    _random.shuffle(options)
    letters   = ["A","B","C","D"]
    correct_letter = letters[options.index(correct)]

    embed = discord.Embed(
        title=f"❓ Trivia — {q.get('category','')}",
        description=question,
        color=0xFFC107,
    )
    embed.add_field(name="Options", value="\n".join(f"**{letters[i]}:** {o}" for i,o in enumerate(options)), inline=False)
    embed.add_field(name="Difficulty", value=q.get("difficulty","").capitalize(), inline=True)
    embed.set_footer(text=f"Answer: ||{correct_letter}: {correct}||")
    await interaction.followup.send(embed=embed)

_LANG_CODES: dict[str, str] = {
    "afrikaans":"af","albanian":"sq","amharic":"am","arabic":"ar","armenian":"hy",
    "azerbaijani":"az","basque":"eu","belarusian":"be","bengali":"bn","bosnian":"bs",
    "bulgarian":"bg","catalan":"ca","cebuano":"ceb","chinese (simplified)":"zh-CN",
    "chinese (traditional)":"zh-TW","corsican":"co","croatian":"hr","czech":"cs",
    "danish":"da","dutch":"nl","english":"en","esperanto":"eo","estonian":"et",
    "finnish":"fi","french":"fr","galician":"gl","georgian":"ka","german":"de",
    "greek":"el","gujarati":"gu","haitian creole":"ht","hausa":"ha","hawaiian":"haw",
    "hebrew":"iw","hindi":"hi","hmong":"hmn","hungarian":"hu","icelandic":"is",
    "igbo":"ig","indonesian":"id","irish":"ga","italian":"it","japanese":"ja",
    "javanese":"jw","kannada":"kn","kazakh":"kk","khmer":"km","kinyarwanda":"rw",
    "korean":"ko","kurdish":"ku","kyrgyz":"ky","lao":"lo","latin":"la","latvian":"lv",
    "lithuanian":"lt","luxembourgish":"lb","macedonian":"mk","malagasy":"mg",
    "malay":"ms","malayalam":"ml","maltese":"mt","maori":"mi","marathi":"mr",
    "mongolian":"mn","myanmar":"my","nepali":"ne","norwegian":"no","nyanja":"ny",
    "odia":"or","pashto":"ps","persian":"fa","polish":"pl","portuguese":"pt",
    "punjabi":"pa","romanian":"ro","russian":"ru","samoan":"sm","serbian":"sr",
    "sesotho":"st","shona":"sn","sindhi":"sd","sinhala":"si","slovak":"sk",
    "slovenian":"sl","somali":"so","spanish":"es","sundanese":"su","swahili":"sw",
    "swedish":"sv","tajik":"tg","tamil":"ta","tatar":"tt","telugu":"te","thai":"th",
    "turkish":"tr","turkmen":"tk","ukrainian":"uk","urdu":"ur","uyghur":"ug",
    "uzbek":"uz","vietnamese":"vi","welsh":"cy","xhosa":"xh","yiddish":"yi",
    "yoruba":"yo","zulu":"zu",
}

@bot.tree.command(name="translate", description="Translate text to another language")
@app_commands.describe(text="Text to translate", language="Target language (e.g. Spanish, French, Japanese)")
async def slash_translate(interaction: discord.Interaction, text: str, language: str):
    await interaction.response.defer()
    lang_lower = language.strip().lower()
    code = _LANG_CODES.get(lang_lower) or (language.strip() if len(language.strip()) <= 5 else None)
    if not code:
        await interaction.followup.send(f"❌ Unknown language: `{language}`. Try a common name like `Spanish`, `French`, etc.", ephemeral=True)
        return
    url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl={code}&dt=t&q={urllib.parse.quote(text)}"
    async with aiohttp.ClientSession() as session:
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
                data = await r.json()
            translated = "".join(part[0] for part in data[0] if part[0])
            detected = data[2] if len(data) > 2 else "?"
        except Exception as exc:
            await interaction.followup.send(f"❌ Translation failed: {exc}", ephemeral=True)
            return
    embed = discord.Embed(title="🌐 Translation", color=0x4285F4)
    embed.add_field(name=f"Original ({detected})", value=text[:1000], inline=False)
    embed.add_field(name=f"→ {language.capitalize()}", value=translated[:1000], inline=False)
    await interaction.followup.send(embed=embed)

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: remind
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="remind", description="Set a reminder (e.g. 10m, 1h, 2d)")
@app_commands.describe(time_str="When to remind you (e.g. 10m, 1h, 2d)", message="What to remind you about")
async def slash_remind(interaction: discord.Interaction, time_str: str, message: str):
    secs = _parse_duration(time_str)
    if secs is None or secs < 5:
        await interaction.response.send_message("Invalid time. Try `10m`, `1h`, `2d`.", ephemeral=True)
        return
    remind_at = int(time.time()) + secs
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO reminders (guild_id, user_id, channel_id, remind_at, message) VALUES (%s,%s,%s,%s,%s)",
                (interaction.guild_id, interaction.user.id, interaction.channel_id, remind_at, message),
            )
    await interaction.response.send_message(f"⏰ Got it! I'll remind you about **{message}** <t:{remind_at}:R>.")

# ══════════════════════════════════════════════════════════════════════════════
# COMMAND: afk
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="afk", description="Set your AFK status — auto-cleared when you send a message")
@app_commands.describe(reason="Why you're going AFK")
async def slash_afk(interaction: discord.Interaction, reason: str = "AFK"):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO afk_status (guild_id, user_id, reason, set_at) VALUES (%s,%s,%s,%s) ON DUPLICATE KEY UPDATE reason=%s, set_at=%s",
                (interaction.guild_id, interaction.user.id, reason, now, reason, now),
            )
    await interaction.response.send_message(f"💤 You're now AFK: **{reason}**")

# ══════════════════════════════════════════════════════════════════════════════
# SYSTEM: Giveaways
# ══════════════════════════════════════════════════════════════════════════════

@bot.tree.command(name="giveaway_add", description="[Admin] Add a giveaway to the /giveaways list")
@app_commands.describe(channel="Giveaway channel", prize="What's being given away",
                       winners="Number of winners", duration="Duration e.g. 1h, 1d, 7d",
                       host="Who is hosting (default: you)")
@app_commands.default_permissions(administrator=True)
async def slash_giveaway_add(interaction: discord.Interaction, channel: discord.TextChannel,
                              prize: str, winners: int = 1, duration: str = "1d",
                              host: discord.Member | None = None):
    secs = _parse_duration(duration)
    if secs is None or secs < 60:
        await interaction.response.send_message("Invalid duration. Try `1h`, `1d`, `7d`.", ephemeral=True)
        return
    end_at = int(time.time()) + secs
    host_id = (host or interaction.user).id
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO giveaways (guild_id, channel_id, prize, end_at, winner_count, host_id) VALUES (%s,%s,%s,%s,%s,%s)",
                (interaction.guild_id, channel.id, prize, end_at, winners, host_id),
            )
            giveaway_id = cur.lastrowid
    await interaction.response.send_message(
        f"✅ Giveaway **#{giveaway_id}** added!\n**Prize:** {prize} | **Winners:** {winners} | **Ends:** <t:{end_at}:R>",
        ephemeral=True,
    )

@bot.tree.command(name="giveaway_remove", description="[Admin] Remove a giveaway from the /giveaways list")
@app_commands.describe(giveaway_id="The giveaway ID shown in /giveaways")
@app_commands.default_permissions(administrator=True)
async def slash_giveaway_remove(interaction: discord.Interaction, giveaway_id: int):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("UPDATE giveaways SET ended=1 WHERE id=%s AND guild_id=%s AND ended=0", (giveaway_id, interaction.guild_id))
            affected = cur.rowcount
    if affected:
        await interaction.response.send_message(f"✅ Giveaway `#{giveaway_id}` removed.", ephemeral=True)
    else:
        await interaction.response.send_message(f"No active giveaway `#{giveaway_id}` found.", ephemeral=True)

@bot.tree.command(name="giveaways", description="View all active giveaways in this server")
async def slash_giveaways(interaction: discord.Interaction):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "SELECT id, channel_id, prize, end_at, winner_count, host_id FROM giveaways WHERE guild_id=%s AND ended=0 ORDER BY end_at ASC",
                (interaction.guild_id,),
            )
            rows = await cur.fetchall()
    if not rows:
        await interaction.response.send_message("There are no active giveaways right now.", ephemeral=True)
        return
    embed = discord.Embed(title="🎉 Active Giveaways", color=0xFF73FA)
    for gid, ch_id, prize, end_at, wc, host_id in rows:
        embed.add_field(name=f"#{gid} — {prize}",
                        value=f"📢 <#{ch_id}> | 🏆 {wc} winner(s) | ⏰ <t:{end_at}:R> | 👑 <@{host_id}>",
                        inline=False)
    await interaction.response.send_message(embed=embed)

# ══════════════════════════════════════════════════════════════════════════════
# SYSTEM: Moderation
# ══════════════════════════════════════════════════════════════════════════════

async def _get_guild_setting(pool: aiomysql.Pool, guild_id: int, key: str) -> str | None:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT setting_val FROM guild_settings WHERE guild_id=%s AND setting_key=%s", (guild_id, key))
            row = await cur.fetchone()
    return row[0] if row else None

async def _set_guild_setting(pool: aiomysql.Pool, guild_id: int, key: str, value: str) -> None:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO guild_settings (guild_id, setting_key, setting_val) VALUES (%s,%s,%s) ON DUPLICATE KEY UPDATE setting_val=%s",
                (guild_id, key, value, value),
            )

async def _send_mod_log(guild: discord.Guild, embed: discord.Embed) -> None:
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    ch_id_str = await _get_guild_setting(pool, guild.id, "log_channel")
    if not ch_id_str:
        return
    ch = guild.get_channel(int(ch_id_str))
    if isinstance(ch, discord.TextChannel):
        await ch.send(embed=embed)

def _mod_embed(action: str, target: discord.Member, mod: discord.Member, reason: str, color: int) -> discord.Embed:
    embed = discord.Embed(title=f"🔨 {action}", color=color)
    embed.add_field(name="User",      value=f"{target.mention} (`{target.id}`)", inline=True)
    embed.add_field(name="Moderator", value=mod.mention,                         inline=True)
    embed.add_field(name="Reason",    value=reason,                              inline=False)
    embed.set_thumbnail(url=target.display_avatar.url)
    embed.timestamp = discord.utils.utcnow()
    return embed

@bot.tree.command(name="set_mod_team", description="[Admin] Set the moderation team role")
@app_commands.describe(role="The role to designate as the mod team")
@app_commands.default_permissions(administrator=True)
async def slash_set_mod_team(interaction: discord.Interaction, role: discord.Role):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    await _set_guild_setting(pool, interaction.guild_id, "mod_role", str(role.id))  # type: ignore[arg-type]
    await interaction.response.send_message(f"✅ {role.mention} has been set as the **moderation team role**.")

@bot.tree.command(name="log_set", description="[Admin] Set the channel for moderation logs")
@app_commands.describe(channel="Channel to send mod logs to")
@app_commands.default_permissions(administrator=True)
async def slash_log_set(interaction: discord.Interaction, channel: discord.TextChannel):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    await _set_guild_setting(pool, interaction.guild_id, "log_channel", str(channel.id))  # type: ignore[arg-type]
    await interaction.response.send_message(f"✅ Mod logs will now be sent to {channel.mention}.")

@bot.tree.command(name="ban", description="[Mod] Ban a member from the server")
@app_commands.describe(member="Member to ban", reason="Reason for ban")
@app_commands.default_permissions(ban_members=True)
async def slash_ban(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if member.top_role >= interaction.guild.me.top_role:  # type: ignore[union-attr]
        await interaction.response.send_message("I can't ban someone with a higher or equal role than me.", ephemeral=True)
        return
    await member.ban(reason=f"{interaction.user}: {reason}")
    embed = _mod_embed("Member Banned", member, interaction.user, reason, 0xFF0000)  # type: ignore[arg-type]
    await interaction.response.send_message(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

@bot.tree.command(name="unban", description="[Mod] Unban a user by ID")
@app_commands.describe(user_id="The Discord user ID to unban", reason="Reason for unban")
@app_commands.default_permissions(ban_members=True)
async def slash_unban(interaction: discord.Interaction, user_id: str, reason: str = "No reason provided"):
    await interaction.response.defer()
    try:
        uid = int(user_id)
    except ValueError:
        await interaction.followup.send("❌ Invalid user ID.", ephemeral=True)
        return
    try:
        ban_entry = await interaction.guild.fetch_ban(discord.Object(id=uid))  # type: ignore[union-attr]
    except discord.NotFound:
        await interaction.followup.send("❌ That user is not currently banned.", ephemeral=True)
        return
    user = ban_entry.user
    await interaction.guild.unban(user, reason=f"{interaction.user}: {reason}")  # type: ignore[union-attr]
    embed = discord.Embed(title="🔓 Member Unbanned", color=0x00C853)
    embed.add_field(name="User",      value=f"{user.mention} (`{user.id}`)", inline=True)
    embed.add_field(name="Moderator", value=interaction.user.mention,        inline=True)
    embed.add_field(name="Reason",    value=reason,                          inline=False)
    embed.set_thumbnail(url=user.display_avatar.url)
    embed.timestamp = discord.utils.utcnow()
    await interaction.followup.send(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

@bot.tree.command(name="kick", description="[Mod] Kick a member from the server")
@app_commands.describe(member="Member to kick", reason="Reason for kick")
@app_commands.default_permissions(kick_members=True)
async def slash_kick(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if member.top_role >= interaction.guild.me.top_role:  # type: ignore[union-attr]
        await interaction.response.send_message("I can't kick someone with a higher or equal role than me.", ephemeral=True)
        return
    await member.kick(reason=f"{interaction.user}: {reason}")
    embed = _mod_embed("Member Kicked", member, interaction.user, reason, 0xFF6B35)  # type: ignore[arg-type]
    await interaction.response.send_message(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

@bot.tree.command(name="timeout", description="[Mod] Timeout (mute) a member")
@app_commands.describe(member="Member to timeout", duration="Duration e.g. 10m, 1h, 1d (max 28d)", reason="Reason")
@app_commands.default_permissions(moderate_members=True)
async def slash_timeout(interaction: discord.Interaction, member: discord.Member, duration: str, reason: str = "No reason provided"):
    secs = _parse_duration(duration)
    if secs is None or secs < 5:
        await interaction.response.send_message("Invalid duration. Try `10m`, `1h`, `1d`.", ephemeral=True)
        return
    secs = min(secs, 28 * 86400)
    await member.timeout(timedelta(seconds=secs), reason=f"{interaction.user}: {reason}")
    embed = _mod_embed("Member Timed Out", member, interaction.user, reason, 0xFFC107)  # type: ignore[arg-type]
    embed.add_field(name="Duration", value=duration, inline=True)
    await interaction.response.send_message(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

@bot.tree.command(name="untimeout", description="[Mod] Remove a timeout from a member")
@app_commands.describe(member="Member to un-timeout")
@app_commands.default_permissions(moderate_members=True)
async def slash_untimeout(interaction: discord.Interaction, member: discord.Member):
    await member.timeout(None)
    await interaction.response.send_message(f"✅ Removed timeout from {member.mention}.")

@bot.tree.command(name="warn", description="[Mod] Warn a member")
@app_commands.describe(member="Member to warn", reason="Reason for the warning")
@app_commands.default_permissions(manage_messages=True)
async def slash_warn(interaction: discord.Interaction, member: discord.Member, reason: str):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("INSERT INTO warnings (guild_id, user_id, mod_id, reason, created_at) VALUES (%s,%s,%s,%s,%s)",
                              (interaction.guild_id, member.id, interaction.user.id, reason, now))
            warn_id = cur.lastrowid
            await cur.execute("SELECT COUNT(*) FROM warnings WHERE guild_id=%s AND user_id=%s", (interaction.guild_id, member.id))
            total = (await cur.fetchone())[0]
    embed = _mod_embed("Member Warned", member, interaction.user, reason, 0xFFD700)  # type: ignore[arg-type]
    embed.add_field(name="Warn ID", value=f"#{warn_id}", inline=True)
    embed.add_field(name="Total Warnings", value=str(total), inline=True)
    await interaction.response.send_message(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]
    try:
        await member.send(f"⚠️ You were warned in **{interaction.guild.name}**\nReason: {reason}")  # type: ignore[union-attr]
    except Exception:
        pass

@bot.tree.command(name="warnings", description="View warnings for a member")
@app_commands.describe(member="Member to check warnings for")
async def slash_warnings(interaction: discord.Interaction, member: discord.Member):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT id, mod_id, reason, created_at FROM warnings WHERE guild_id=%s AND user_id=%s ORDER BY created_at DESC LIMIT 10",
                              (interaction.guild_id, member.id))
            rows = await cur.fetchall()
    if not rows:
        await interaction.response.send_message(f"{member.mention} has no warnings.", ephemeral=True)
        return
    embed = discord.Embed(title=f"⚠️ Warnings for {member.display_name}", color=0xFFD700)
    embed.set_thumbnail(url=member.display_avatar.url)
    for wid, mod_id, reason, created_at in rows:
        embed.add_field(name=f"#{wid} — <t:{created_at}:D>", value=f"**Reason:** {reason}\n**By:** <@{mod_id}>", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="clearwarn", description="[Mod] Remove a specific warning by ID")
@app_commands.describe(warn_id="The warning ID to remove")
@app_commands.default_permissions(manage_messages=True)
async def slash_clearwarn(interaction: discord.Interaction, warn_id: int):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM warnings WHERE id=%s AND guild_id=%s", (warn_id, interaction.guild_id))
            deleted = cur.rowcount
    if deleted:
        await interaction.response.send_message(f"✅ Warning `#{warn_id}` removed.")
    else:
        await interaction.response.send_message(f"No warning `#{warn_id}` found.", ephemeral=True)

@bot.tree.command(name="clear", description="[Mod] Delete a number of messages from this channel")
@app_commands.describe(amount="Number of messages to delete (1–100)")
@app_commands.default_permissions(manage_messages=True)
async def slash_clear(interaction: discord.Interaction, amount: int):
    if not 1 <= amount <= 100:
        await interaction.response.send_message("Amount must be between 1 and 100.", ephemeral=True)
        return
    await interaction.response.defer(ephemeral=True)
    deleted = await interaction.channel.purge(limit=amount)  # type: ignore[union-attr]
    await interaction.followup.send(f"🗑️ Deleted {len(deleted)} message(s).", ephemeral=True)

@bot.tree.command(name="slowmode", description="[Mod] Set slowmode on a channel")
@app_commands.describe(channel="Channel to set slowmode on", duration="Slowmode e.g. 10s, 1m (0 to disable)")
@app_commands.default_permissions(manage_channels=True)
async def slash_slowmode(interaction: discord.Interaction, channel: discord.TextChannel, duration: str = "0"):
    secs = 0 if duration == "0" else (_parse_duration(duration) or 0)
    if secs > 21600:
        await interaction.response.send_message("Maximum slowmode is 6 hours.", ephemeral=True)
        return
    await channel.edit(slowmode_delay=secs)
    msg = f"✅ Slowmode **disabled** in {channel.mention}." if secs == 0 else f"✅ Slowmode set to **{duration}** in {channel.mention}."
    await interaction.response.send_message(msg)

@bot.tree.command(name="lock", description="[Mod] Lock a channel — members can't send messages")
@app_commands.describe(channel="Channel to lock (default: current channel)", reason="Reason for lock")
@app_commands.default_permissions(manage_channels=True)
async def slash_lock(interaction: discord.Interaction, channel: discord.TextChannel | None = None, reason: str = "No reason provided"):
    ch = channel or interaction.channel  # type: ignore[assignment]
    overwrite = ch.overwrites_for(interaction.guild.default_role)  # type: ignore[union-attr]
    overwrite.send_messages = False
    await ch.set_permissions(interaction.guild.default_role, overwrite=overwrite, reason=reason)  # type: ignore[union-attr]
    embed = discord.Embed(title="🔒 Channel Locked", description=f"{ch.mention} has been locked.\n**Reason:** {reason}", color=0xFF0000)
    await interaction.response.send_message(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

@bot.tree.command(name="unlock", description="[Mod] Unlock a previously locked channel")
@app_commands.describe(channel="Channel to unlock (default: current channel)")
@app_commands.default_permissions(manage_channels=True)
async def slash_unlock(interaction: discord.Interaction, channel: discord.TextChannel | None = None):
    ch = channel or interaction.channel  # type: ignore[assignment]
    overwrite = ch.overwrites_for(interaction.guild.default_role)  # type: ignore[union-attr]
    overwrite.send_messages = None
    await ch.set_permissions(interaction.guild.default_role, overwrite=overwrite)  # type: ignore[union-attr]
    embed = discord.Embed(title="🔓 Channel Unlocked", description=f"{ch.mention} has been unlocked.", color=0x00C853)
    await interaction.response.send_message(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

@bot.tree.command(name="softban", description="[Mod] Softban — ban+unban to delete recent messages")
@app_commands.describe(member="Member to softban", reason="Reason")
@app_commands.default_permissions(ban_members=True)
async def slash_softban(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if member.top_role >= interaction.guild.me.top_role:  # type: ignore[union-attr]
        await interaction.response.send_message("I can't softban someone with a higher or equal role.", ephemeral=True)
        return
    await interaction.response.defer()
    await member.ban(reason=f"[SOFTBAN] {interaction.user}: {reason}", delete_message_days=1)
    await interaction.guild.unban(member, reason="Softban — auto unban")  # type: ignore[union-attr]
    embed = discord.Embed(title="💨 Member Softbanned", color=0xFF6B35)
    embed.add_field(name="User",      value=f"{member.mention} (`{member.id}`)", inline=True)
    embed.add_field(name="Moderator", value=interaction.user.mention,            inline=True)
    embed.add_field(name="Reason",    value=reason,                              inline=False)
    embed.set_thumbnail(url=member.display_avatar.url)
    embed.timestamp = discord.utils.utcnow()
    await interaction.followup.send(embed=embed)
    await _send_mod_log(interaction.guild, embed)  # type: ignore[arg-type]

class BanlistView(discord.ui.View):
    PER_PAGE = 10
    def __init__(self, bans: list, requester):
        super().__init__(timeout=60)
        self.bans = bans; self.page = 0
        self.total = max(1, (len(bans) + self.PER_PAGE - 1) // self.PER_PAGE)
        self._refresh_buttons()
    def _refresh_buttons(self):
        self.prev_btn.disabled = self.page == 0
        self.next_btn.disabled = self.page >= self.total - 1
    def _build_embed(self) -> discord.Embed:
        start = self.page * self.PER_PAGE
        chunk = self.bans[start: start + self.PER_PAGE]
        lines = [f"`{i+start+1}.` **{e.user}** (`{e.user.id}`) — {e.reason or 'No reason'}" for i, e in enumerate(chunk)]
        return discord.Embed(title=f"🔨 Ban List — Page {self.page+1}/{self.total}", color=0xFF0000, description="\n".join(lines) or "No bans.")
    @discord.ui.button(label="◀ Prev", style=discord.ButtonStyle.secondary)
    async def prev_btn(self, interaction: discord.Interaction, _: discord.ui.Button):
        self.page -= 1; self._refresh_buttons()
        await interaction.response.edit_message(embed=self._build_embed(), view=self)
    @discord.ui.button(label="Next ▶", style=discord.ButtonStyle.secondary)
    async def next_btn(self, interaction: discord.Interaction, _: discord.ui.Button):
        self.page += 1; self._refresh_buttons()
        await interaction.response.edit_message(embed=self._build_embed(), view=self)

@bot.tree.command(name="banlist", description="[Mod] View all banned users — paginated 10 per page")
@app_commands.default_permissions(ban_members=True)
async def slash_banlist(interaction: discord.Interaction):
    await interaction.response.defer(ephemeral=True)
    bans = [entry async for entry in interaction.guild.bans()]  # type: ignore[union-attr]
    if not bans:
        await interaction.followup.send("No users are currently banned.", ephemeral=True)
        return
    view = BanlistView(bans, interaction.user)
    await interaction.followup.send(embed=view._build_embed(), view=view, ephemeral=True)

# ══════════════════════════════════════════════════════════════════════════════
# SYSTEM: Economy
# ══════════════════════════════════════════════════════════════════════════════

ROB_MIN_TARGET = 100
ROB_MIN_SELF   = 50

async def _eco_get(pool: aiomysql.Pool, guild_id: int, user_id: int) -> dict:
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT balance, last_daily, last_work FROM economy WHERE guild_id=%s AND user_id=%s", (guild_id, user_id))
            row = await cur.fetchone()
    return {"balance": row[0], "last_daily": row[1], "last_work": row[2]} if row else {"balance": 0, "last_daily": 0, "last_work": 0}

async def _eco_update(pool: aiomysql.Pool, guild_id: int, user_id: int, **kwargs) -> None:
    data = await _eco_get(pool, guild_id, user_id)
    data.update(kwargs)
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute(
                "INSERT INTO economy (guild_id,user_id,balance,last_daily,last_work) VALUES (%s,%s,%s,%s,%s) "
                "ON DUPLICATE KEY UPDATE balance=%s,last_daily=%s,last_work=%s",
                (guild_id, user_id, data["balance"], data["last_daily"], data["last_work"],
                 data["balance"], data["last_daily"], data["last_work"]),
            )

@bot.tree.command(name="balance", description="Check your Hangout Coins balance")
@app_commands.describe(member="Member to check (default: yourself)")
async def slash_balance(interaction: discord.Interaction, member: discord.Member | None = None):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    target = member or interaction.user
    data = await _eco_get(pool, interaction.guild_id, target.id)  # type: ignore[arg-type]
    embed = discord.Embed(title=f"{CURRENCY_SYM} Balance", color=0xF4C430)
    embed.set_thumbnail(url=target.display_avatar.url)  # type: ignore[union-attr]
    embed.add_field(name=str(target), value=f"**{data['balance']:,}** {CURRENCY_SYM}", inline=False)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="daily", description=f"Collect your daily {DAILY_AMOUNT} Hangout Coins")
async def slash_daily(interaction: discord.Interaction):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    data = await _eco_get(pool, interaction.guild_id, interaction.user.id)  # type: ignore[arg-type]
    remaining = DAILY_CD - (now - data["last_daily"])
    if remaining > 0:
        h, m, s = fmt_remaining(remaining)
        await interaction.response.send_message(f"You already claimed your daily! Come back in {h}h {m}m {s}s.", ephemeral=True)
        return
    new_bal = data["balance"] + DAILY_AMOUNT
    await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=new_bal, last_daily=now)  # type: ignore[arg-type]
    embed = discord.Embed(title="💰 Daily Reward Claimed!",
                          description=f"You received **{DAILY_AMOUNT:,}** {CURRENCY_SYM}!\nNew balance: **{new_bal:,}** {CURRENCY_SYM}",
                          color=0xF4C430)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="work", description="Work to earn some Hangout Coins (1-hour cooldown)")
async def slash_work(interaction: discord.Interaction):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    data = await _eco_get(pool, interaction.guild_id, interaction.user.id)  # type: ignore[arg-type]
    remaining = WORK_CD - (now - data["last_work"])
    if remaining > 0:
        h, m, s = fmt_remaining(remaining)
        await interaction.response.send_message(f"You're still tired! Rest for {h}h {m}m {s}s.", ephemeral=True)
        return
    earned = _random.randint(*WORK_AMOUNTS)
    task   = _random.choice(_WORK_MESSAGES)
    new_bal = data["balance"] + earned
    await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=new_bal, last_work=now)  # type: ignore[arg-type]
    embed = discord.Embed(title="💼 Work Complete!",
                          description=f"{task} and earned **{earned:,}** {CURRENCY_SYM}!\nBalance: **{new_bal:,}** {CURRENCY_SYM}",
                          color=0x57F287)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="pay", description="Send Hangout Coins to another member")
@app_commands.describe(member="Who to pay", amount="Amount to send")
async def slash_pay(interaction: discord.Interaction, member: discord.Member, amount: int):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    if member.id == interaction.user.id:
        await interaction.response.send_message("You can't pay yourself!", ephemeral=True); return
    if amount <= 0:
        await interaction.response.send_message("Amount must be positive.", ephemeral=True); return
    sender = await _eco_get(pool, interaction.guild_id, interaction.user.id)  # type: ignore[arg-type]
    if sender["balance"] < amount:
        await interaction.response.send_message(f"You only have **{sender['balance']:,}** {CURRENCY_SYM}.", ephemeral=True); return
    receiver = await _eco_get(pool, interaction.guild_id, member.id)  # type: ignore[arg-type]
    await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=sender["balance"] - amount)  # type: ignore[arg-type]
    await _eco_update(pool, interaction.guild_id, member.id, balance=receiver["balance"] + amount)  # type: ignore[arg-type]
    embed = discord.Embed(title=f"{CURRENCY_SYM} Transfer Complete",
                          description=f"{interaction.user.mention} → {member.mention}\n**{amount:,}** {CURRENCY_SYM}", color=0x5865F2)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="transfer", description=f"Send coins with a {int(TRANSFER_TAX*100)}% tax")
@app_commands.describe(member="Who to send to", amount="Amount to send (tax deducted from total)")
async def slash_transfer(interaction: discord.Interaction, member: discord.Member, amount: int):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    if member.id == interaction.user.id:
        await interaction.response.send_message("You can't transfer to yourself!", ephemeral=True); return
    if amount <= 0:
        await interaction.response.send_message("Amount must be positive.", ephemeral=True); return
    tax   = max(1, round(amount * TRANSFER_TAX))
    total = amount + tax
    sender = await _eco_get(pool, interaction.guild_id, interaction.user.id)  # type: ignore[arg-type]
    if sender["balance"] < total:
        await interaction.response.send_message(
            f"You need **{total:,}** {CURRENCY_SYM} (amount + {int(TRANSFER_TAX*100)}% tax) but only have **{sender['balance']:,}**.", ephemeral=True)
        return
    receiver = await _eco_get(pool, interaction.guild_id, member.id)  # type: ignore[arg-type]
    await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=sender["balance"] - total)  # type: ignore[arg-type]
    await _eco_update(pool, interaction.guild_id, member.id, balance=receiver["balance"] + amount)  # type: ignore[arg-type]
    embed = discord.Embed(title=f"{CURRENCY_SYM} Transfer (with Tax)", color=0x5865F2)
    embed.add_field(name="From",        value=interaction.user.mention, inline=True)
    embed.add_field(name="To",          value=member.mention,           inline=True)
    embed.add_field(name="Received",    value=f"**{amount:,}** {CURRENCY_SYM}", inline=True)
    embed.add_field(name="Tax Paid",    value=f"**{tax:,}** {CURRENCY_SYM}",   inline=True)
    embed.add_field(name="Total Spent", value=f"**{total:,}** {CURRENCY_SYM}", inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="leaderboard", description="Top 10 richest members by 🪙 Hangout Coins")
async def slash_leaderboard(interaction: discord.Interaction):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT user_id, balance FROM economy WHERE guild_id=%s ORDER BY balance DESC LIMIT 10", (interaction.guild_id,))
            rows = await cur.fetchall()
    if not rows:
        await interaction.response.send_message("No economy data yet! Use `/daily` or `/work` to get started.", ephemeral=True); return
    medals = ["🥇","🥈","🥉"]
    lines = []
    for i, (uid, bal) in enumerate(rows):
        medal = medals[i] if i < 3 else f"`{i+1}.`"
        m = interaction.guild.get_member(uid)  # type: ignore[union-attr]
        name = m.display_name if m else f"User {uid}"
        lines.append(f"{medal} **{name}** — {bal:,} {CURRENCY_SYM}")
    embed = discord.Embed(title=f"🏆 {CURRENCY} Leaderboard", description="\n".join(lines), color=0xF4C430)
    embed.set_footer(text=f"Server: {interaction.guild.name}")  # type: ignore[union-attr]
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="rob", description="Attempt to steal coins from another member (40% success)")
@app_commands.describe(member="Who to rob")
async def slash_rob(interaction: discord.Interaction, member: discord.Member):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    if member.id == interaction.user.id:
        await interaction.response.send_message("You can't rob yourself!", ephemeral=True); return
    if member.bot:
        await interaction.response.send_message("You can't rob a bot!", ephemeral=True); return
    last_rob = await cooldown_get(pool, interaction.guild_id, f"rob_{interaction.user.id}")  # type: ignore[arg-type]
    if now - last_rob < ROB_CD:
        remaining = ROB_CD - (now - last_rob)
        m2, s = divmod(remaining, 60)
        await interaction.response.send_message(f"⏱ You're laying low. Try again in **{m2}m {s}s**.", ephemeral=True); return
    robber = await _eco_get(pool, interaction.guild_id, interaction.user.id)  # type: ignore[arg-type]
    target = await _eco_get(pool, interaction.guild_id, member.id)  # type: ignore[arg-type]
    if robber["balance"] < ROB_MIN_SELF:
        await interaction.response.send_message(f"You need at least **{ROB_MIN_SELF}** {CURRENCY_SYM} to attempt a rob.", ephemeral=True); return
    if target["balance"] < ROB_MIN_TARGET:
        await interaction.response.send_message(f"{member.display_name} doesn't have enough coins to rob.", ephemeral=True); return
    await cooldown_set(pool, interaction.guild_id, f"rob_{interaction.user.id}")  # type: ignore[arg-type]
    if _random.random() < ROB_WIN_CHANCE:
        pct = _random.uniform(0.10, 0.30)
        stolen = max(10, min(round(target["balance"] * pct), target["balance"]))
        await _eco_update(pool, interaction.guild_id, member.id, balance=target["balance"] - stolen)  # type: ignore[arg-type]
        await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=robber["balance"] + stolen)  # type: ignore[arg-type]
        embed = discord.Embed(title="🦹 Rob Successful!", description=f"You sneaked **{stolen:,}** {CURRENCY_SYM} from {member.mention}!", color=0x57F287)
        embed.add_field(name="Your new balance", value=f"{robber['balance'] + stolen:,} {CURRENCY_SYM}", inline=True)
    else:
        pct  = _random.uniform(0.10, 0.20)
        fine = max(10, min(round(robber["balance"] * pct), robber["balance"]))
        await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=robber["balance"] - fine)  # type: ignore[arg-type]
        embed = discord.Embed(title="🚔 Caught Red-Handed!", description=f"You got caught and paid a fine of **{fine:,}** {CURRENCY_SYM}!", color=0xFF0000)
        embed.add_field(name="Your new balance", value=f"{robber['balance'] - fine:,} {CURRENCY_SYM}", inline=True)
    embed.set_footer(text="Next rob attempt available in 30 minutes")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="gamble", description="Bet your 🪙 coins on a 50/50 coin flip")
@app_commands.describe(amount="Amount to bet (min 10)")
async def slash_gamble(interaction: discord.Interaction, amount: int):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    if amount < GAMBLE_MIN:
        await interaction.response.send_message(f"Minimum bet is **{GAMBLE_MIN}** {CURRENCY_SYM}.", ephemeral=True); return
    data = await _eco_get(pool, interaction.guild_id, interaction.user.id)  # type: ignore[arg-type]
    if data["balance"] < amount:
        await interaction.response.send_message(f"You only have **{data['balance']:,}** {CURRENCY_SYM}.", ephemeral=True); return
    won = _random.random() < 0.5
    new_bal = data["balance"] + (amount if won else -amount)
    await _eco_update(pool, interaction.guild_id, interaction.user.id, balance=new_bal)  # type: ignore[arg-type]
    if won:
        embed = discord.Embed(title="🪙 Coin Flip — Heads! You Win!",
                              description=f"**+{amount:,}** {CURRENCY_SYM} added!\nNew balance: **{new_bal:,}** {CURRENCY_SYM}", color=0x57F287)
    else:
        embed = discord.Embed(title="🪙 Coin Flip — Tails! You Lose!",
                              description=f"**-{amount:,}** {CURRENCY_SYM} lost!\nNew balance: **{new_bal:,}** {CURRENCY_SYM}", color=0xFF0000)
    embed.set_footer(text="The odds were 50/50.")
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="store", description="Browse the server store")
async def slash_store(interaction: discord.Interaction):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT name, role_id, price FROM store_items WHERE guild_id=%s ORDER BY price ASC", (interaction.guild_id,))
            rows = await cur.fetchall()
    if not rows:
        await interaction.response.send_message("The store is empty! Admins can add items with `/store_add`.", ephemeral=True); return
    embed = discord.Embed(title="🛒 Server Store", color=0x00B4D8)
    embed.description = "Use `/buy <name>` to purchase an item.\n\u200b"
    for name, role_id, price in rows:
        embed.add_field(name=name, value=f"<@&{role_id}>\n**{price:,}** {CURRENCY_SYM}", inline=True)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="store_add", description="[Admin] Add an item to the store")
@app_commands.describe(name="Item name", role="Role to grant on purchase", price="Cost in Hangout Coins")
@app_commands.default_permissions(administrator=True)
async def slash_store_add(interaction: discord.Interaction, name: str, role: discord.Role, price: int):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    if price <= 0:
        await interaction.response.send_message("Price must be positive.", ephemeral=True); return
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            try:
                await cur.execute("INSERT INTO store_items (guild_id, name, role_id, price) VALUES (%s,%s,%s,%s)", (interaction.guild_id, name, role.id, price))
            except Exception:
                await interaction.response.send_message(f"An item named **{name}** already exists.", ephemeral=True); return
    await interaction.response.send_message(f"✅ Added **{name}** — grants {role.mention} for **{price:,}** {CURRENCY_SYM}.")

@bot.tree.command(name="store_remove", description="[Admin] Remove an item from the store")
@app_commands.describe(name="Name of the item to remove")
@app_commands.default_permissions(administrator=True)
async def slash_store_remove(interaction: discord.Interaction, name: str):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("DELETE FROM store_items WHERE guild_id=%s AND name=%s", (interaction.guild_id, name))
            deleted = cur.rowcount
    if deleted: await interaction.response.send_message(f"✅ Removed **{name}** from the store.")
    else: await interaction.response.send_message(f"No item named **{name}** found.", ephemeral=True)

@bot.tree.command(name="buy", description="Buy a role from the server store")
@app_commands.describe(name="Name of the item to buy")
async def slash_buy(interaction: discord.Interaction, name: str):
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT role_id, price FROM store_items WHERE guild_id=%s AND name=%s", (interaction.guild_id, name))
            row = await cur.fetchone()
    if not row:
        await interaction.response.send_message(f"No item named **{name}** in the store. Check `/store`.", ephemeral=True); return
    role_id, price = row
    member = interaction.user
    data = await _eco_get(pool, interaction.guild_id, member.id)  # type: ignore[arg-type]
    if data["balance"] < price:
        await interaction.response.send_message(f"You need **{price:,}** {CURRENCY_SYM} but only have **{data['balance']:,}**.", ephemeral=True); return
    role = interaction.guild.get_role(role_id)  # type: ignore[union-attr]
    if not role:
        await interaction.response.send_message("The role for this item no longer exists.", ephemeral=True); return
    if role in member.roles:  # type: ignore[union-attr]
        await interaction.response.send_message("You already have this role!", ephemeral=True); return
    await member.add_roles(role, reason=f"Store purchase: {name}")  # type: ignore[union-attr]
    new_bal = data["balance"] - price
    await _eco_update(pool, interaction.guild_id, member.id, balance=new_bal)  # type: ignore[arg-type]
    embed = discord.Embed(title="🛍️ Purchase Successful!",
                          description=f"You bought **{name}** and received {role.mention}!\nNew balance: **{new_bal:,}** {CURRENCY_SYM}",
                          color=0x57F287)
    await interaction.response.send_message(embed=embed)

# ══════════════════════════════════════════════════════════════════════════════
# EVENTS
# ══════════════════════════════════════════════════════════════════════════════

class HelloView(discord.ui.View):
    def __init__(self, target: discord.Member):
        super().__init__(timeout=60)
        self.target = target
    @discord.ui.button(label="😊 Good", style=discord.ButtonStyle.success)
    async def btn_good(self, interaction: discord.Interaction, _: discord.ui.Button):
        await interaction.response.send_message(f"Glad to hear that, {self.target.mention}! 😊", ephemeral=False)
        self.stop()
    @discord.ui.button(label="😔 Bad", style=discord.ButtonStyle.danger)
    async def btn_bad(self, interaction: discord.Interaction, _: discord.ui.Button):
        await interaction.response.send_message(f"Aww, hope things get better soon, {self.target.mention}! 💙", ephemeral=False)
        self.stop()

@bot.event
async def on_member_join(member: discord.Member):
    channel = member.guild.get_channel(WELCOME_CHANNEL_ID)
    if not isinstance(channel, discord.TextChannel):
        return
    count    = member.guild.member_count
    username = member.display_name
    avatar   = member.display_avatar.url
    card_url = (
        f"https://api.popcat.xyz/welcomecard"
        f"?background={urllib.parse.quote(WELCOME_BG_URL, safe='')}"
        f"&text1={urllib.parse.quote(username, safe='')}"
        f"&text2={urllib.parse.quote('Welcome to Giveaway Hangout', safe='')}"
        f"&text3={urllib.parse.quote(f'Member #{count}', safe='')}"
        f"&avatar={urllib.parse.quote(str(avatar), safe='')}"
    )
    embed = discord.Embed(title="✨ Welcome to Giveaway Hangout ✨",
                          description=(f"Hey **{username}** 💛\n\n🎉 Welcome to Giveaway Hangout!\n"
                                       f"🌟 You are member **#{count}**\n\nEnjoy giveaways, chats, events and have fun!"),
                          color=0xD4A373)
    embed.set_image(url=card_url)
    embed.set_footer(text="Thanks for joining Giveaway Hangout 💛")
    await channel.send(embed=embed)

@bot.event
async def on_message(message: discord.Message):
    if message.author.bot:
        return
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    if isinstance(message.author, discord.Member) and message.guild:
        async with pool.acquire() as conn:
            async with conn.cursor() as cur:
                await cur.execute("SELECT reason FROM afk_status WHERE guild_id=%s AND user_id=%s", (message.guild.id, message.author.id))
                row = await cur.fetchone()
        if row:
            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute("DELETE FROM afk_status WHERE guild_id=%s AND user_id=%s", (message.guild.id, message.author.id))
            await message.reply(f"👋 Welcome back {message.author.mention}! Your AFK has been removed.", delete_after=10)
    if message.guild and message.mentions:
        afk_notes = []
        for mentioned in message.mentions:
            if mentioned.bot or mentioned.id == message.author.id:
                continue
            async with pool.acquire() as conn:
                async with conn.cursor() as cur:
                    await cur.execute("SELECT reason, set_at FROM afk_status WHERE guild_id=%s AND user_id=%s", (message.guild.id, mentioned.id))
                    afk_row = await cur.fetchone()
            if afk_row:
                reason, set_at = afk_row
                afk_notes.append(f"💤 **{mentioned.display_name}** is AFK: {reason} (<t:{set_at}:R>)")
        if afk_notes:
            await message.reply("\n".join(afk_notes), delete_after=15)
    if bot.user and bot.user.mentioned_in(message) and not message.mention_everyone:
        prompt = message.content.replace(f"<@{bot.user.id}>","").replace(f"<@!{bot.user.id}>","").strip()
        if prompt:
            await _ai(message, prompt, message.author.id, is_slash=False)
        else:
            await message.reply("*Type a message or question!*")
        return
    if message.content.strip().lower() in ("hello","hi","hey"):
        member = message.author
        if isinstance(member, discord.Member):
            await message.reply(f"Hey {member.mention}! How are you doing?", view=HelloView(target=member))
        return
    await bot.process_commands(message)

# ══════════════════════════════════════════════════════════════════════════════
# BACKGROUND TASKS
# ══════════════════════════════════════════════════════════════════════════════

_STATUS_ENTRIES: list[tuple[discord.ActivityType, str]] = [
    (discord.ActivityType.playing,   "Join Giveaway Hangout! link in bio."),
    (discord.ActivityType.listening, "DM Nirmit if any error occurs"),
    (discord.ActivityType.watching,  "Giveaways Hangout Members"),
    (discord.ActivityType.playing,   "use !ping to check if bot is online!"),
]
_status_index: int = 0

@tasks.loop(seconds=15)
async def presence_loop() -> None:
    global _status_index
    atype, name = _STATUS_ENTRIES[_status_index % len(_STATUS_ENTRIES)]
    await bot.change_presence(activity=discord.Activity(type=atype, name=name))
    _status_index += 1

@tasks.loop(seconds=30)
async def reminder_loop():
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("SELECT id, user_id, channel_id, message FROM reminders WHERE remind_at <= %s", (now,))
            rows = await cur.fetchall()
            if rows:
                ids = tuple(r[0] for r in rows)
                await cur.execute(f"DELETE FROM reminders WHERE id IN ({','.join(['%s']*len(ids))})", ids)
    for rid, user_id, channel_id, message in rows:
        ch = bot.get_channel(channel_id)
        if isinstance(ch, discord.TextChannel):
            await ch.send(f"⏰ <@{user_id}> Reminder: **{message}**")

@tasks.loop(seconds=60)
async def giveaway_loop():
    pool: aiomysql.Pool = bot.db_pool  # type: ignore[attr-defined]
    now = int(time.time())
    async with pool.acquire() as conn:
        async with conn.cursor() as cur:
            await cur.execute("UPDATE giveaways SET ended=1 WHERE ended=0 AND end_at <= %s", (now,))

# ══════════════════════════════════════════════════════════════════════════════
# ON READY
# ══════════════════════════════════════════════════════════════════════════════

@bot.event
async def on_ready():
    bot.db_pool = await get_db_pool()  # type: ignore[attr-defined]
    await db_init(bot.db_pool)  # type: ignore[attr-defined]
    if not reminder_loop.is_running(): reminder_loop.start()
    if not giveaway_loop.is_running(): giveaway_loop.start()
    if not presence_loop.is_running(): presence_loop.start()
    for guild in bot.guilds:
        try:
            bot.tree.clear_commands(guild=guild)
            await bot.tree.sync(guild=guild)
        except Exception:
            pass
    try:
        synced = await bot.tree.sync()
        print(f"[Main Bot] Synced {len(synced)} slash command(s).")
    except Exception as exc:
        print(f"[Main Bot] Failed to sync commands: {exc}")
    print(f"[Main Bot] Ready — logged in as {bot.user} (ID: {bot.user.id})")

if __name__ == "__main__":
    if not TOKEN:
        print("Error: no bot token provided. Pass it as the first argument.")
        sys.exit(1)
    bot.run(TOKEN)
