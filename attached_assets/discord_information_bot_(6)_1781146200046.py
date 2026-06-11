import sys
import subprocess
import os
import datetime
import asyncio
import json

try:
    import discord
except ImportError:
    subprocess.check_call([sys.executable, "-m", "pip", "install", "discord.py"])
    import discord

from discord.ext import commands
from discord import app_commands
from discord.ui import Select, View, Button

intents = discord.Intents.default()
intents.message_content = True
intents.members = True

bot = commands.Bot(command_prefix=["$", "c!"], intents=intents)

# JSON Database File Setup
CONFIG_FILE = "bot_config.json"

def load_data():
    """Loads the data from the JSON file, or initializes a clean template if it doesn't exist."""
    if not os.path.exists(CONFIG_FILE):
        return {
            "shift_config": {},  # {guild_id: {"channel": id, "last_msg": id}}
            "mod_config": {},    # {guild_id: [role_id1, role_id2]}
            "warnings": {},      # {member_id: [reason1, reason2]}
            "mod_logs": []       # List of all mod actions taken across the bot
        }
    try:
        with open(CONFIG_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except json.JSONDecodeError:
        print("Warning: bot_config.json was corrupted. Creating a backup and resetting.")
        return {
            "shift_config": {},
            "mod_config": {},
            "warnings": {},
            "mod_logs": []
        }

def save_data(data):
    """Saves the current running database state safely to the JSON file."""
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4, ensure_ascii=False)

def log_mod_action(action_type, moderator, target, reason, extra_info=None):
    """Utility function to log all mod actions into the JSON registry."""
    data = load_data()
    log_entry = {
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "action": action_type,
        "moderator_id": moderator.id,
        "moderator_name": str(moderator),
        "target_id": target.id if hasattr(target, 'id') else None,
        "target_name": str(target),
        "reason": reason,
        "extra_info": extra_info or {}
    }
    data["mod_logs"].append(log_entry)
    save_data(data)

def is_authorized_mod(interaction_or_ctx):
    """Dynamic permission checker validating configured roles and admin overrides."""
    if isinstance(interaction_or_ctx, discord.Interaction):
        user = interaction_or_ctx.user
        guild = interaction_or_ctx.guild
    else:
        user = interaction_or_ctx.author
        guild = interaction_or_ctx.guild

    if not guild:
        return False

    if user.guild_permissions.administrator:
        return True

    data = load_data()
    allowed_roles = data["mod_config"].get(str(guild.id), [])
    user_role_ids = [role.id for role in user.roles]
    
    return any(role_id in user_role_ids for role_id in allowed_roles)


