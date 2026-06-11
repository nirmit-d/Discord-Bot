// ─────────────────────────────────────────────────────────────
//  Lyra Music Bot 2  ·  bot2-5.js  ·  node bot2-5.js to start
//  Stays in voice but can be moved with /join and /leave.
//  Spotify + YouTube supported.
//  Env vars: TOKEN (or DISCORD_TOKEN), CLIENT_ID (or DISCORD_CLIENT_ID)
//  Auto-installs dependencies on first run — no npm install needed!
// ─────────────────────────────────────────────────────────────
"use strict";

const path = require("path");
const fs   = require("fs");

// ── Auto-install missing packages ────────────────────────────
(function autoInstall() {
  const needed = ["discord.js", "@discordjs/rest", "discord-api-types", "riffy"];
  const missing = needed.filter(pkg => {
    try { require.resolve(pkg); return false; } catch { return true; }
  });
  if (missing.length === 0) return;
  console.log(`[INSTALL] Missing packages: ${missing.join(", ")}`);
  console.log("[INSTALL] Running npm install — this may take a minute...");
  try {
    require("child_process").execSync(
      `npm install --prefix "${__dirname}" ${missing.join(" ")}`,
      { stdio: "inherit", cwd: __dirname }
    );
    console.log("[INSTALL] Done. Continuing...");
  } catch (e) {
    console.error("[INSTALL] npm install failed:", e.message);
    process.exit(1);
  }
})();
const envPath = path.join(__dirname, ".env");
console.log(`[ENV] Looking for .env at: ${envPath}`);
if (fs.existsSync(envPath)) {
  const lines = fs.readFileSync(envPath, "utf8").split("\n");
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const idx = trimmed.indexOf("=");
    if (idx === -1) continue;
    const key = trimmed.slice(0, idx).trim();
    const val = trimmed.slice(idx + 1).trim().replace(/^["']|["']$/g, "");
    if (key && !process.env[key]) process.env[key] = val;
  }
  console.log("[ENV] .env file loaded.");
} else {
  console.warn("[ENV] WARNING: .env file not found at " + envPath);
}

// ── Imports ───────────────────────────────────────────────────
const {
  Client, GatewayIntentBits, Events, EmbedBuilder,
  ActionRowBuilder, ButtonBuilder, ButtonStyle, ActivityType,
} = require("discord.js");
const { REST }   = require("@discordjs/rest");
const { Routes } = require("discord-api-types/v10");
const { Riffy }  = require("riffy");

// ── Config ────────────────────────────────────────────────────
const TOKEN     = process.env.TOKEN     || process.env.DISCORD_TOKEN     || "";
const CLIENT_ID = process.env.CLIENT_ID || process.env.DISCORD_CLIENT_ID || "";
const COLOR     = parseInt((process.env.EMBED_COLOR || "#00B4D8").replace("#", ""), 16);

if (!TOKEN)     { console.error("[ERROR] TOKEN is missing. Add TOKEN or DISCORD_TOKEN to your .env file.");     process.exit(1); }
if (!CLIENT_ID) { console.error("[ERROR] CLIENT_ID is missing. Add CLIENT_ID or DISCORD_CLIENT_ID to your .env file."); process.exit(1); }

// ── Lavalink nodes ────────────────────────────────────────────

let NODES = [
  {
    name: "AjieBlogs Cluster", 
    host: "lava-v4.ajieblogs.eu.org", 
    port: 80, 
    password: "https://dsc.gg/ajidevserver", 
    secure: false 
  },
  {
  host: "n2.nexcloud.in",
  port: 2026,
  password: "nexcloud",
  secure: false
  },
  { 
    name: "Lavalink Jirayu", 
    host: "lavalink.jirayu.net", 
    port: 13592, 
    password: "youshallnotpass", 
    secure: false 
  },
  {
  host: "n3.nexcloud.in",
  port: 2026,
  password: "nexcloud",
  secure: false
  }
];
if (process.env.LAVALINK_NODES) { try { NODES = JSON.parse(process.env.LAVALINK_NODES); } catch {} }



// ── Discord client ────────────────────────────────────────────
const client = new Client({
  intents: [
    GatewayIntentBits.Guilds,
    GatewayIntentBits.GuildVoiceStates,
    GatewayIntentBits.GuildMessages,
    GatewayIntentBits.MessageContent,
  ],
});

// ── Riffy ────────────────────────────────────────────────────
const riffy = new Riffy(client, NODES, {
  send: (payload) => {
    const guild = client.guilds.cache.get(payload.d.guild_id);
    if (guild) guild.shard.send(payload);
  },
  defaultSearchPlatform: "ytsearch",
  restVersion: "v4",
  autoResume: false,
});

// ── Slash commands ────────────────────────────────────────────
const commands = [
  { name: "play",    description: "Play from YouTube, Spotify or SoundCloud",
    options: [{ name: "query", type: 3, description: "Song name, YouTube/Spotify/SoundCloud URL", required: true }] },
  { name: "skip",    description: "Skip the current track" },
  { name: "stop",    description: "Stop music and clear the queue (stays in voice)" },
  { name: "pause",   description: "Pause playback" },
  { name: "resume",  description: "Resume playback" },
  { name: "queue",   description: "Show the queue",
    options: [{ name: "page", type: 4, description: "Page number", required: false }] },
  { name: "np",      description: "Show the now-playing track" },
  { name: "volume",  description: "Set volume (0–100)",
    options: [{ name: "level", type: 4, description: "Volume level", required: true, min_value: 0, max_value: 100 }] },
  { name: "shuffle", description: "Shuffle the queue" },
  { name: "loop",    description: "Set loop mode",
    options: [{ name: "mode", type: 3, description: "Loop mode", required: false,
      choices: [{ name: "Track", value: "track" }, { name: "Queue", value: "queue" }, { name: "Off", value: "off" }] }] },
  { name: "seek",    description: "Seek to a position (seconds)",
    options: [{ name: "seconds", type: 4, description: "Position in seconds", required: true, min_value: 0 }] },
  { name: "remove",  description: "Remove a track from the queue",
    options: [{ name: "position", type: 4, description: "Queue position (1-based)", required: true, min_value: 1 }] },
  { name: "join",    description: "Move bot to your current voice channel" },
  { name: "leave",   description: "Disconnect bot from voice channel" },
  { name: "filters", description: "Apply audio filter preset",
    options: [{ name: "preset", type: 3, description: "Filter preset", required: true,
      choices: [
        { name: "🔊 Bass Boost",  value: "bassboost"  },
        { name: "⚡ Nightcore",   value: "nightcore"  },
        { name: "🌊 Vaporwave",   value: "vaporwave"  },
        { name: "🎧 8D Audio",    value: "8d"         },
        { name: "🐌 Slowed",      value: "slowed"     },
        { name: "❌ Off (reset)", value: "off"        },
      ] }] },
  { name: "playlist", description: "Manage personal playlists",
    options: [
      { name: "save",   type: 1, description: "Save current queue as a playlist",
        options: [{ name: "name", type: 3, description: "Playlist name", required: true }] },
      { name: "load",   type: 1, description: "Load a saved playlist into the queue",
        options: [{ name: "name", type: 3, description: "Playlist name", required: true }] },
      { name: "list",   type: 1, description: "Show all your saved playlists" },
      { name: "delete", type: 1, description: "Delete a saved playlist",
        options: [{ name: "name", type: 3, description: "Playlist name", required: true }] },
    ] },
  { name: "ping",    description: "Check bot latency" },
  { name: "help",    description: "Show all commands" },
];

async function registerCommands() {
  const rest = new REST({ version: "10" }).setToken(TOKEN);
  try {
    await rest.put(Routes.applicationCommands(CLIENT_ID), { body: commands });
    console.log("[COMMANDS] Registered globally.");
  } catch (e) { console.error("[COMMANDS] Failed:", e.message); }
}

// ── Playlist storage ──────────────────────────────────────────
const PLAYLISTS_FILE = path.join(__dirname, "playlists.json");

function loadPlaylists() {
  try { return JSON.parse(fs.readFileSync(PLAYLISTS_FILE, "utf8")); } catch { return {}; }
}

function savePlaylists(data) {
  fs.writeFileSync(PLAYLISTS_FILE, JSON.stringify(data, null, 2));
}

// ── Helpers ───────────────────────────────────────────────────
function fmt(ms) {
  if (!ms) return "?:??";
  const s = Math.floor(ms / 1000), m = Math.floor(s / 60), h = Math.floor(m / 60);
  return h ? `${h}:${String(m%60).padStart(2,"0")}:${String(s%60).padStart(2,"0")}` : `${m}:${String(s%60).padStart(2,"0")}`;
}

function progressBar(pos, dur, len = 18) {
  if (!dur) return "▬".repeat(len);
  const f = Math.round(Math.min(pos/dur,1)*len);
  return "▓".repeat(f) + "░".repeat(len-f);
}

function trackEmbed(track, player, title = "▶️ Now Playing") {
  const i = track.info;
  const source = i.uri?.includes("spotify") ? "Spotify → YouTube" : i.uri?.includes("soundcloud") ? "SoundCloud" : "YouTube";
  const embed = new EmbedBuilder().setColor(COLOR).setTitle(title)
    .setDescription(`**[${i.title}](${i.uri})**\nby **${i.author || "Unknown"}**`)
    .addFields(
      { name: "Duration",     value: fmt(i.length),              inline: true },
      { name: "Requested by", value: String(i.requester || "?"), inline: true },
      { name: "Source",       value: source,                     inline: true },
      { name: "Volume",       value: `${player.volume}%`,        inline: true },
      { name: "Loop",         value: player.loop === "track" ? "🔂 Track" : player.loop === "queue" ? "🔁 Queue" : "Off", inline: true },
      { name: "Queue",        value: `${player.queue.size ?? player.queue.length ?? 0} remaining`, inline: true },
    );
  if (i.artworkUrl) embed.setThumbnail(i.artworkUrl);
  if (player.position && i.length) {
    embed.addFields({ name: `${progressBar(player.position, i.length)}  ${fmt(player.position)} / ${fmt(i.length)}`, value: " " });
  }
  return embed;
}

function playerButtons(player) {
  const paused   = player.paused;
  const loopMode = player.loop || "none";
  return new ActionRowBuilder().addComponents(
    new ButtonBuilder().setCustomId("b_pause")  .setEmoji(paused ? "▶️" : "⏸️").setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId("b_skip")   .setEmoji("⏭️").setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId("b_stop")   .setEmoji("⏹️").setStyle(ButtonStyle.Danger),
    new ButtonBuilder().setCustomId("b_shuffle").setEmoji("🔀").setStyle(ButtonStyle.Secondary),
    new ButtonBuilder().setCustomId("b_loop")   .setEmoji("🔁")
      .setLabel(loopMode === "track" ? "Track" : loopMode === "queue" ? "Queue" : "Off")
      .setStyle(loopMode !== "none" ? ButtonStyle.Primary : ButtonStyle.Secondary),
  );
}

const npMessages = new Map();

async function sendNowPlaying(player, track) {
  const ch = client.channels.cache.get(player.textChannel);
  if (!ch) return;
  const old = npMessages.get(player.guildId);
  if (old) old.delete().catch(() => {});
  try {
    const msg = await ch.send({ embeds: [trackEmbed(track, player)], components: [playerButtons(player)] });
    npMessages.set(player.guildId, msg);
  } catch {}
}

async function updateNowPlaying(player) {
  const msg = npMessages.get(player.guildId);
  if (!msg || !player.current) return;
  try { await msg.edit({ embeds: [trackEmbed(player.current, player)], components: [playerButtons(player)] }); } catch {}
}

// ── Riffy events ──────────────────────────────────────────────
riffy.on("nodeConnect",    (n)    => console.log(`[LAVALINK] ✅ ${n.name} connected`));
riffy.on("nodeDisconnect", (n)    => console.log(`[LAVALINK] ❌ ${n.name} disconnected`));
riffy.on("nodeError",      (n, e) => console.error(`[LAVALINK] ⚠️  ${n.name}: ${e.message}`));

riffy.on("trackStart", async (player, track) => {
  console.log(`[PLAYER] ▶ "${track.info.title}" in ${player.guildId}`);
  await sendNowPlaying(player, track);
});

riffy.on("queueEnd", async (player) => {
  const old = npMessages.get(player.guildId);
  if (old) { old.delete().catch(() => {}); npMessages.delete(player.guildId); }
  const ch = client.channels.cache.get(player.textChannel);
  if (ch) {
    const msg = await ch.send({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription("✅ Queue finished. Still in voice — use `/play` to add more or `/leave` to disconnect.")] }).catch(() => null);
    if (msg) setTimeout(() => msg.delete().catch(() => {}), 12000);
  }
});

