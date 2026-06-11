#!/usr/bin/env python3
"""
CLOVER Discord Bot — Python edition for orihost
All commands: /alliance-create, /alliance-member, /weekly-checkup,
              /a-set, /strike, /warning, /ad,
              /mod (warn, kick, ban, mute, history, remove-warn, unban, case,
                    note, appeal-list, clear-history),
              /modset (give, remove, list)  — Admin only
"""
import sys
import os
import json
import asyncio
import datetime
from pathlib import Path
from typing import List, Optional

import discord
from discord import app_commands

# ── Config ─────────────────────────────────────────────────────────────────────
REQUIRED_ROLE      = "Clover bot access+"
ALLIANCE_CATEGORY  = "🤝Alliances"
ARCHIVE_CATEGORY   = "Achived"
LOG_CATEGORY       = "Logs"
LOG_CHANNEL        = "alliance-logs"
LIST_CHANNEL       = "list"
STRIKES_TO_DISBAND = 3
SUPPORT_NOTE       = "\n\n-# 💬 If you have any suggestions or something seems wrong, DM or ping **Nirmit**."

DATA_DIR  = Path(os.environ.get("CLOVER_DATA_DIR", "/home/container/data"))
DATA_FILE = DATA_DIR / "alliances.json"
LOGO_PATH = Path("/home/container/clover.jpg")

# ── Moderation config ───────────────────────────────────────────────────────────
MOD_LEVELS: dict[str, int] = {"Lvl 1": 1, "Lvl 2": 2, "Lvl 3": 3}
APPEAL_CHANNEL_ID = 1502370153332211904
MOD_FILE = DATA_DIR / "moderation.json"

# ── Token ───────────────────────────────────────────────────────────────────────
TOKEN = (
    sys.argv[1]
    if len(sys.argv) > 1
    else os.environ.get("DISCORD_BOT_TOKEN", os.environ.get("DISCORD_TOKEN", ""))
)
if not TOKEN:
    print("ERROR: No Discord token. Pass it as first argument or set DISCORD_TOKEN env var.")
    sys.exit(1)