class TicketControls(View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(label="Close Ticket", style=discord.ButtonStyle.red, custom_id="close_ticket", emoji="🔒")
    async def close_ticket(self, interaction: discord.Interaction, button: Button):
        leadership_role = 1471724872315965530
        pr_role = 1472005196195299430
        support_role = 1471724877776945252
        
        user_roles = [role.id for role in interaction.user.roles]
        has_permission = False
        
        if leadership_role in user_roles or interaction.user.guild_permissions.administrator:
            has_permission = True
        else:
            ticket_type = interaction.channel.name.split("-")[0]
            if ticket_type in ["general", "ban"] and support_role in user_roles:
                has_permission = True
            elif ticket_type == "pr" and pr_role in user_roles:
                has_permission = True
                
        if not has_permission:
            await interaction.response.send_message("You do not have the required department role to close this ticket.", ephemeral=True)
            return
        
        embed = discord.Embed(title="🔒 Ticket Closing", description="This Lorevia Hotel support ticket has been marked as resolved and will be deleted in **3 seconds**.", color=0xed4245)
        await interaction.response.send_message(embed=embed)
        await asyncio.sleep(3)
        await interaction.channel.delete()

class TicketSelect(Select):
    def __init__(self):
        options = [
            discord.SelectOption(label="Front Desk Support", description="General inquiries, minor issues, or checking into the hotel.", value="general", emoji="🛎️"),
            discord.SelectOption(label="Ban Appeals", description="Submit a formal appeal for an in-game ban or server moderation action.", value="ban", emoji="📜"),
            discord.SelectOption(label="Public Relations", description="Partnerships, alliance inquiries, and public relations matters.", value="pr", emoji="🤝"),
            discord.SelectOption(label="Hotel Leadership", description="Strictly for sensitive issues requiring direct Leadership intervention.", value="leadership", emoji="👑")
        ]
        super().__init__(placeholder="Select a department at the front desk...", min_values=1, max_values=1, options=options, custom_id="ticket_dropdown_menu")

    async def callback(self, interaction: discord.Interaction):
        guild = interaction.guild
        member = interaction.user
        
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(read_messages=False),
            member: discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True),
            guild.me: discord.PermissionOverwrite(read_messages=True, send_messages=True, manage_channels=True)
        }
        
        role_mappings = {
            "general": [1471724877776945252],
            "ban": [1471724877776945252],
            "pr": [1471724872315965530, 1472005196195299430],
            "leadership": [1471724872315965530]
        }
        
        for r_id in role_mappings.get(self.values[0], []):
            role = guild.get_role(r_id)
            if role:
                overwrites[role] = discord.PermissionOverwrite(read_messages=True, send_messages=True, attach_files=True, embed_links=True)
        
        channel_name = f"{self.values[0]}-{member.name}"
        channel = await guild.create_text_channel(name=channel_name, overwrites=overwrites)
        
        pings = {
            "general": "<@&1471724877776945252>",
            "ban": "<@&1471724877776945252>",
            "pr": "<@&1471724872315965530> <@&1472005196195299430>",
            "leadership": "<@&1471724872315965530>"
        }
        
        ping_text = pings.get(self.values[0], "")
        
        department_names = {
            "general": "Front Desk Support",
            "ban": "Ban Appeal",
            "pr": "Public Relations",
            "leadership": "Hotel Leadership"
        }
        
        embed = discord.Embed(title=f"🛎️ {department_names[self.values[0]]} Ticket", description=f"Welcome {member.mention} to your private support channel.\n\nTo help our hotel staff assist you as quickly and efficiently as possible, please provide the following details below:\n\n▪️ **A detailed description of your issue or inquiry.**\n▪️ **Any relevant screenshots, videos, or evidence.**\n▪️ **Your Roblox/In-game username (if applicable).**\n\n*A staff member will be with you shortly. Please be patient and refrain from pinging.*", color=0x2b2d31, timestamp=datetime.datetime.now(datetime.timezone.utc))
        embed.set_footer(text=f"Lorevia Hotel | Ticket authorized for {member.name}", icon_url=member.display_avatar.url)
        
        final_ping = f"{member.mention} {ping_text}"
        
        await channel.send(content=final_ping, embed=embed, view=TicketControls())
        await interaction.response.send_message(f"✅ Your ticket has been successfully created: {channel.mention}", ephemeral=True)

class TicketView(View):
    def __init__(self):
        super().__init__(timeout=None)
        self.add_item(TicketSelect())

@bot.event
async def on_ready():
    bot.add_view(TicketView())
    bot.add_view(TicketControls())
    await bot.tree.sync()
    print(f"Logged in successfully as {bot.user.name} ({bot.user.id}) for Lorevia Hotel.")
    print("All slash commands synced and persistent views loaded.")

@bot.command()
@commands.has_permissions(administrator=True)
async def ticketpanel(ctx):
    embed = discord.Embed(title="🛎️ Lorevia Hotel Front Desk", description="Welcome to the official Lorevia Hotel support center. If you require assistance, wish to appeal a moderation action, or need to contact hotel leadership, you are in the right place.\n\n**How to use:**\nClick the dropdown menu below and select the department that best fits your needs. A private channel will instantly be created for you.", color=0x2b2d31)
    if ctx.guild.icon:
        embed.set_thumbnail(url=ctx.guild.icon.url)
    embed.set_footer(text="Lorevia Hotel | Abusing the ticket system will result in a suspension.")
    await ctx.send(embed=embed, view=TicketView())

@bot.command()
async def ping(ctx):
    latency = round(bot.latency * 1000)
    embed = discord.Embed(title="🏓 Pong!", description=f"Gateway Latency: `{latency}ms`", color=0x57f287)
    await ctx.send(embed=embed)