// ── Client ready ──────────────────────────────────────────────
client.once(Events.ClientReady, async () => {
  console.log(`[BOT 2] Logged in as ${client.user.tag}`);
  riffy.init(client.user.id);
  await registerCommands();
  client.user.setActivity("🎵 /play", { type: ActivityType.Listening });
});

client.on(Events.Raw, (d) => riffy.updateVoiceState(d));

// ── Interactions ─────────────────────────────────────────────
client.on(Events.InteractionCreate, async (i) => {
  if (i.isChatInputCommand()) return handleSlash(i);
  if (i.isButton())           return handleButton(i);
});

function checkVoice(interaction) {
  const vc = interaction.member?.voice?.channel;
  if (!vc) { interaction.reply({ content: "❌ Join a voice channel first.", ephemeral: true }); return null; }
  return vc;
}

// ── Filter presets ────────────────────────────────────────────
const FILTERS = {
  bassboost: {
    label: "🔊 Bass Boost",
    equalizer: [
      { band: 0, gain: 0.6 }, { band: 1, gain: 0.7 }, { band: 2, gain: 0.8 },
      { band: 3, gain: 0.55 }, { band: 4, gain: 0.25 }, { band: 5, gain: 0 },
      { band: 6, gain: -0.25 }, { band: 7, gain: -0.45 }, { band: 8, gain: -0.55 },
      { band: 9, gain: -0.7 }, { band: 10, gain: -0.3 }, { band: 11, gain: -0.25 },
      { band: 12, gain: 0 }, { band: 13, gain: 0 }, { band: 14, gain: 0 },
    ],
  },
  nightcore: { label: "⚡ Nightcore", timescale: { speed: 1.3, pitch: 1.3, rate: 1.0 } },
  vaporwave: { label: "🌊 Vaporwave", timescale: { speed: 0.85, pitch: 0.85, rate: 1.0 }, equalizer: [{ band: 1, gain: 0.3 }, { band: 0, gain: 0.3 }] },
  "8d":      { label: "🎧 8D Audio",  rotation: { rotationHz: 0.2 } },
  slowed:    { label: "🐌 Slowed",    timescale: { speed: 0.8, pitch: 0.9, rate: 1.0 }, tremolo: { frequency: 4.0, depth: 0.3 } },
};

