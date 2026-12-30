# The pipeline, installed with Ansible

Put a DVD or Blu-ray in the drive and walk away. It ends up in Plex as a properly named file:

1. **Rip.** The disc is detected, scanned with MakeMKV, the main feature is picked (or every episode of a TV
   disc), ripped without burned-in subtitles, and the disc is ejected.
2. **Encode.** HandBrake turns the rip into an MP4 with the "4K Butter" preset: H.265 10-bit, upscaled to
   3840x2160, HDR kept, the English surround track copied untouched plus an AAC stereo track.
3. **File.** The MP4 is named for Plex (`Movies/Title (Year).mp4`, `TV Shows/Show/Season 01/Show - S01E01.mp4`)
   and copied into the library. If an older copy of the same film is there in lower quality (even under
   another name like `XMEN.m4v` vs `X-Men.mp4`), the new one replaces it.
4. **Plex.** Plex rescans right away, the new file takes over the old copy's entry (watched status
   included), and the "unavailable" entry for the old file is cleaned up.

## What you need

- **Debian 13** (trixie) on the machine with the disc drive.
- **Intel 11th gen (2020) or newer** for fast hardware encoding (QuickSync). On older Intel, or no Intel GPU,
  it still works, but encodes on the CPU: much slower, and it then keeps the source resolution instead of
  upscaling to 4K.
- **Plex Media Server** on the same machine (optional: without it, files still land in the library folder).
- A **MakeMKV key** for Blu-rays after the 30-day trial: buy one, or use the free beta key posted on the
  MakeMKV forum. DVDs work without one.

## Install

On the Debian machine, as your normal user:

```bash
sudo apt install ansible git
git clone https://github.com/kz6fittycent/ripeline.git && cd ripeline/ansible
cp inventory.example.ini inventory.ini        # put your login name in it
ansible-playbook -i inventory.ini site.yml -K
```

`-K` asks for your sudo password. The end of the run prints which encoder it picked and whether Plex was
found. Run it again at any time: it only changes what is out of date.

Then, once:

1. **Plex:** make a Movies library pointing at `/srv/media/Movies` and a TV Shows library pointing at
   `/srv/media/TV Shows`. Do *not* add `/srv/media` itself or `/srv/media/Replaced`.
2. **MakeMKV:** log out and back in, open MakeMKV, Help > Register, and enter the key.
3. Insert a disc.

## Day to day

Nothing to do. A disc takes roughly 20-30 minutes to rip and about an hour to encode (QuickSync). You can put
the next disc in while the last one is encoding: encodes queue up.

When it can't be sure about a name, it holds the disc instead of guessing: some discs only carry a code like
`LOGICAL_VOLUME_ID` or `WHG0NNW1`. Check with `rip-encode held`, then tell it what the disc is:

```bash
rip-encode held                                     # discs waiting for you, and why
rip-encode file "LOGICAL_VOLUME_ID" movie "Ocean's Twelve (2004)"
rip-encode file "FRIENDS_S1_D2" tv "Friends" 1 7     # show, season, first episode on the disc
rip-encode replace "DISC"                           # replace the library copy even if it isn't worse
rip-encode status                                   # what is encoded / failed
rip-auto plan                                       # what it would rip from the disc in the drive
rip-auto pause | rip-auto resume                    # stop auto-ripping (e.g. to use MakeMKV by hand)
```

Auto-ripping also stays out of the way while the MakeMKV app is open.

## Optional: Telegram

Not set up by default. To get a message at each step and control it from your phone:

1. In Telegram, message @BotFather, send `/newbot`, and keep the token. Use a bot
   that nothing else reads: Telegram gives a bot's messages to one program only.
2. Send your new bot any message, then get your chat id from
   `https://api.telegram.org/bot<TOKEN>/getUpdates` (`"chat":{"id":...}`).
3. Create `~/.config/rip-encode/telegram.env` (chmod 600):
   ```
   TELEGRAM_TOKEN=123456:ABC...
   TELEGRAM_CHAT=123456789
   ```
4. `systemctl --user restart rip-bot`

The bot answers only that chat: `/status` (what's ripping or encoding, with ETA),
`/held`, `/name [DISC] Title (Year)`, `/tv [DISC] Show SEASON [FIRST]`, `/replace DISC`,
`/cancel [DISC]` (stop the running encode; it stays skipped until `/retry`),
`/retry` (encode failed or cancelled rips again, same as `rip-encode retry`).

## Settings

Change these in `inventory.ini` (e.g. `rip_upscale_4k=false`) or `roles/rip_pipeline/defaults/main.yml`,
then run the playbook again:

| Setting | Default | |
|---|---|---|
| `rip_library` | `/srv/media` | library root (outside your home folder so Plex can read it) |
| `rip_movies_dir`, `rip_tv_dir` | `<library>/Movies`, `<library>/TV Shows` | |
| `rip_upscale_4k` | `true` | upscale everything to 4K |
| `rip_quality` | `20` | lower = better and bigger |
| `rip_encoder` | auto | force one, e.g. `qsv_h265_10bit` or `x265_10bit` |
| `rip_keep_days` | `7` | raw rips are deleted this long after encoding, if SHARE has the film. Local encodes are deleted as soon as SHARE's copy is identical |
| `rip_plex_sync` | `true` | rescan Plex after each film |

## Where things are

- Raw rips: `~/Videos/RIPS`; encodes: `~/Videos/Encoded` (both cleaned up automatically).
- Replaced copies: `/srv/media/Replaced/<date>/`, deleted after 14 days.
- Logs: `journalctl --user -u rip-auto -u rip-encode`, and per-encode logs in `~/.local/state/rip-encode/logs/`.
- A shutdown or power cut is fine: an interrupted rip is thrown away and redone if the disc is still in, and
  an interrupted encode or copy starts over.