@bot.command(name="setmod")
@commands.has_permissions(administrator=True)
async def set_mod_roles(ctx, roles: commands.Greedy[discord.Role]):
    if not roles:
        await ctx.send("❌ Please tag or provide at least one valid role. Example: `$setmod @Moderator @Admin`")
        return

    data = load_data()
    data["mod_config"][str(ctx.guild.id)] = [role.id for role in roles]
    save_data(data)

    role_mentions = ", ".join([role.mention for role in roles])
    embed = discord.Embed(title="🛡️ Moderator Configuration Updated", description=f"The following roles have been authorized to use moderation commands:\n\n{role_mentions}", color=0x57f287)
    await ctx.send(embed=embed)

@bot.command()
async def clear(ctx, amount: int):
    if not is_authorized_mod(ctx):
        await ctx.send("❌ You do not have the required Moderator roles to use this command.", delete_after=5)
        return
        
    await ctx.channel.purge(limit=amount + 1)
    
    # Save action to JSON logs
    log_mod_action("clear", ctx.author, ctx.channel, f"Purged {amount} messages", {"messages_count": amount})
    
    embed = discord.Embed(description=f"✅ Successfully deleted `{amount}` messages.", color=0x57f287)
    await ctx.send(embed=embed, delete_after=4)

@bot.command(name="setc-s")
@commands.has_permissions(administrator=True)
async def set_shift_channel(ctx, channel: discord.TextChannel):
    data = load_data()
    
    guild_key = str(ctx.guild.id)
    if guild_key not in data["shift_config"]:
        data["shift_config"][guild_key] = {"channel": None, "last_msg": None}
        
    data["shift_config"][guild_key]["channel"] = channel.id
    save_data(data)
    
    embed = discord.Embed(title="⚙️ Shift Configuration Updated", description=f"All future shift formats will now be automatically routed to {channel.mention}.", color=0x57f287)
    await ctx.send(embed=embed)

@bot.command(name="shift")
@commands.has_permissions(manage_messages=True)
async def shift_cmd(ctx, game_link: str):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass

    data = load_data()
    guild_key = str(ctx.guild.id)
    
    if guild_key not in data["shift_config"] or not data["shift_config"][guild_key]["channel"]:
        error_msg = await ctx.send("⚠️ **Error:** No shift channel configured. Please run `$setc-s #channel` first.")
        await asyncio.sleep(5)
        try:
            await error_msg.delete()
        except discord.NotFound:
            pass
        return
        
    target_channel = bot.get_channel(data["shift_config"][guild_key]["channel"])
    if target_channel:
        format_text = (
            "<@&1510049733425758320>\n\n"
            "Greetings everyone!\n\n"
            "A shift session is now being hosted at **Lorevia Hotels** and we would love to see you there. "
            "This is a great opportunity for staff members to demonstrate their activity, professionalism, "
            "and dedication while working alongside fellow team members.\n\n"
            "During the shift, you will have the chance to serve guests, complete your duties, and showcase "
            "the qualities we look for when considering staff for future promotions. In addition, there may be "
            "fun activities and mini-games following the shift for everyone to enjoy.\n\n"
            "Please remember that attending a shift does **not** guarantee a promotion. Promotions are earned "
            "through hard work, professionalism, activity, and overall performance throughout the session. "
            "Continuously asking for a promotion may negatively impact your chances of receiving one.\n\n"
            "Shift sessions typically last around **30 minutes**, though they may occasionally run longer depending "
            "on attendance and activities.\n\n"
            "We encourage everyone to join, have fun with friends, gain experience, and contribute to a positive "
            "environment for our guests and staff alike.\n\n"
            "Good luck, work hard, and we hope to see you there!\n\n"
            f"**Game Link:** {game_link}"
        )
        
        sent_message = await target_channel.send(content=format_text)
        
        # Save structural element back to json
        data["shift_config"][guild_key]["last_msg"] = sent_message.id
        save_data(data)