async function applyFilter(player, preset) {
  try {
    if (preset === "off") {
      if (player.filters?.clearFilters) { player.filters.clearFilters(); }
      else if (player.setFilters)        { player.setFilters({}); }
      else                               { player.filters = {}; }
      return;
    }
    const f = FILTERS[preset];
    if (!f) return;
    if (f.equalizer  && player.filters?.setEqualizer)  player.filters.setEqualizer(f.equalizer);
    if (f.timescale  && player.filters?.setTimescale)  player.filters.setTimescale(f.timescale);
    if (f.rotation   && player.filters?.setRotation)   player.filters.setRotation(f.rotation);
    if (f.tremolo    && player.filters?.setTremolo)    player.filters.setTremolo(f.tremolo);
  } catch (e) { console.error("[FILTER]", e.message); }
}

// ── Slash handler ─────────────────────────────────────────────
async function handleSlash(interaction) {
  const { commandName: cmd } = interaction;

  if (cmd === "ping") {
    return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`🏓 Pong! **${client.ws.ping}ms**`)] });
  }

  if (cmd === "help") {
    return interaction.reply({ ephemeral: true, embeds: [new EmbedBuilder().setColor(COLOR).setTitle("🎵 Lyra Music Bot 2")
      .setDescription([
        "**🎵 Playback**",
        "`/play <name or URL>` — YouTube, Spotify, SoundCloud or direct URL",
        "`/pause` · `/resume` · `/skip` · `/stop`",
        "`/seek <seconds>` · `/volume 0-100`",
        "",
        "**📋 Queue**",
        "`/queue [page]` · `/shuffle` · `/loop [track|queue|off]` · `/remove <pos>`",
        "`/np` — Now playing panel with buttons",
        "",
        "**💾 Playlists**",
        "`/playlist save <name>` · `/playlist load <name>`",
        "`/playlist list` · `/playlist delete <name>`",
        "",
        "**🔊 Voice**",
        "`/join` — Move bot to your voice channel",
        "`/leave` — Disconnect bot from voice",
        "",
        "ℹ️ Bot stays in voice after queue ends. Use `/leave` to disconnect.",
      ].join("\n"))] });
  }

  // ── /playlist ─────────────────────────────────────────────
  if (cmd === "playlist") {
    const sub      = interaction.options.getSubcommand();
    const userId   = interaction.user.id;
    const userName = interaction.user.username;
    const allData  = loadPlaylists();
    const userData = allData[userId] || {};

    if (sub === "save") {
      const player = riffy.players.get(interaction.guildId);
      if (!player?.current) return interaction.reply({ content: "❌ Nothing is playing to save.", ephemeral: true });
      const name   = interaction.options.getString("name").toLowerCase().trim();
      const tracks = [player.current, ...(player.queue.toArray ? player.queue.toArray() : [...player.queue])];
      userData[name] = tracks.map(t => ({
        title: t.info.title, uri: t.info.uri, author: t.info.author,
        length: t.info.length, artworkUrl: t.info.artworkUrl || null,
      }));
      allData[userId] = userData;
      savePlaylists(allData);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR)
        .setDescription(`💾 Saved **${tracks.length}** tracks as playlist **"${name}"**.`)] });
    }

    if (sub === "list") {
      const names = Object.keys(userData);
      if (!names.length) return interaction.reply({ content: "❌ You have no saved playlists yet. Use `/playlist save <name>` to create one.", ephemeral: true });
      const lines = names.map(n => `• **${n}** — ${userData[n].length} tracks`).join("\n");
      return interaction.reply({ ephemeral: true, embeds: [new EmbedBuilder().setColor(COLOR)
        .setTitle(`📂 ${userName}'s Playlists`).setDescription(lines)] });
    }

    if (sub === "delete") {
      const name = interaction.options.getString("name").toLowerCase().trim();
      if (!userData[name]) return interaction.reply({ content: `❌ No playlist named **"${name}"** found.`, ephemeral: true });
      delete userData[name];
      allData[userId] = userData;
      savePlaylists(allData);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR)
        .setDescription(`🗑️ Deleted playlist **"${name}"**.`)] });
    }

    if (sub === "load") {
      const vc = checkVoice(interaction);
      if (!vc) return;
      const name  = interaction.options.getString("name").toLowerCase().trim();
      const saved = userData[name];
      if (!saved?.length) return interaction.reply({ content: `❌ No playlist named **"${name}"** found.`, ephemeral: true });
      await interaction.deferReply();
      let player;
      try {
        player = riffy.createConnection({
          guildId: interaction.guildId, voiceChannel: vc.id,
          textChannel: interaction.channelId, deaf: true, defaultVolume: 50,
        });
      } catch (e) { return interaction.editReply({ content: `❌ Voice error: ${e.message}` }); }
      let added = 0, failed = 0;
      for (const entry of saved) {
        try {
          const result = await riffy.resolve({ query: entry.uri || entry.title, requester: interaction.user.username });
          if (result?.tracks?.length) { const t = result.tracks[0]; t.info.requester = interaction.user.username; player.queue.add(t); added++; }
          else { failed++; }
        } catch { failed++; }
      }
      if (!player.playing && !player.paused && (player.queue.size ?? player.queue.length ?? 0) > 0) player.play();
      const desc = [`✅ Loaded **${added}** tracks from playlist **"${name}"** into the queue.`];
      if (failed) desc.push(`⚠️ ${failed} track(s) could not be resolved and were skipped.`);
      return interaction.editReply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(desc.join("\n"))] });
    }
  }

  // ── /join ─────────────────────────────────────────────────
  if (cmd === "join") {
    const vc = checkVoice(interaction);
    if (!vc) return;
    const existing = riffy.players.get(interaction.guildId);
    if (existing?.voiceChannel === vc.id) {
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`✅ Already in **${vc.name}**.`)] });
    }
    if (existing) {
      const wasPlaying = existing.playing;
      const queue      = existing.queue.toArray ? existing.queue.toArray() : [...existing.queue];
      const current    = existing.current;
      npMessages.delete(interaction.guildId);
      try { existing.destroy(); } catch {}
      await new Promise(r => setTimeout(r, 500));
      const player = riffy.createConnection({
        guildId: interaction.guildId, voiceChannel: vc.id,
        textChannel: interaction.channelId, deaf: true, defaultVolume: existing.volume ?? 50,
      });
      if (current) { current.info.requester = current.info.requester || "?"; player.queue.add(current); }
      for (const t of queue) player.queue.add(t);
      if (player.queue.size || player.queue.length) player.play();
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR)
        .setDescription(`✅ Moved to **${vc.name}**${wasPlaying ? " and resumed queue." : "."}`)] });
    }
    riffy.createConnection({
      guildId: interaction.guildId, voiceChannel: vc.id,
      textChannel: interaction.channelId, deaf: true, defaultVolume: 50,
    });
    return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`✅ Joined **${vc.name}**. Use \`/play\` to start music.`)] });
  }

  // ── /leave ────────────────────────────────────────────────
  if (cmd === "leave") {
    const player = riffy.players.get(interaction.guildId);
    if (!player) return interaction.reply({ content: "❌ Not in a voice channel.", ephemeral: true });
    npMessages.delete(interaction.guildId);
    try { player.destroy(); } catch {}
    return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription("👋 Disconnected from voice.")] });
  }

  // ── /play ─────────────────────────────────────────────────
  if (cmd === "play") {
    const vc = checkVoice(interaction);
    if (!vc) return;
    await interaction.deferReply();
    const query = interaction.options.getString("query");
    let player;
    try {
      player = riffy.createConnection({
        guildId: interaction.guildId, voiceChannel: vc.id,
        textChannel: interaction.channelId, deaf: true, defaultVolume: 50,
      });
    } catch (e) { return interaction.editReply({ content: `❌ Voice error: ${e.message}` }); }
    let result;
    try { result = await riffy.resolve({ query, requester: interaction.user.username }); }
    catch (e) { return interaction.editReply({ content: `❌ Could not resolve: ${e.message}` }); }
    if (!result?.tracks?.length) return interaction.editReply({ content: "❌ No results found." });
    if (result.loadType === "playlist") {
      for (const t of result.tracks) { t.info.requester = interaction.user.username; player.queue.add(t); }
      await interaction.editReply({ embeds: [new EmbedBuilder().setColor(COLOR)
        .setDescription(`📚 Added playlist **${result.playlistInfo?.name || "Playlist"}** — ${result.tracks.length} tracks`)] });
    } else {
      const track = result.tracks[0];
      track.info.requester = interaction.user.username;
      player.queue.add(track);
      const queued = player.queue.size ?? player.queue.length ?? 0;
      if (player.playing) {
        await interaction.editReply({ embeds: [new EmbedBuilder().setColor(COLOR)
          .setDescription(`✅ Added to queue (pos ${queued}): **${track.info.title}**`).setThumbnail(track.info.artworkUrl)] });
      } else {
        await interaction.editReply({ embeds: [new EmbedBuilder().setColor(COLOR)
          .setDescription(`🎵 Now playing: **${track.info.title}**`)] });
      }
    }
    if (!player.playing && !player.paused) player.play();
    return;
  }

  // ── Commands needing active player ────────────────────────
  const player = riffy.players.get(interaction.guildId);

  if (cmd === "np") {
    if (!player?.current) return interaction.reply({ content: "❌ Nothing is playing.", ephemeral: true });
    return interaction.reply({ embeds: [trackEmbed(player.current, player)], components: [playerButtons(player)] });
  }

  if (cmd === "queue") {
    if (!player) return interaction.reply({ content: "❌ Nothing is playing.", ephemeral: true });
    const page = (interaction.options.getInteger("page") || 1) - 1;
    const arr  = player.queue.toArray ? player.queue.toArray() : [...player.queue];
    const pp   = 10, pages = Math.max(1, Math.ceil(arr.length / pp));
    const rows = arr.slice(page*pp, (page+1)*pp).map((t,i) => `**${page*pp+i+1}.** ${t.info.title} — ${fmt(t.info.length)}`);
    return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR)
      .setTitle(`📋 Queue — Page ${page+1}/${pages}`)
      .setDescription(rows.join("\n") || "Queue is empty.")
      .setFooter({ text: `${arr.length} tracks · Now: ${player.current?.info.title || "Nothing"}` })] });
  }

  if (!player) return interaction.reply({ content: "❌ Nothing is playing.", ephemeral: true });
  if (!checkVoice(interaction)) return;

  switch (cmd) {
    case "skip":
      if (!player.current) return interaction.reply({ content: "❌ Nothing to skip.", ephemeral: true });
      const skipped = player.current.info.title;
      player.stop();
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`⏭️ Skipped **${skipped}**`)] });

    case "stop":
      if (player.queue.clear) player.queue.clear(); else player.queue.length = 0;
      player.stop(); npMessages.delete(interaction.guildId);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription("⏹️ Stopped & cleared queue. Still in voice — use `/play` to resume.")] });

    case "pause":
      player.pause(!player.paused); await updateNowPlaying(player);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(player.paused ? "⏸️ Paused." : "▶️ Resumed.")] });

    case "resume":
      if (!player.paused) return interaction.reply({ content: "▶️ Already playing.", ephemeral: true });
      player.pause(false); await updateNowPlaying(player);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription("▶️ Resumed.")] });

    case "volume":
      const vol = interaction.options.getInteger("level");
      player.setVolume(vol); await updateNowPlaying(player);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`🔊 Volume: **${vol}%**`)] });

    case "shuffle":
      if (player.queue.shuffle) { player.queue.shuffle(); }
      else {
        const a = [...player.queue]; for (let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]];}
        if (player.queue.clear) player.queue.clear(); else player.queue.length = 0;
        for (const t of a) player.queue.add(t);
      }
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription("🔀 Queue shuffled.")] });

    case "loop":
      const lmode = interaction.options.getString("mode");
      if (lmode) { player.setLoop(lmode === "off" ? "none" : lmode); }
      else { const cur = player.loop||"none"; player.setLoop(cur==="none"?"track":cur==="track"?"queue":"none"); }
      await updateNowPlaying(player);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR)
        .setDescription(`Loop: **${{none:"Off",track:"🔂 Track",queue:"🔁 Queue"}[player.loop]||"Off"}**`)] });

    case "seek":
      player.seek(interaction.options.getInteger("seconds") * 1000);
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`⏩ Seeked to **${fmt(interaction.options.getInteger("seconds")*1000)}**`)] });

    case "remove":
      const pos = interaction.options.getInteger("position") - 1;
      const qa  = player.queue.toArray ? player.queue.toArray() : [...player.queue];
      if (pos < 0 || pos >= qa.length) return interaction.reply({ content: `❌ Invalid. Queue has ${qa.length} tracks.`, ephemeral: true });
      const rem = qa.splice(pos, 1)[0];
      if (player.queue.clear) { player.queue.clear(); for (const t of qa) player.queue.add(t); }
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`🗑️ Removed **${rem.info.title}**`)] });

    case "filters":
      const preset = interaction.options.getString("preset");
      await applyFilter(player, preset);
      const flabel = preset === "off" ? "❌ Filters cleared" : `${FILTERS[preset]?.label || preset} applied`;
      return interaction.reply({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription(`🎛️ **${flabel}**`)] });
  }
}