# ── Data helpers ────────────────────────────────────────────────────────────────
def load_store() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        data: dict = {"alliances": {}}
        save_store(data)
        return data
    with open(DATA_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("alliances", {})
    return data


def save_store(data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# ── Moderation data helpers ─────────────────────────────────────────────────────
def load_mod_store() -> dict:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not MOD_FILE.exists():
        data: dict = {"records": {}, "next_case": 1, "appeals": [], "next_appeal": 1, "log_channel_id": None}
        save_mod_store(data)
        return data
    with open(MOD_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)
    data.setdefault("records", {})
    data.setdefault("next_case", 1)
    data.setdefault("appeals", [])
    data.setdefault("next_appeal", 1)
    data.setdefault("log_channel_id", None)
    return data


def save_mod_store(data: dict) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    with open(MOD_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def next_case_id(store: dict) -> str:
    cid = store.get("next_case", 1)
    store["next_case"] = cid + 1
    return f"#{cid:04d}"


def next_appeal_id(store: dict) -> str:
    aid = store.get("next_appeal", 1)
    store["next_appeal"] = aid + 1
    return f"A#{aid:04d}"


def get_user_history_embed_fields(store: dict, user_id: str) -> list[tuple[str, str]]:
    rec = store.get("records", {}).get(str(user_id), {})
    warns = rec.get("warns", [])
    kicks = rec.get("kicks", [])
    bans  = rec.get("bans", [])
    mutes = rec.get("mutes", [])
    notes = rec.get("notes", [])
    fields = []
    fields.append(("📊 Summary", (
        f"⚠️ Warnings: **{len(warns)}**\n"
        f"👢 Kicks: **{len(kicks)}**\n"
        f"🔇 Mutes: **{len(mutes)}**\n"
        f"🔨 Bans: **{len(bans)}**\n"
        f"📌 Staff Notes: **{len(notes)}**"
    )))
    if warns:
        text = "\n".join(
            f"**{w['caseId']}** {w['reason'][:60]} — {w['issuedBy'][:20]} ({w['timestamp'][:10]})"
            for w in warns[-5:]
        )
        fields.append(("⚠️ Recent Warnings", text[:1024]))
    if kicks:
        text = "\n".join(
            f"**{k['caseId']}** {k['reason'][:60]} — {k['issuedBy'][:20]} ({k['timestamp'][:10]})"
            for k in kicks[-3:]
        )
        fields.append(("👢 Recent Kicks", text[:1024]))
    if mutes:
        text = "\n".join(
            f"**{m['caseId']}** {m['reason'][:50]} ({m.get('duration','?')}) — {m['issuedBy'][:20]} ({m['timestamp'][:10]})"
            for m in mutes[-3:]
        )
        fields.append(("🔇 Recent Mutes", text[:1024]))
    if bans:
        text = "\n".join(
            f"**{b['caseId']}** {b['reason'][:60]} — {b['issuedBy'][:20]} ({b['timestamp'][:10]})"
            for b in bans[-3:]
        )
        fields.append(("🔨 Recent Bans", text[:1024]))
    if notes:
        text = "\n".join(
            f"**{i+1}.** {n['note'][:80]} — {n['addedBy'][:20]} ({n['timestamp'][:10]})"
            for i, n in enumerate(notes[-5:])
        )
        fields.append(("📌 Staff Notes (private)", text[:1024]))
    return fields


# ── Embed helpers ───────────────────────────────────────────────────────────────
def base_embed() -> discord.Embed:
    embed = discord.Embed(color=0x57F287)
    embed.set_thumbnail(url="attachment://clover.jpg")
    return embed


def logo_files() -> List[discord.File]:
    if LOGO_PATH.exists():
        return [discord.File(str(LOGO_PATH), filename="clover.jpg")]
    return []


def has_access(interaction: discord.Interaction) -> bool:
    if not interaction.guild or not isinstance(interaction.user, discord.Member):
        return False
    return any(r.name == REQUIRED_ROLE for r in interaction.user.roles)


def format_command_invocation(interaction: discord.Interaction) -> tuple[str, str]:
    """Return (full_command_path, formatted_options_string) from raw interaction data."""
    data = interaction.data or {}
    cmd_name = data.get("name", "unknown")
    parts: list[str] = [f"/{cmd_name}"]
    opts_text: list[str] = []

    def parse_opts(opts: list[dict]) -> None:
        for opt in opts:
            opt_type = opt.get("type", 0)
            if opt_type in (1, 2):
                parts.append(opt["name"])
                parse_opts(opt.get("options", []))
            else:
                value = opt.get("value", "?")
                opts_text.append(f"{opt['name']}={value}")

    parse_opts(data.get("options", []))
    return " ".join(parts), (", ".join(opts_text) if opts_text else "—")


async def send_command_log(interaction: discord.Interaction) -> None:
    """Fire-and-forget: post a log embed to the configured log channel."""
    try:
        store = load_mod_store()
        ch_id = store.get("log_channel_id")
        if not ch_id:
            return
        log_ch = bot.get_channel(int(ch_id))
        if not log_ch or not isinstance(log_ch, discord.TextChannel):
            return

        cmd_path, opts_str = format_command_invocation(interaction)

        color_map = {
            "/mod":    0xED4245,
            "/modset": 0x5865F2,
            "/strike": 0xFEE75C,
            "/warning":0xFEE75C,
            "/alliance": 0x57F287,
        }
        color = 0x57F287
        for prefix, c in color_map.items():
            if cmd_path.startswith(prefix):
                color = c
                break

        e = discord.Embed(color=color, timestamp=datetime.datetime.now(datetime.timezone.utc))
        e.set_author(
            name=f"{interaction.user} used {cmd_path}",
            icon_url=interaction.user.display_avatar.url,
        )
        e.add_field(name="📟 Command",  value=f"`{cmd_path}`",                                    inline=True)
        e.add_field(name="👤 User",     value=f"{interaction.user.mention} (`{interaction.user.id}`)", inline=True)
        e.add_field(
            name="📍 Channel",
            value=interaction.channel.mention if interaction.channel else "DM",
            inline=True,
        )
        e.add_field(name="⚙️ Options",  value=f"`{opts_str[:500]}`",                              inline=False)
        e.set_footer(text=f"Guild: {interaction.guild.name if interaction.guild else 'DM'}")
        await log_ch.send(embed=e)
    except Exception:
        pass


def get_mod_level(interaction: discord.Interaction) -> int:
    if not interaction.guild or not isinstance(interaction.user, discord.Member):
        return 0
    level = 0
    for role in interaction.user.roles:
        lvl = MOD_LEVELS.get(role.name, 0)
        if lvl > level:
            level = lvl
    return level


# ── Autocomplete ────────────────────────────────────────────────────────────────
async def alliance_autocomplete(
    interaction: discord.Interaction, current: str
) -> List[app_commands.Choice[str]]:
    store = load_store()
    lower = current.lower()
    choices = []
    for a in store["alliances"].values():
        if lower in a["name"].lower():
            choices.append(app_commands.Choice(name=a["name"], value=a["name"].lower()))
        if len(choices) >= 25:
            break
    return choices


# ── Category / channel helpers ──────────────────────────────────────────────────
async def get_or_create_category(
    guild: discord.Guild, name: str, private: bool = False
) -> discord.CategoryChannel:
    cat = discord.utils.get(guild.categories, name=name)
    if not cat:
        overwrites = {}
        if private:
            overwrites[guild.default_role] = discord.PermissionOverwrite(view_channel=False)
        cat = await guild.create_category(name, overwrites=overwrites)
    return cat


async def ensure_log_channel(guild: discord.Guild) -> discord.TextChannel:
    log_cat = await get_or_create_category(guild, LOG_CATEGORY, private=True)
    ch = discord.utils.get(log_cat.channels, name=LOG_CHANNEL)
    if not ch:
        overwrites = {guild.default_role: discord.PermissionOverwrite(view_channel=False)}
        ch = await guild.create_text_channel(LOG_CHANNEL, category=log_cat, overwrites=overwrites)
    return ch  # type: ignore[return-value]


# ── Sync helpers ────────────────────────────────────────────────────────────────
async def sync_log_embed(guild: discord.Guild, store: dict, alliance_key: str) -> None:
    a = store["alliances"].get(alliance_key)
    if not a:
        return
    ch = await ensure_log_channel(guild)

    strikes  = a.get("strikes", [])
    warnings = a.get("warnings", [])

    embed = base_embed()
    embed.title = f"📋 {a['name']}"
    embed.color = (
        0xED4245 if len(strikes) >= STRIKES_TO_DISBAND
        else 0xFEE75C if strikes
        else 0x57F287
    )
    embed.add_field(name="⚠️ Strikes",  value=str(len(strikes)),  inline=True)
    embed.add_field(name="🚨 Warnings", value=str(len(warnings)), inline=True)

    strike_text  = "\n".join(
        f"**{i+1}.** {s['reason']} — {s['issuedBy']}" for i, s in enumerate(strikes)
    ) or "None"
    warning_text = "\n".join(
        f"**{i+1}.** {w['reason']} — {w['issuedBy']}" for i, w in enumerate(warnings)
    ) or "None"

    embed.add_field(name="Strike Log",  value=strike_text[:1024],  inline=False)
    embed.add_field(name="Warning Log", value=warning_text[:1024], inline=False)
    embed.timestamp = datetime.datetime.now(datetime.timezone.utc)

    msg_ids: dict = store.setdefault("logMessageIds", {})
    msg_id = msg_ids.get(alliance_key)

    if msg_id:
        try:
            msg = await ch.fetch_message(int(msg_id))
            await msg.edit(embed=embed)
            return
        except Exception:
            pass

    msg = await ch.send(embed=embed, files=logo_files())
    msg_ids[alliance_key] = str(msg.id)
    save_store(store)


async def mark_log_archived(guild: discord.Guild, store: dict, alliance: dict) -> None:
    key    = alliance["name"].lower()
    msg_id = store.get("logMessageIds", {}).get(key)
    if not msg_id:
        return
    try:
        log_cat = discord.utils.get(guild.categories, name=LOG_CATEGORY)
        if not log_cat:
            return
        log_ch = discord.utils.get(log_cat.channels, name=LOG_CHANNEL)
        if not log_ch or not isinstance(log_ch, discord.TextChannel):
            return
        msg = await log_ch.fetch_message(int(msg_id))
        if msg.embeds:
            e = msg.embeds[0].copy()
            e.title = f"📁 {alliance['name']} (Archived)"
            e.color = discord.Color(0x5865F2)
            await msg.edit(embed=e)
    except Exception:
        pass


async def sync_alliance_list(guild: discord.Guild, store: dict) -> None:
    list_ch = discord.utils.get(guild.text_channels, name=LIST_CHANNEL)
    if not list_ch:
        return

    alliances = list(store["alliances"].values())
    embed = base_embed()
    embed.title = "🌿 Alliance List"
    embed.description = f"Total alliances: **{len(alliances)}**"

    for a in alliances:
        members    = a.get("members", [])
        member_str = " ".join(f"<@{m}>" for m in members) if members else "None"
        embed.add_field(
            name=a["name"],
            value=(
                f"<#{a['channelId']}>\n"
                f"Members: {member_str}\n"
                f"⚠️ {len(a.get('strikes', []))} strikes • "
                f"🚨 {len(a.get('warnings', []))} warnings"
            ),
            inline=False,
        )

    embed.timestamp = datetime.datetime.now(datetime.timezone.utc)

    list_msg_id = store.get("listMessageId")
    if list_msg_id:
        try:
            msg = await list_ch.fetch_message(int(list_msg_id))
            await msg.edit(embed=embed)
            return
        except Exception:
            pass

    msg = await list_ch.send(embed=embed, files=logo_files())
    store["listMessageId"] = str(msg.id)
    save_store(store)


# ── Weekly checkup ──────────────────────────────────────────────────────────────
async def do_weekly_checkup(guild: discord.Guild) -> tuple[int, int]:
    store    = load_store()
    alliances = list(store["alliances"].values())
    if not alliances:
        return 0, 0

    embed = base_embed()
    embed.title = "📋 Weekly Checkup"
    embed.description = (
        "Its time for weekly checkup, please fill out this form before the week ends.\n\n"
        "**Requirements for other alliance to become your alliance:(If any changes are made)**\n\n"
        "**Current member:**\n\n"
        "**🔗Link:**\n"
        "**Discord:**\n"
        "**Roblox (if available):**"
    )
    embed.color = 0x57F287
    embed.timestamp = datetime.datetime.now(datetime.timezone.utc)

    sent = failed = 0
    for a in alliances:
        try:
            ch = guild.get_channel(int(a["channelId"]))
            if ch and isinstance(ch, discord.TextChannel):
                await ch.send(content=f"<@&{a['roleId']}>", embed=embed, files=logo_files())
                sent += 1
            else:
                failed += 1
        except Exception:
            failed += 1
    return sent, failed


async def weekly_checkup_loop(bot: discord.Client) -> None:
    """Fires every Sunday at 05:00 UTC (= 10:30 AM IST)."""
    await bot.wait_until_ready()
    while not bot.is_closed():
        now = datetime.datetime.now(datetime.timezone.utc)
        days_until_sun = (6 - now.weekday()) % 7
        if days_until_sun == 0 and now.hour >= 5:
            days_until_sun = 7
        next_run = (now + datetime.timedelta(days=days_until_sun)).replace(
            hour=5, minute=0, second=0, microsecond=0
        )
        wait_secs = (next_run - now).total_seconds()
        print(f"[Cron] Next weekly checkup in {wait_secs/3600:.1f}h at {next_run.isoformat()}")
        await asyncio.sleep(wait_secs)
        if bot.guilds:
            guild = bot.guilds[0]
            sent, failed = await do_weekly_checkup(guild)
            print(f"[Cron] Weekly checkup sent to {sent} alliance(s), {failed} failed.")


# ── Bot setup ───────────────────────────────────────────────────────────────────
intents = discord.Intents(guilds=True, members=True)
bot  = discord.Client(intents=intents)
tree = app_commands.CommandTree(bot)


# ── /alliance-create ────────────────────────────────────────────────────────────
@tree.command(name="alliance-create", description="Create a new alliance with a channel and role")
@app_commands.describe(
    name="Alliance name",
    member1="First member",
    member2="Second member (optional)",
)
async def alliance_create(
    interaction: discord.Interaction,
    name: str,
    member1: discord.Member,
    member2: Optional[discord.Member] = None,
) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    guild = interaction.guild
    store = load_store()
    key   = name.lower()

    if key in store["alliances"]:
        e = base_embed(); e.color = 0xED4245
        e.description = f"An alliance named **{name}** already exists.{SUPPORT_NOTE}"
        await interaction.followup.send(embed=e, files=logo_files())
        return

    cat  = await get_or_create_category(guild, ALLIANCE_CATEGORY)
    role = await guild.create_role(name=name, mentionable=True, reason="Alliance created")

    members    = [m for m in [member1, member2] if m is not None]
    member_ids = []
    for m in members:
        try:
            await m.add_roles(role)
            member_ids.append(str(m.id))
        except Exception:
            pass

    overwrites = {
        guild.default_role: discord.PermissionOverwrite(view_channel=False),
        role: discord.PermissionOverwrite(view_channel=True, send_messages=True),
    }
    channel = await guild.create_text_channel(
        name.lower().replace(" ", "-"),
        category=cat,
        overwrites=overwrites,
        reason="Alliance created",
    )

    store["alliances"][key] = {
        "name":      name,
        "channelId": str(channel.id),
        "roleId":    str(role.id),
        "members":   member_ids,
        "strikes":   [],
        "warnings":  [],
        "createdAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    }
    save_store(store)

    await sync_log_embed(guild, store, key)
    await sync_alliance_list(guild, store)

    e = base_embed(); e.color = 0x57F287; e.title = "✅ Alliance Created"
    e.add_field(name="📢 Channel", value=channel.mention, inline=True)
    e.add_field(name="🏷️ Role",    value=role.mention,    inline=True)
    e.add_field(name="👥 Members", value=" ".join(m.mention for m in members), inline=True)
    e.description = SUPPORT_NOTE
    await interaction.followup.send(embed=e, files=logo_files())


# ── /alliance-member ─────────────────────────────────────────────────────────────
alliance_member_group = app_commands.Group(
    name="alliance-member", description="Add or remove members from an alliance"
)


@alliance_member_group.command(name="add", description="Add a member to an alliance")
@app_commands.describe(alliance="Alliance name", member="Member to add")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def alliance_member_add(
    interaction: discord.Interaction, alliance: str, member: discord.Member
) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store = load_store()
    key   = alliance.lower()
    a     = store["alliances"].get(key)
    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    if str(member.id) in a["members"]:
        e = base_embed(); e.color = 0xFEE75C
        e.description = f"{member.mention} is already in **{a['name']}**.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    role = interaction.guild.get_role(int(a["roleId"]))
    if role:
        await member.add_roles(role)

    a["members"].append(str(member.id))
    save_store(store)
    await sync_log_embed(interaction.guild, store, key)
    await sync_alliance_list(interaction.guild, store)

    e = base_embed(); e.color = 0x57F287; e.title = "✅ Member Added"
    e.description = f"{member.mention} added to **{a['name']}** and given the alliance role.{SUPPORT_NOTE}"
    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


@alliance_member_group.command(name="remove", description="Remove a member from an alliance")
@app_commands.describe(alliance="Alliance name", member="Member to remove")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def alliance_member_remove(
    interaction: discord.Interaction, alliance: str, member: discord.Member
) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store = load_store()
    key   = alliance.lower()
    a     = store["alliances"].get(key)
    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    if str(member.id) not in a["members"]:
        e = base_embed(); e.color = 0xFEE75C
        e.description = f"{member.mention} is not in **{a['name']}**.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    role = interaction.guild.get_role(int(a["roleId"]))
    if role:
        try:
            await member.remove_roles(role)
        except Exception:
            pass

    a["members"] = [m for m in a["members"] if m != str(member.id)]
    save_store(store)
    await sync_log_embed(interaction.guild, store, key)
    await sync_alliance_list(interaction.guild, store)

    e = base_embed(); e.color = 0x57F287; e.title = "✅ Member Removed"
    e.description = f"{member.mention} removed from **{a['name']}** and role stripped.{SUPPORT_NOTE}"
    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


tree.add_command(alliance_member_group)


# ── /weekly-checkup ─────────────────────────────────────────────────────────────
@tree.command(name="weekly-checkup", description="Send the weekly checkup to all alliance channels")
async def weekly_checkup(interaction: discord.Interaction) -> None:
    if not has_access(interaction):
        await interaction.response.send_message(
            f"You need the **{REQUIRED_ROLE}** role.", ephemeral=True
        )
        return

    await interaction.response.defer(ephemeral=True)
    store = load_store()
    if not store["alliances"]:
        await interaction.followup.send("No alliances registered yet.")
        return

    sent, failed = await do_weekly_checkup(interaction.guild)
    msg = f"Weekly checkup sent to **{sent}** alliance(s)."
    if failed:
        msg += f" Failed to reach {failed} channel(s)."
    await interaction.followup.send(msg)


# ── /a-set ──────────────────────────────────────────────────────────────────────
@tree.command(name="a-set", description="Set the alliance log/storage channel")
@app_commands.describe(channel="The channel to use for alliance logs")
async def a_set(interaction: discord.Interaction, channel: discord.TextChannel) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store = load_store()
    store["logChannelId"] = str(channel.id)
    save_store(store)

    e = base_embed(); e.color = 0x57F287; e.title = "✅ Log Channel Set"
    e.description = f"Alliance log channel set to {channel.mention}.{SUPPORT_NOTE}"
    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


# ── /strike ──────────────────────────────────────────────────────────────────────
strike_group = app_commands.Group(name="strike", description="Manage alliance strikes")


@strike_group.command(name="add", description="Add a strike to an alliance")
@app_commands.describe(alliance="Alliance name", reason="Reason for the strike")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def strike_add(interaction: discord.Interaction, alliance: str, reason: str) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    guild = interaction.guild
    store = load_store()
    key   = alliance.lower()
    a     = store["alliances"].get(key)
    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.followup.send(embed=e, files=logo_files())
        return

    a["strikes"].append({
        "reason":    reason,
        "issuedBy":  str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_store(store)
    await sync_log_embed(guild, store, key)

    # Notify the alliance channel
    alliance_ch = guild.get_channel(int(a["channelId"]))
    if isinstance(alliance_ch, discord.TextChannel):
        try:
            ce = base_embed(); ce.color = 0xFEE75C; ce.title = "⚠️ Strike Received"
            ce.description = f"<@&{a['roleId']}> Your alliance received a strike for: **{reason}**"
            ce.add_field(name="Total Strikes", value=str(len(a["strikes"])), inline=True)
            await alliance_ch.send(embed=ce, files=logo_files())
        except Exception:
            pass

    disbanded = len(a["strikes"]) >= STRIKES_TO_DISBAND
    if disbanded:
        for member_id in a.get("members", []):
            try:
                user = await bot.fetch_user(int(member_id))
                await user.send(
                    f"⚠️ Your alliance **{a['name']}** has been disbanded due to: **{reason}**.\n\n"
                    "If you want to appeal, you may open a ticket."
                )
            except Exception:
                pass
        if isinstance(alliance_ch, discord.TextChannel):
            try:
                de = base_embed(); de.color = 0xED4245; de.title = "🚫 Alliance Disbanded"
                de.description = (
                    f"<@&{a['roleId']}> This alliance has reached **{STRIKES_TO_DISBAND} strikes** "
                    f"and has been **disbanded** due to: **{reason}**.\n\n"
                    "All members have been notified via DM. To appeal, open a ticket."
                )
                await alliance_ch.send(embed=de, files=logo_files())
            except Exception:
                pass

    e = base_embed()
    e.color = 0xED4245 if disbanded else 0xFEE75C
    e.title = "🚫 Strike Added — Alliance Disbanded" if disbanded else "⚠️ Strike Added"
    e.description = (
        f"Strike added to **{a['name']}**. Total: **{len(a['strikes'])}**"
        + ("\n\n⚠️ Strike limit reached — members notified via DM." if disbanded else "")
        + SUPPORT_NOTE
    )
    await interaction.followup.send(embed=e, files=logo_files())


@strike_group.command(name="view", description="View strikes for an alliance")
@app_commands.describe(alliance="Alliance name")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def strike_view(interaction: discord.Interaction, alliance: str) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store = load_store()
    a     = store["alliances"].get(alliance.lower())
    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    strikes = a.get("strikes", [])
    e = base_embed(); e.color = 0xFEE75C; e.title = f"⚠️ Strikes — {a['name']}"
    if not strikes:
        e.description = "No strikes on record."
        e.set_footer(text="If anything seems wrong, DM or ping Nirmit")
    else:
        e.description = "\n\n".join(
            f"**{i+1}.** {s['reason']}\n  — by {s['issuedBy']} on {s['timestamp'][:10]}"
            for i, s in enumerate(strikes)
        )
        e.set_footer(text=f"Total: {len(strikes)} strike(s) • If anything seems wrong, DM or ping Nirmit")

    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


@strike_group.command(name="remove", description="Remove a strike from an alliance")
@app_commands.describe(alliance="Alliance name", index="Strike number to remove (from /strike view)")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def strike_remove(interaction: discord.Interaction, alliance: str, index: int) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store   = load_store()
    key     = alliance.lower()
    a       = store["alliances"].get(key)
    strikes = a["strikes"] if a else []

    if not a or index < 1 or index > len(strikes):
        e = base_embed(); e.color = 0xED4245
        e.description = (
            f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
            if not a
            else f"Invalid index. This alliance has {len(strikes)} strike(s).{SUPPORT_NOTE}"
        )
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    removed = strikes.pop(index - 1)
    save_store(store)
    await sync_log_embed(interaction.guild, store, key)

    e = base_embed(); e.color = 0x57F287; e.title = "✅ Strike Removed"
    e.description = f"Strike #{index} removed from **{a['name']}**: \"{removed['reason']}\"{SUPPORT_NOTE}"
    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


tree.add_command(strike_group)


# ── /warning ─────────────────────────────────────────────────────────────────────
warning_group = app_commands.Group(name="warning", description="Manage alliance warnings")


@warning_group.command(name="add", description="Add a warning to an alliance")
@app_commands.describe(alliance="Alliance name", reason="Reason for the warning")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def warning_add(interaction: discord.Interaction, alliance: str, reason: str) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    guild = interaction.guild
    store = load_store()
    key   = alliance.lower()
    a     = store["alliances"].get(key)
    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.followup.send(embed=e, files=logo_files())
        return

    a["warnings"].append({
        "reason":    reason,
        "issuedBy":  str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_store(store)
    await sync_log_embed(guild, store, key)

    alliance_ch = guild.get_channel(int(a["channelId"]))
    if isinstance(alliance_ch, discord.TextChannel):
        try:
            ce = base_embed(); ce.color = 0xED4245; ce.title = "🚨 Warning Received"
            ce.description = f"<@&{a['roleId']}> Your alliance received a warning for: **{reason}**"
            ce.add_field(name="Total Warnings", value=str(len(a["warnings"])), inline=True)
            await alliance_ch.send(embed=ce, files=logo_files())
        except Exception:
            pass

    e = base_embed(); e.color = 0xED4245; e.title = "🚨 Warning Added"
    e.description = f"Warning added to **{a['name']}**. Total: **{len(a['warnings'])}**{SUPPORT_NOTE}"
    await interaction.followup.send(embed=e, files=logo_files())


@warning_group.command(name="view", description="View warnings for an alliance")
@app_commands.describe(alliance="Alliance name")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def warning_view(interaction: discord.Interaction, alliance: str) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store    = load_store()
    a        = store["alliances"].get(alliance.lower())
    warnings = a["warnings"] if a else []

    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    e = base_embed(); e.color = 0xED4245; e.title = f"🚨 Warnings — {a['name']}"
    if not warnings:
        e.description = "No warnings on record."
        e.set_footer(text="If anything seems wrong, DM or ping Nirmit")
    else:
        e.description = "\n\n".join(
            f"**{i+1}.** {w['reason']}\n  — by {w['issuedBy']} on {w['timestamp'][:10]}"
            for i, w in enumerate(warnings)
        )
        e.set_footer(text=f"Total: {len(warnings)} warning(s) • If anything seems wrong, DM or ping Nirmit")

    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


@warning_group.command(name="remove", description="Remove a warning from an alliance")
@app_commands.describe(alliance="Alliance name", index="Warning number to remove (from /warning view)")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def warning_remove(interaction: discord.Interaction, alliance: str, index: int) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    store    = load_store()
    key      = alliance.lower()
    a        = store["alliances"].get(key)
    warnings = a["warnings"] if a else []

    if not a or index < 1 or index > len(warnings):
        e = base_embed(); e.color = 0xED4245
        e.description = (
            f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
            if not a
            else f"Invalid index. This alliance has {len(warnings)} warning(s).{SUPPORT_NOTE}"
        )
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    removed = warnings.pop(index - 1)
    save_store(store)
    await sync_log_embed(interaction.guild, store, key)

    e = base_embed(); e.color = 0x57F287; e.title = "✅ Warning Removed"
    e.description = f"Warning #{index} removed from **{a['name']}**: \"{removed['reason']}\"{SUPPORT_NOTE}"
    await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)


tree.add_command(warning_group)


# ── /ad ──────────────────────────────────────────────────────────────────────────
@tree.command(name="ad", description="Archive and disband an alliance")
@app_commands.describe(alliance="Alliance name")
@app_commands.autocomplete(alliance=alliance_autocomplete)
async def ad(interaction: discord.Interaction, alliance: str) -> None:
    if not has_access(interaction):
        e = base_embed(); e.color = 0xED4245
        e.description = f"You need the **{REQUIRED_ROLE}** role.{SUPPORT_NOTE}"
        await interaction.response.send_message(embed=e, files=logo_files(), ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    guild = interaction.guild
    store = load_store()
    key   = alliance.lower()
    a     = store["alliances"].get(key)
    if not a:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Alliance **{alliance}** not found.{SUPPORT_NOTE}"
        await interaction.followup.send(embed=e, files=logo_files())
        return

    archive_cat = discord.utils.get(guild.categories, name=ARCHIVE_CATEGORY)
    if not archive_cat:
        e = base_embed(); e.color = 0xED4245
        e.description = f"Could not find category **{ARCHIVE_CATEGORY}**. Please create it first.{SUPPORT_NOTE}"
        await interaction.followup.send(embed=e, files=logo_files())
        return

    await mark_log_archived(guild, store, a)

    role = guild.get_role(int(a["roleId"]))
    if role:
        try:
            await role.delete(reason=f"Alliance archived: {a['name']}")
        except Exception:
            pass

    ch = guild.get_channel(int(a["channelId"]))
    if isinstance(ch, discord.TextChannel):
        try:
            await ch.edit(
                category=archive_cat,
                overwrites={guild.default_role: discord.PermissionOverwrite(view_channel=False)},
                reason=f"Alliance archived: {a['name']}",
            )
            ae = base_embed(); ae.color = 0x5865F2; ae.title = "📁 Alliance Archived"
            ae.description = "This alliance has been **archived**. The channel and its history are preserved."
            await ch.send(embed=ae, files=logo_files())
        except Exception:
            pass

    del store["alliances"][key]
    save_store(store)
    await sync_alliance_list(guild, store)

    e = base_embed(); e.color = 0x5865F2; e.title = "📁 Alliance Archived"
    e.description = f"Alliance **{a['name']}** has been archived.{SUPPORT_NOTE}"
    e.add_field(name="🏷️ Role",    value="Deleted",                         inline=True)
    e.add_field(name="📢 Channel", value=f"Moved to **{ARCHIVE_CATEGORY}**", inline=True)
    e.add_field(name="👁️ Access",  value="All view access removed",          inline=True)
    await interaction.followup.send(embed=e, files=logo_files())


# ════════════════════════════════════════════════════════════════════════════════
# MODERATION SYSTEM
# ════════════════════════════════════════════════════════════════════════════════

# ── Appeal Modal ─────────────────────────────────────────────────────────────────
class AppealModal(discord.ui.Modal):
    appeal_type = discord.ui.TextInput(
        label="What are you appealing?",
        placeholder="e.g. Warning, Kick, Ban, Mute — state which action",
        max_length=100,
        style=discord.TextStyle.short,
    )
    appeal_reason = discord.ui.TextInput(
        label="Your reason / explanation",
        placeholder="Explain why you believe this action was incorrect...",
        max_length=1000,
        style=discord.TextStyle.paragraph,
    )

    def __init__(self, case_id: str, action: str, target_id: str, target_name: str, mod_reason: str) -> None:
        super().__init__(title=f"Appeal — Case {case_id}", timeout=300)
        self.case_id     = case_id
        self.action      = action
        self.target_id   = target_id
        self.target_name = target_name
        self.mod_reason  = mod_reason

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer(ephemeral=True)

        mod_store = load_mod_store()
        rec = mod_store.get("records", {}).get(self.target_id, {})
        appeal_id = next_appeal_id(mod_store)

        embed = discord.Embed(
            title=f"📋 Appeal — {self.action.upper()} | Case {self.case_id}",
            color=0xFEE75C,
            timestamp=datetime.datetime.now(datetime.timezone.utc),
        )
        embed.add_field(name="👤 User",           value=f"{self.target_name} (`{self.target_id}`)", inline=True)
        embed.add_field(name="⚖️ Action",         value=self.action.title(),                        inline=True)
        embed.add_field(name="📁 Case ID",         value=self.case_id,                              inline=True)
        embed.add_field(name="📝 Original Reason", value=self.mod_reason[:512],                     inline=False)
        embed.add_field(name="📣 Appealing",       value=str(self.appeal_type),                     inline=False)
        embed.add_field(name="💬 User's Reason",   value=str(self.appeal_reason)[:1024],             inline=False)

        warns = rec.get("warns", [])
        kicks = rec.get("kicks", [])
        bans  = rec.get("bans", [])
        mutes = rec.get("mutes", [])
        history_text = (
            f"⚠️ Warnings: {len(warns)} | 👢 Kicks: {len(kicks)} | "
            f"🔇 Mutes: {len(mutes)} | 🔨 Bans: {len(bans)}"
        )
        embed.add_field(name="📊 Full History Summary", value=history_text, inline=False)
        embed.set_footer(text=f"Appeal ID: {appeal_id} | Status: pending")

        mod_store["appeals"].append({
            "appealId":   appeal_id,
            "caseId":     self.case_id,
            "action":     self.action,
            "userId":     self.target_id,
            "userName":   self.target_name,
            "appealing":  str(self.appeal_type),
            "reason":     str(self.appeal_reason),
            "status":     "pending",
            "submittedAt": datetime.datetime.now(datetime.timezone.utc).isoformat(),
            "decidedBy":  None,
            "decidedAt":  None,
        })
        save_mod_store(mod_store)

        try:
            appeal_ch = bot.get_channel(APPEAL_CHANNEL_ID)
            if appeal_ch and isinstance(appeal_ch, discord.TextChannel):
                await appeal_ch.send(embed=embed, view=AppealDecisionView())
        except Exception:
            pass

        confirm = discord.Embed(
            title="✅ Appeal Submitted",
            description=(
                f"Your appeal for case **{self.case_id}** has been submitted (Appeal ID: **{appeal_id}**).\n"
                "The moderation team will review it and a decision will be posted."
            ),
            color=0x57F287,
        )
        await interaction.followup.send(embed=confirm, ephemeral=True)


# ── Appeal Button View (sent in DM) ──────────────────────────────────────────────
class AppealButtonView(discord.ui.View):
    def __init__(self, case_id: str, action: str, target_id: str, target_name: str, mod_reason: str) -> None:
        super().__init__(timeout=None)
        self.case_id     = case_id
        self.action      = action
        self.target_id   = target_id
        self.target_name = target_name
        self.mod_reason  = mod_reason

    @discord.ui.button(label="Submit Appeal", style=discord.ButtonStyle.blurple, emoji="📝", custom_id="appeal_submit")
    async def submit_appeal(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        modal = AppealModal(
            case_id     = self.case_id,
            action      = self.action,
            target_id   = self.target_id,
            target_name = self.target_name,
            mod_reason  = self.mod_reason,
        )
        await interaction.response.send_modal(modal)


# ── Appeal Decision View (sent in appeal channel) ────────────────────────────────
class AppealDecisionView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    def _parse_appeal_id(self, message: discord.Message) -> Optional[str]:
        if message.embeds and message.embeds[0].footer.text:
            footer = message.embeds[0].footer.text
            for part in footer.split("|"):
                part = part.strip()
                if part.startswith("Appeal ID:"):
                    return part.replace("Appeal ID:", "").strip()
        return None

    def _update_appeal_status(self, appeal_id: Optional[str], status: str, decided_by: str) -> None:
        if not appeal_id:
            return
        store = load_mod_store()
        for appeal in store.get("appeals", []):
            if appeal.get("appealId") == appeal_id:
                appeal["status"]    = status
                appeal["decidedBy"] = decided_by
                appeal["decidedAt"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
                break
        save_mod_store(store)

    @discord.ui.button(label="Approve", style=discord.ButtonStyle.green, emoji="✅", custom_id="appeal_approve")
    async def approve(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to decide appeals.", ephemeral=True)
            return
        now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        appeal_id = self._parse_appeal_id(interaction.message)
        self._update_appeal_status(appeal_id, "approved", str(interaction.user))
        embed = interaction.message.embeds[0] if interaction.message.embeds else discord.Embed()
        new_embed = embed.copy()
        new_embed.color = 0x57F287
        new_embed.set_footer(text=f"Appeal ID: {appeal_id} | Status: approved | ✅ APPROVED by {interaction.user} — {now_str}")
        for item in self.children:
            item.disabled = True  # type: ignore[attr-defined]
        await interaction.message.edit(embed=new_embed, view=self)
        await interaction.response.send_message("Appeal **approved**.", ephemeral=True)

    @discord.ui.button(label="Deny", style=discord.ButtonStyle.red, emoji="❌", custom_id="appeal_deny")
    async def deny(self, interaction: discord.Interaction, button: discord.ui.Button) -> None:
        if not isinstance(interaction.user, discord.Member) or not interaction.user.guild_permissions.manage_guild:
            await interaction.response.send_message("You don't have permission to decide appeals.", ephemeral=True)
            return
        now_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        appeal_id = self._parse_appeal_id(interaction.message)
        self._update_appeal_status(appeal_id, "denied", str(interaction.user))
        embed = interaction.message.embeds[0] if interaction.message.embeds else discord.Embed()
        new_embed = embed.copy()
        new_embed.color = 0xED4245
        new_embed.set_footer(text=f"Appeal ID: {appeal_id} | Status: denied | ❌ DENIED by {interaction.user} — {now_str}")
        for item in self.children:
            item.disabled = True  # type: ignore[attr-defined]
        await interaction.message.edit(embed=new_embed, view=self)
        await interaction.response.send_message("Appeal **denied**.", ephemeral=True)


# ── DM helper ────────────────────────────────────────────────────────────────────
async def send_action_dm(
    target: discord.Member,
    action: str,
    reason: str,
    case_id: str,
    guild_name: str,
    extra: str = "",
) -> None:
    action_titles = {
        "warn": ("⚠️ You have been Warned",      0xFEE75C),
        "kick": ("👢 You have been Kicked",       0xED4245),
        "ban":  ("🔨 You have been Banned",       0xED4245),
        "mute": ("🔇 You have been Muted",        0xFEE75C),
    }
    title, color = action_titles.get(action, ("📋 Moderation Action", 0x57F287))

    embed = discord.Embed(title=title, color=color,
                          timestamp=datetime.datetime.now(datetime.timezone.utc))
    embed.add_field(name="🏠 Server",   value=guild_name,  inline=True)
    embed.add_field(name="📁 Case ID",  value=case_id,     inline=True)
    embed.add_field(name="📝 Reason",   value=reason,      inline=False)
    if extra:
        embed.add_field(name="ℹ️ Details", value=extra, inline=False)
    embed.set_footer(text="You may submit an appeal using the button below.")

    view = AppealButtonView(
        case_id     = case_id,
        action      = action,
        target_id   = str(target.id),
        target_name = str(target),
        mod_reason  = reason,
    )
    try:
        await target.send(embed=embed, view=view)
    except discord.Forbidden:
        pass


# ── /mod command group ───────────────────────────────────────────────────────────
mod_group = app_commands.Group(name="mod", description="Moderation commands")


@mod_group.command(name="warn", description="Warn a member (Lvl 1, 2, 3)")
@app_commands.describe(member="Member to warn", reason="Reason for the warning")
async def mod_warn(interaction: discord.Interaction, member: discord.Member, reason: str) -> None:
    if get_mod_level(interaction) < 1:
        e = discord.Embed(color=0xED4245, description="❌ You need **Lvl 1**, **Lvl 2**, or **Lvl 3** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    store    = load_mod_store()
    case_id  = next_case_id(store)
    rec      = store["records"].setdefault(str(member.id), {"warns": [], "kicks": [], "bans": [], "mutes": []})
    rec["warns"].append({
        "caseId":    case_id,
        "reason":    reason,
        "issuedBy":  str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_mod_store(store)

    await send_action_dm(member, "warn", reason, case_id, interaction.guild.name)

    e = discord.Embed(title="⚠️ Member Warned", color=0xFEE75C,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member",  value=member.mention,         inline=True)
    e.add_field(name="📁 Case ID", value=case_id,                inline=True)
    e.add_field(name="📝 Reason",  value=reason,                 inline=False)
    e.add_field(name="📊 Total Warnings", value=str(len(rec["warns"])), inline=True)
    e.set_footer(text=f"Issued by {interaction.user}")
    await interaction.followup.send(embed=e)


@mod_group.command(name="kick", description="Kick a member (Lvl 2, 3)")
@app_commands.describe(member="Member to kick", reason="Reason for the kick")
async def mod_kick(interaction: discord.Interaction, member: discord.Member, reason: str) -> None:
    if get_mod_level(interaction) < 2:
        e = discord.Embed(color=0xED4245, description="❌ You need **Lvl 2** or **Lvl 3** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    store    = load_mod_store()
    case_id  = next_case_id(store)
    rec      = store["records"].setdefault(str(member.id), {"warns": [], "kicks": [], "bans": [], "mutes": []})
    rec["kicks"].append({
        "caseId":    case_id,
        "reason":    reason,
        "issuedBy":  str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_mod_store(store)

    await send_action_dm(member, "kick", reason, case_id, interaction.guild.name,
                         extra="You have been kicked and may rejoin the server if permitted.")
    try:
        await member.kick(reason=f"[{case_id}] {reason}")
    except discord.Forbidden:
        await interaction.followup.send("⚠️ Could not kick: missing permissions.", ephemeral=True)
        return

    e = discord.Embed(title="👢 Member Kicked", color=0xED4245,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member",  value=f"{member} (`{member.id}`)", inline=True)
    e.add_field(name="📁 Case ID", value=case_id,                     inline=True)
    e.add_field(name="📝 Reason",  value=reason,                      inline=False)
    e.set_footer(text=f"Issued by {interaction.user}")
    await interaction.followup.send(embed=e)


@mod_group.command(name="ban", description="Ban a member (Lvl 3 only)")
@app_commands.describe(member="Member to ban", reason="Reason for the ban", delete_days="Days of messages to delete (0–7)")
async def mod_ban(
    interaction: discord.Interaction,
    member: discord.Member,
    reason: str,
    delete_days: Optional[int] = 0,
) -> None:
    if get_mod_level(interaction) < 3:
        e = discord.Embed(color=0xED4245, description="❌ You need the **Lvl 3** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    delete_days = max(0, min(7, delete_days or 0))
    store    = load_mod_store()
    case_id  = next_case_id(store)
    rec      = store["records"].setdefault(str(member.id), {"warns": [], "kicks": [], "bans": [], "mutes": []})
    rec["bans"].append({
        "caseId":    case_id,
        "reason":    reason,
        "issuedBy":  str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_mod_store(store)

    await send_action_dm(member, "ban", reason, case_id, interaction.guild.name,
                         extra="You have been permanently banned. You may appeal using the button below.")
    try:
        await member.ban(reason=f"[{case_id}] {reason}", delete_message_days=delete_days)
    except discord.Forbidden:
        await interaction.followup.send("⚠️ Could not ban: missing permissions.", ephemeral=True)
        return

    e = discord.Embed(title="🔨 Member Banned", color=0xED4245,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member",  value=f"{member} (`{member.id}`)", inline=True)
    e.add_field(name="📁 Case ID", value=case_id,                     inline=True)
    e.add_field(name="📝 Reason",  value=reason,                      inline=False)
    e.set_footer(text=f"Issued by {interaction.user}")
    await interaction.followup.send(embed=e)


@mod_group.command(name="mute", description="Timeout (mute) a member (Lvl 1, 2, 3)")
@app_commands.describe(
    member="Member to mute",
    duration="Duration in minutes (max 40320 = 28 days)",
    reason="Reason for the mute",
)
async def mod_mute(
    interaction: discord.Interaction,
    member: discord.Member,
    duration: int,
    reason: str,
) -> None:
    if get_mod_level(interaction) < 1:
        e = discord.Embed(color=0xED4245, description="❌ You need at least the **Lvl 1** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    duration = max(1, min(40320, duration))
    await interaction.response.defer(ephemeral=True)
    store    = load_mod_store()
    case_id  = next_case_id(store)
    rec      = store["records"].setdefault(str(member.id), {"warns": [], "kicks": [], "bans": [], "mutes": []})
    rec["mutes"].append({
        "caseId":    case_id,
        "reason":    reason,
        "duration":  f"{duration}m",
        "issuedBy":  str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_mod_store(store)

    until = datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(minutes=duration)
    await send_action_dm(member, "mute", reason, case_id, interaction.guild.name,
                         extra=f"Duration: **{duration} minute(s)**. Expires <t:{int(until.timestamp())}:R>.")
    try:
        await member.timeout(until, reason=f"[{case_id}] {reason}")
    except discord.Forbidden:
        await interaction.followup.send("⚠️ Could not mute: missing permissions.", ephemeral=True)
        return

    e = discord.Embed(title="🔇 Member Muted", color=0xFEE75C,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member",   value=member.mention,  inline=True)
    e.add_field(name="📁 Case ID",  value=case_id,         inline=True)
    e.add_field(name="⏱️ Duration", value=f"{duration}m",  inline=True)
    e.add_field(name="📝 Reason",   value=reason,          inline=False)
    e.add_field(name="🔓 Expires",  value=f"<t:{int(until.timestamp())}:R>", inline=True)
    e.set_footer(text=f"Issued by {interaction.user}")
    await interaction.followup.send(embed=e)


@mod_group.command(name="history", description="View full moderation history of a member (Lvl 1, 2, 3)")
@app_commands.describe(member="Member to look up")
async def mod_history(interaction: discord.Interaction, member: discord.Member) -> None:
    if get_mod_level(interaction) < 1:
        e = discord.Embed(color=0xED4245, description="❌ You need at least the **Lvl 1** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    store  = load_mod_store()
    fields = get_user_history_embed_fields(store, str(member.id))

    e = discord.Embed(title=f"📋 Mod History — {member}",
                      color=0x5865F2,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.set_thumbnail(url=member.display_avatar.url)
    for name, value in fields:
        e.add_field(name=name, value=value, inline=False)
    if not fields:
        e.description = "No moderation records found for this member."
    e.set_footer(text=f"Requested by {interaction.user}")
    await interaction.response.send_message(embed=e, ephemeral=True)


@mod_group.command(name="remove-warn", description="Remove a warning from a member's record (Lvl 2, 3)")
@app_commands.describe(member="Member", index="Warning number to remove (use /mod history to find it)")
async def mod_remove_warn(interaction: discord.Interaction, member: discord.Member, index: int) -> None:
    if get_mod_level(interaction) < 2:
        e = discord.Embed(color=0xED4245, description="❌ You need **Lvl 2** or **Lvl 3** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    store = load_mod_store()
    rec   = store.get("records", {}).get(str(member.id), {})
    warns = rec.get("warns", [])

    if not warns or index < 1 or index > len(warns):
        e = discord.Embed(color=0xED4245,
                          description=f"Invalid index. **{member}** has {len(warns)} warning(s).")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    removed = warns.pop(index - 1)
    save_mod_store(store)

    e = discord.Embed(title="✅ Warning Removed", color=0x57F287)
    e.add_field(name="👤 Member",  value=member.mention,      inline=True)
    e.add_field(name="📁 Case ID", value=removed["caseId"],   inline=True)
    e.add_field(name="📝 Reason",  value=removed["reason"],   inline=False)
    e.set_footer(text=f"Removed by {interaction.user}")
    await interaction.response.send_message(embed=e, ephemeral=True)


@mod_group.command(name="unban", description="Unban a user by ID (Lvl 3 only)")
@app_commands.describe(user_id="Discord user ID to unban", reason="Reason for the unban")
async def mod_unban(interaction: discord.Interaction, user_id: str, reason: str) -> None:
    if get_mod_level(interaction) < 3:
        e = discord.Embed(color=0xED4245, description="❌ You need the **Lvl 3** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    try:
        user = await bot.fetch_user(int(user_id))
        await interaction.guild.unban(user, reason=reason)
    except (ValueError, discord.NotFound):
        await interaction.followup.send("❌ User not found or not banned.", ephemeral=True)
        return
    except discord.Forbidden:
        await interaction.followup.send("⚠️ Missing permissions to unban.", ephemeral=True)
        return

    e = discord.Embed(title="✅ User Unbanned", color=0x57F287,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 User",   value=f"{user} (`{user.id}`)", inline=True)
    e.add_field(name="📝 Reason", value=reason,                  inline=False)
    e.set_footer(text=f"Unbanned by {interaction.user}")
    await interaction.followup.send(embed=e)


@mod_group.command(name="case", description="Look up a specific moderation case by ID (Lvl 1, 2, 3)")
@app_commands.describe(case_id="Case ID, e.g. #0012")
async def mod_case(interaction: discord.Interaction, case_id: str) -> None:
    if get_mod_level(interaction) < 1:
        e = discord.Embed(color=0xED4245, description="❌ You need at least the **Lvl 1** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    case_id = case_id.strip()
    if not case_id.startswith("#"):
        case_id = f"#{case_id}"

    store = load_mod_store()
    found = None
    for uid, rec in store.get("records", {}).items():
        for action_type in ("warns", "kicks", "bans", "mutes"):
            for entry in rec.get(action_type, []):
                if entry.get("caseId") == case_id:
                    found = (uid, action_type.rstrip("s"), entry)
                    break
            if found:
                break
        if found:
            break

    if not found:
        e = discord.Embed(color=0xED4245, description=f"No case found with ID **{case_id}**.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    uid, action_type, entry = found
    action_emoji = {"warn": "⚠️", "kick": "👢", "ban": "🔨", "mute": "🔇"}.get(action_type, "📋")

    e = discord.Embed(
        title=f"{action_emoji} Case {case_id} — {action_type.title()}",
        color=0x5865F2,
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    e.add_field(name="👤 User ID",    value=f"<@{uid}> (`{uid}`)",  inline=True)
    e.add_field(name="⚖️ Action",     value=action_type.title(),    inline=True)
    e.add_field(name="📝 Reason",     value=entry["reason"],        inline=False)
    e.add_field(name="🛡️ Issued By",  value=entry["issuedBy"],      inline=True)
    e.add_field(name="🕒 Timestamp",  value=entry["timestamp"][:19].replace("T", " ") + " UTC", inline=True)
    if "duration" in entry:
        e.add_field(name="⏱️ Duration", value=entry["duration"], inline=True)
    e.set_footer(text=f"Requested by {interaction.user}")
    await interaction.response.send_message(embed=e, ephemeral=True)


@mod_group.command(name="clear-history", description="Wipe all mod records for a member (Lvl 3 only)")
@app_commands.describe(member="Member whose history to clear")
async def mod_clear_history(interaction: discord.Interaction, member: discord.Member) -> None:
    if get_mod_level(interaction) < 3:
        e = discord.Embed(color=0xED4245, description="❌ You need the **Lvl 3** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    store = load_mod_store()
    uid   = str(member.id)
    if uid in store.get("records", {}):
        del store["records"][uid]
        save_mod_store(store)

    e = discord.Embed(title="🗑️ History Cleared", color=0x57F287)
    e.description = f"All moderation records for {member.mention} have been wiped."
    e.set_footer(text=f"Cleared by {interaction.user}")
    await interaction.response.send_message(embed=e, ephemeral=True)


@mod_group.command(name="note", description="Add a private staff note to a member's record (Lvl 1, 2, 3)")
@app_commands.describe(member="Member to note", note="Private staff note (not visible to the member)")
async def mod_note(interaction: discord.Interaction, member: discord.Member, note: str) -> None:
    if get_mod_level(interaction) < 1:
        e = discord.Embed(color=0xED4245, description="❌ You need at least the **Lvl 1** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    store = load_mod_store()
    rec   = store["records"].setdefault(str(member.id), {"warns": [], "kicks": [], "bans": [], "mutes": [], "notes": []})
    rec.setdefault("notes", [])
    rec["notes"].append({
        "note":      note,
        "addedBy":   str(interaction.user),
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
    })
    save_mod_store(store)

    e = discord.Embed(title="📌 Staff Note Added", color=0x5865F2,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member",      value=member.mention,           inline=True)
    e.add_field(name="📌 Total Notes", value=str(len(rec["notes"])),   inline=True)
    e.add_field(name="📝 Note",        value=note,                     inline=False)
    e.set_footer(text=f"Added by {interaction.user} — only visible to staff via /mod history")
    await interaction.response.send_message(embed=e, ephemeral=True)


@mod_group.command(name="appeal-list", description="List all appeals filtered by status (Lvl 1, 2, 3)")
@app_commands.describe(status="Filter by status: all, pending, approved, denied")
@app_commands.choices(status=[
    app_commands.Choice(name="Pending only",  value="pending"),
    app_commands.Choice(name="Approved",      value="approved"),
    app_commands.Choice(name="Denied",        value="denied"),
    app_commands.Choice(name="All appeals",   value="all"),
])
async def mod_appeal_list(interaction: discord.Interaction, status: str = "pending") -> None:
    if get_mod_level(interaction) < 1:
        e = discord.Embed(color=0xED4245, description="❌ You need at least the **Lvl 1** role.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    store   = load_mod_store()
    appeals = store.get("appeals", [])

    if status != "all":
        appeals = [a for a in appeals if a.get("status") == status]

    appeals = list(reversed(appeals))

    status_emoji = {"pending": "🟡", "approved": "🟢", "denied": "🔴", "all": "📋"}
    color_map    = {"pending": 0xFEE75C, "approved": 0x57F287, "denied": 0xED4245, "all": 0x5865F2}

    e = discord.Embed(
        title=f"{status_emoji.get(status, '📋')} Appeals — {status.title()} ({len(appeals)} total)",
        color=color_map.get(status, 0x5865F2),
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )

    if not appeals:
        e.description = f"No **{status}** appeals found."
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    for appeal in appeals[:10]:
        st      = appeal.get("status", "pending")
        emoji   = {"pending": "🟡", "approved": "🟢", "denied": "🔴"}.get(st, "⚪")
        decided = f"\n└ {appeal['decidedBy']} ({appeal['decidedAt'][:10]})" if appeal.get("decidedBy") else ""
        e.add_field(
            name=f"{emoji} {appeal['appealId']} — {appeal['action'].upper()} | Case {appeal['caseId']}",
            value=(
                f"**User:** {appeal['userName']} (`{appeal['userId']}`)\n"
                f"**Appealing:** {appeal['appealing'][:60]}\n"
                f"**Submitted:** {appeal['submittedAt'][:10]}"
                f"{decided}"
            ),
            inline=False,
        )

    if len(appeals) > 10:
        e.set_footer(text=f"Showing 10 of {len(appeals)} — use the status filter to narrow results")
    else:
        e.set_footer(text=f"Requested by {interaction.user}")

    await interaction.response.send_message(embed=e, ephemeral=True)


tree.add_command(mod_group)


# ════════════════════════════════════════════════════════════════════════════════
# /modset — Admin-only: assign / remove mod level roles
# ════════════════════════════════════════════════════════════════════════════════

def is_admin(interaction: discord.Interaction) -> bool:
    if not interaction.guild or not isinstance(interaction.user, discord.Member):
        return False
    return interaction.user.guild_permissions.administrator


modset_group = app_commands.Group(name="modset", description="Assign or remove moderator level roles (Admin only)")


@modset_group.command(name="give", description="Give a moderator level role to a member")
@app_commands.describe(
    member="Member to promote",
    level="Mod level to assign",
)
@app_commands.choices(level=[
    app_commands.Choice(name="Lvl 1 — Can warn",              value=1),
    app_commands.Choice(name="Lvl 2 — Can warn & kick",       value=2),
    app_commands.Choice(name="Lvl 3 — Can warn, kick & ban",  value=3),
])
async def modset_give(interaction: discord.Interaction, member: discord.Member, level: int) -> None:
    if not is_admin(interaction):
        e = discord.Embed(color=0xED4245, description="❌ Only **Administrators** can assign mod roles.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    guild    = interaction.guild
    role_name = f"Lvl {level}"

    role = discord.utils.get(guild.roles, name=role_name)
    if not role:
        try:
            role_colors = {1: discord.Color.from_rgb(87, 242, 135),
                           2: discord.Color.from_rgb(254, 231, 92),
                           3: discord.Color.from_rgb(237, 66, 69)}
            role = await guild.create_role(
                name=role_name,
                color=role_colors.get(level, discord.Color.default()),
                reason=f"Modset: created by {interaction.user}",
            )
        except discord.Forbidden:
            await interaction.followup.send("⚠️ Missing permissions to create the role.", ephemeral=True)
            return

    if role in member.roles:
        e = discord.Embed(color=0xFEE75C,
                          description=f"{member.mention} already has the **{role_name}** role.")
        await interaction.followup.send(embed=e, ephemeral=True)
        return

    try:
        await member.add_roles(role, reason=f"Modset give by {interaction.user}")
    except discord.Forbidden:
        await interaction.followup.send("⚠️ Missing permissions to assign the role.", ephemeral=True)
        return

    level_perms = {
        1: "⚠️ Warn, 🔇 Mute",
        2: "⚠️ Warn, 🔇 Mute, 👢 Kick",
        3: "⚠️ Warn, 🔇 Mute, 👢 Kick, 🔨 Ban",
    }
    e = discord.Embed(title="✅ Mod Role Assigned", color=0x57F287,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member",      value=member.mention,                 inline=True)
    e.add_field(name="🛡️ Role",        value=role.mention,                   inline=True)
    e.add_field(name="🔑 Permissions", value=level_perms.get(level, "—"),    inline=False)
    e.set_footer(text=f"Assigned by {interaction.user}")
    await interaction.followup.send(embed=e)


@modset_group.command(name="remove", description="Remove a moderator level role from a member")
@app_commands.describe(
    member="Member to demote",
    level="Mod level to remove",
)
@app_commands.choices(level=[
    app_commands.Choice(name="Lvl 1", value=1),
    app_commands.Choice(name="Lvl 2", value=2),
    app_commands.Choice(name="Lvl 3", value=3),
])
async def modset_remove(interaction: discord.Interaction, member: discord.Member, level: int) -> None:
    if not is_admin(interaction):
        e = discord.Embed(color=0xED4245, description="❌ Only **Administrators** can remove mod roles.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    await interaction.response.defer(ephemeral=True)
    role_name = f"Lvl {level}"
    role      = discord.utils.get(interaction.guild.roles, name=role_name)

    if not role or role not in member.roles:
        e = discord.Embed(color=0xFEE75C,
                          description=f"{member.mention} doesn't have the **{role_name}** role.")
        await interaction.followup.send(embed=e, ephemeral=True)
        return

    try:
        await member.remove_roles(role, reason=f"Modset remove by {interaction.user}")
    except discord.Forbidden:
        await interaction.followup.send("⚠️ Missing permissions to remove the role.", ephemeral=True)
        return

    e = discord.Embed(title="✅ Mod Role Removed", color=0x57F287,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="👤 Member", value=member.mention,  inline=True)
    e.add_field(name="🛡️ Role",   value=f"**{role_name}**", inline=True)
    e.set_footer(text=f"Removed by {interaction.user}")
    await interaction.followup.send(embed=e)


@modset_group.command(name="list", description="List all current moderators and their levels")
async def modset_list(interaction: discord.Interaction) -> None:
    if not is_admin(interaction):
        e = discord.Embed(color=0xED4245, description="❌ Only **Administrators** can view the mod roster.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    guild = interaction.guild
    e = discord.Embed(title="🛡️ Moderator Roster", color=0x5865F2,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))

    any_found = False
    for level in (3, 2, 1):
        role_name = f"Lvl {level}"
        role      = discord.utils.get(guild.roles, name=role_name)
        if not role or not role.members:
            e.add_field(name=f"Lvl {level}", value="*No members*", inline=False)
            continue
        any_found = True
        level_perms = {
            1: "Warn, Mute",
            2: "Warn, Mute, Kick",
            3: "Warn, Mute, Kick, Ban",
        }
        members_str = " ".join(m.mention for m in role.members)
        e.add_field(
            name=f"🛡️ Lvl {level} — {level_perms[level]}",
            value=members_str[:1024],
            inline=False,
        )

    if not any_found:
        e.description = "No moderators assigned yet. Use `/modset give` to assign roles."
    e.set_footer(text=f"Requested by {interaction.user}")
    await interaction.response.send_message(embed=e, ephemeral=True)


tree.add_command(modset_group)


# ════════════════════════════════════════════════════════════════════════════════
# /logset — Admin only: set the command audit-log channel
# ════════════════════════════════════════════════════════════════════════════════

@tree.command(name="logset", description="Set the channel where every command usage is logged (Admin only)")
@app_commands.describe(channel="Channel to send command logs to")
async def logset(interaction: discord.Interaction, channel: discord.TextChannel) -> None:
    if not is_admin(interaction):
        e = discord.Embed(color=0xED4245, description="❌ Only **Administrators** can configure the log channel.")
        await interaction.response.send_message(embed=e, ephemeral=True)
        return

    store = load_mod_store()
    store["log_channel_id"] = str(channel.id)
    save_mod_store(store)

    e = discord.Embed(title="✅ Command Log Channel Set", color=0x57F287,
                      timestamp=datetime.datetime.now(datetime.timezone.utc))
    e.add_field(name="📋 Channel", value=channel.mention, inline=True)
    e.description = (
        f"Every slash command used in this server will now be logged to {channel.mention}.\n"
        "Use `/logset` again with a different channel to change it."
    )
    e.set_footer(text=f"Set by {interaction.user}")
    await interaction.response.send_message(embed=e, ephemeral=True)

    confirm = discord.Embed(
        title="🔍 Command Logging Active",
        description="This channel will now receive a log entry every time a slash command is used.",
        color=0x57F287,
        timestamp=datetime.datetime.now(datetime.timezone.utc),
    )
    confirm.set_footer(text=f"Configured by {interaction.user}")
    await channel.send(embed=confirm)


# ── Events ───────────────────────────────────────────────────────────────────────
@bot.event
async def on_ready() -> None:
    print(f"✅ Logged in as {bot.user} ({bot.user.id})")
    bot.add_view(AppealDecisionView())
    await tree.sync()
    print("✅ Slash commands synced globally.")
    asyncio.ensure_future(weekly_checkup_loop(bot))


@bot.event
async def on_interaction(interaction: discord.Interaction) -> None:
    if interaction.type != discord.InteractionType.application_command:
        return
    asyncio.ensure_future(send_command_log(interaction))


bot.run(TOKEN)