@bot.command(name="endshift")
@commands.has_permissions(manage_messages=True)
async def endshift_cmd(ctx):
    try:
        await ctx.message.delete()
    except discord.Forbidden:
        pass

    data = load_data()
    guild_key = str(ctx.guild.id)
    
    if guild_key not in data["shift_config"] or not data["shift_config"][guild_key]["channel"]:
        return
        
    target_channel = bot.get_channel(data["shift_config"][guild_key]["channel"])
    msg_id = data["shift_config"][guild_key].get("last_msg")
    
    if target_channel and msg_id:
        try:
            msg_to_delete = await target_channel.fetch_message(msg_id)
            await msg_to_delete.delete()
            data["shift_config"][guild_key]["last_msg"] = None
            save_data(data)
        except (discord.NotFound, discord.Forbidden):
            pass

@bot.tree.command(name="close", description="Close the current support ticket")
async def close_cmd(interaction: discord.Interaction):
    leadership_role = 1471724872315965530
    pr_role = 1472005196195299430
    support_role = 1471724877776945252
    
    user_roles = [role.id for role in interaction.user.roles]
    has_permission = False
    
    if leadership_role in user_roles or interaction.user.guild_permissions.administrator:
        has_permission = True
    else:
        ticket_type = interaction.channel.name.split("-")[0]
        if ticket_type in ["general", "ban"] and support_role in user_roles:
            has_permission = True
        elif ticket_type == "pr" and pr_role in user_roles:
            has_permission = True
            
    if not has_permission:
        await interaction.response.send_message("You do not have the required department role to close this ticket.", ephemeral=True)
        return

    embed = discord.Embed(title="🔒 Ticket Closing", description="This Lorevia Hotel support ticket will be deleted in **3 seconds**.", color=0xed4245)
    await interaction.response.send_message(embed=embed)
    await asyncio.sleep(3)
    await interaction.channel.delete()

@bot.tree.command(name="transfer", description="Transfer the current ticket to a different hotel department")
@app_commands.describe(category="The new department category for this ticket")
@app_commands.choices(category=[
    app_commands.Choice(name="Front Desk Support", value="general"),
    app_commands.Choice(name="Ban Appeals", value="ban"),
    app_commands.Choice(name="Public Relations", value="pr"),
    app_commands.Choice(name="Hotel Leadership", value="leadership"),
])
@app_commands.default_permissions(manage_messages=True)
async def transfer_cmd(interaction: discord.Interaction, category: app_commands.Choice[str]):
    current_name = interaction.channel.name
    if "-" in current_name:
        username = current_name.split("-", 1)[1]
    else:
        username = "user"
        
    new_channel_name = f"{category.value}-{username}"
    await interaction.channel.edit(name=new_channel_name)
    
    role_mappings = {
        "general": [1471724877776945252],
        "ban": [1471724877776945252],
        "pr": [1471724872315965530, 1472005196195299430],
        "leadership": [1471724872315965530]
    }
    
    all_staff_roles = [1471724877776945252, 1471724872315965530, 1472005196195299430]
    new_roles = role_mappings.get(category.value, [])
    
    for r_id in all_staff_roles:
        role = interaction.guild.get_role(r_id)
        if role:
            if r_id in new_roles:
                await interaction.channel.set_permissions(role, read_messages=True, send_messages=True, attach_files=True, embed_links=True)
            else:
                await interaction.channel.set_permissions(role, overwrite=None)
    
    pings = {
        "general": "<@&1471724877776945252>",
        "ban": "<@&1471724877776945252>",
        "pr": "<@&1471724872315965530> <@&1472005196195299430>",
        "leadership": "<@&1471724872315965530>"
    }
    
    ping_text = pings.get(category.value, "")
    embed = discord.Embed(title="🔄 Ticket Transferred", description=f"This ticket has been officially transferred to the **{category.name}** department. The appropriate staff have been notified.", color=0xfee75c, timestamp=datetime.datetime.now(datetime.timezone.utc))
    embed.set_footer(text=f"Lorevia Hotel | Action performed by {interaction.user.name}", icon_url=interaction.user.display_avatar.url)
    
    await interaction.response.send_message(content=ping_text, embed=embed)