// ── Button handler ────────────────────────────────────────────
async function handleButton(interaction) {
  const player = riffy.players.get(interaction.guildId);
  if (!player) return interaction.update({ components: [] }).catch(() => {});
  switch (interaction.customId) {
    case "b_pause":   player.pause(!player.paused); break;
    case "b_skip":    player.stop(); return interaction.update({ components: [] }).catch(() => {});
    case "b_stop":
      if (player.queue.clear) player.queue.clear();
      player.stop(); npMessages.delete(interaction.guildId);
      return interaction.update({ embeds: [new EmbedBuilder().setColor(COLOR).setDescription("⏹️ Stopped. Still in voice — use `/play` to resume or `/leave` to disconnect.")], components: [] }).catch(() => {});
    case "b_shuffle":
      if (player.queue.shuffle) { player.queue.shuffle(); }
      else { const a=[...player.queue];for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]];}if(player.queue.clear)player.queue.clear();else player.queue.length=0;for(const t of a)player.queue.add(t); }
      break;
    case "b_loop":
      const cur = player.loop||"none";
      player.setLoop(cur==="none"?"track":cur==="track"?"queue":"none");
      break;
  }
  if (player.current) {
    await interaction.update({ embeds: [trackEmbed(player.current, player)], components: [playerButtons(player)] }).catch(() => {});
  } else {
    await interaction.update({ components: [] }).catch(() => {});
  }
}

// ── Process guards ────────────────────────────────────────────
process.on("unhandledRejection", (e) => console.error("[UNHANDLED]", e));
process.on("uncaughtException",  (e) => console.error("[UNCAUGHT]",  e));

client.login(TOKEN);
