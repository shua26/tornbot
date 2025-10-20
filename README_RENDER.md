# WLB Giveaway Bot — Render (Background Worker)

This repo runs a Discord giveaway bot as a **Background Worker** on Render.

## Files
- `wlb_giveaway_bot_slash_prizes.py` — the bot (slash commands + prize list on embed)
- `requirements.txt` — Python deps
- `render.yaml` — Render blueprint (one worker)

## One-time steps
1. Create a **GitHub** repo and add these three files + the bot file:
   - `wlb_giveaway_bot_slash_prizes.py`
   - `requirements.txt`
   - `render.yaml`
2. In Discord Dev Portal, make sure your bot has the **applications.commands** scope and is invited to your server.
3. On **Render**:
   - **New +** → **Blueprint** → point to your GitHub repo (with `render.yaml`).
   - Render will propose a **Worker** named `wlb-giveaway-bot`.
   - Set the environment variables:
     - `DISCORD_TOKEN` = your bot token (**secret**)
     - `GIVEAWAYS_CHANNEL` = `giveaways` (or your channel name)
     - `GUILD_ID` = your server ID (optional; speeds up slash command availability)
   - Deploy.
4. The worker runs `python wlb_giveaway_bot_slash_prizes.py` continuously.

## Commands (run these in your giveaways channel)
- `/prizes add "Ghost Costume, 5m cash, 5x Xanax"`
- `/prizes show` (ephemeral) or `/prizes show public:true` (posts in-channel)
- `/start 30` → open entries for 30 minutes; bot later announces random **winner** + random **prize**

## Notes
- Only one process should run per bot token (don’t run locally and on Render at the same time).
- Make sure the bot has permissions in the giveaways channel: **Send**, **Add Reactions**, **Read Message History**, **Embed Links**.