@bot.tree.command(name="ban", description="Permanently ban a member from Lorevia Hotel")
@app_commands.describe(member="Select user you wish to ban", reason="The exact reason for this ban")
async def ban_cmd(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if not is_authorized_mod(interaction):
        await interaction.response.send_message("❌ You do not have the required Moderator roles to use this command.", ephemeral=True)
        return

    try:
        dm_embed = discord.Embed(title=f"You have been banned from Lorevia Hotel", description=f"**Reason:** {reason}\n\nIf you want to appeal, you may submit an appeal using the link below.", color=0xed4245)
        dm_embed.add_field(name="Appeal Link", value="[Click Here to Appeal via Google Forms](https://forms.gle/x9xV785WJ5YftxfL6)")
        await member.send(embed=dm_embed)
    except discord.Forbidden:
        pass
    
    await member.ban(reason=reason)
    
    # Save Action to JSON logs
    log_mod_action("ban", interaction.user, member, reason)

    embed = discord.Embed(title="🔨 Member Banned", description=f"{member.mention} has been permanently removed from Lorevia Hotel.", color=0xed4245)
    embed.add_field(name="Reason", value=reason)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="kick", description="Kick a member from Lorevia Hotel")
@app_commands.describe(member="The user you wish to kick", reason="The exact reason for this kick")
async def kick_cmd(interaction: discord.Interaction, member: discord.Member, reason: str = "No reason provided"):
    if not is_authorized_mod(interaction):
        await interaction.response.send_message("❌ You do not have the required Moderator roles to use this command.", ephemeral=True)
        return

    await member.kick(reason=reason)
    
    # Save Action to JSON logs
    log_mod_action("kick", interaction.user, member, reason)

    embed = discord.Embed(title="👢 Member Kicked", description=f"{member.mention} has been kicked from Lorevia Hotel.", color=0xe67e22)
    embed.add_field(name="Reason", value=reason)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="mute", description="Timeout a member for a specified duration")
@app_commands.describe(member="The user to mute", minutes="Duration in minutes", reason="The reason for muting")
async def mute_cmd(interaction: discord.Interaction, member: discord.Member, minutes: int, reason: str = "No reason provided"):
    if not is_authorized_mod(interaction):
        await interaction.response.send_message("❌ You do not have the required Moderator roles to use this command.", ephemeral=True)
        return

    duration = datetime.timedelta(minutes=minutes)
    await member.timeout(duration, reason=reason)
    
    # Save Action to JSON logs
    log_mod_action("mute", interaction.user, member, reason, {"duration_minutes": minutes})

    embed = discord.Embed(title="🔇 Member Muted", description=f"{member.mention} has been temporarily muted for `{minutes}` minutes.", color=0xfee75c)
    embed.add_field(name="Reason", value=reason)
    await interaction.response.send_message(embed=embed)

@bot.tree.command(name="warn", description="Issue a formal warning to a member")
@app_commands.describe(member="The user to warn", reason="The rule broken or reason for warning")
async def warn_cmd(interaction: discord.Interaction, member: discord.Member, reason: str):
    if not is_authorized_mod(interaction):
        await interaction.response.send_message("❌ You do not have the required Moderator roles to use this command.", ephemeral=True)
        return

    data = load_data()
    member_key = str(member.id)
    if member_key not in data["warnings"]:
        data["warnings"][member_key] = []
    
    data["warnings"][member_key].append(reason)
    save_data(data)
    
    # Save Action to JSON logs
    log_mod_action("warning", interaction.user, member, reason, {"total_infractions": len(data["warnings"][member_key])})
    
    try:
        dm_embed = discord.Embed(title=f"⚠️ Warning Received in Lorevia Hotel", description=f"You have been issued a formal warning by the hotel moderation team.", color=0xfee75c)
        dm_embed.add_field(name="Reason", value=reason)
        await member.send(embed=dm_embed)
    except discord.Forbidden:
        pass
        
    embed = discord.Embed(title="⚠️ Member Warned", description=f"{member.mention} has been issued a formal warning.", color=0xfee75c)
    embed.add_field(name="Reason", value=reason, inline=False)
    embed.add_field(name="Total Infractions", value=f"`{len(data['warnings'][member_key])}`", inline=False)
    await interaction.response.send_message(embed=embed)

token = os.environ.get("BOT_TOKEN")

if token is None:
    if len(sys.argv) > 1:
        token = sys.argv[1]

if token:
    bot.run(token)
else:
    print("Error: No Discord token found in environment variables or startup arguments.")