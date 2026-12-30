# RipeLine roadmap

**Put in a disc, get a movie in Plex.**

How RipeLine gets from a set of scripts to an app anyone can install as a snap. Nothing below is built yet unless
it says so or is ticked. The scripts in [`ansible/`](ansible/) keep working while this happens.

## Who it's for

People with a shelf of DVDs and Blu-rays and a Linux machine, including people who have just come over from
Windows. They should never need a terminal, a config file, Telegram or an AI assistant.

## Principles

- **Normal discs need no input.** Insert, rip, encode, file, eject.
- **When unsure, ask. Never guess.** An odd disc waits for a person instead of being filed wrongly.
- **One engine.** The GUI, command line, Telegram bot and MCP server all call the same code, so anything an AI
  assistant can do, a person can do by clicking.
- **The code does the checking.** Lengths, sizes and hashes are verified by RipeLine, whoever asked for the change.
- **Changes can be undone.** Replaced library files are kept for a while before they are deleted.
- **AI and sharing are optional.** Both are off until the user turns them on. Film names are looked up online by default,
  which sends only the main film's size and the words in the disc's name, and can be turned off.

## Where we are

Working today, installed with Ansible: disc detection, title selection, MakeMKV rip, HandBrake encode, naming,
copy to the library, Plex sync, Telegram bot.

Known gaps:

- Films split over two discs are treated as two films.
- Discs with several bonus features can be mistaken for TV discs.
- A failed rip leaves an empty folder, so the next try gets a `_2` name.
- Read errors are only explained in the raw log.
- The logic lives in four separate `rip-*` scripts, with some of it duplicated.

## Build order

### 0. MakeMKV proof of concept

Done first because the snap design depends on it. See [Snap](#snap).

- [x] Copy of the MakeMKV snap (1.18.3) with a content slot
- [x] Tiny strict test snap that rips a DVD title through that slot
- [x] Same test with MakeMKV 2.1.0
- [x] Same test with a Blu-ray (2026-12-30: same title, size and length as a normal rip)

**Done when** a strictly confined snap rips a disc using MakeMKV from the other snap.

### 1. Shared library

- [ ] Move scanning, title selection, naming, filing, Plex and state out of the scripts into one Python package
- [ ] Keep the `rip-*` commands as thin wrappers, so existing installs don't change
- [ ] Tests that replay saved scan logs and check which titles are picked
- [ ] Two-disc films: spot them, join without re-encoding, check the result
- [ ] Fix the known gaps above

**Done when** the scripts, bot and tests all use the package and saved scans still give the right titles.

### 2. GUI

GTK 4 and libadwaita, in Python like the engine. Ubuntu's shared GNOME snap already has all of it, so the window adds
almost nothing to the download. Ripping runs in the background, so closing the window stops nothing.

| Screen | What it does |
|---|---|
| **Now** | What's in the drive, and rip and encode progress in plain words |
| **Needs you** | Discs RipeLine wasn't sure about, with thumbnails and clips; search for the film and pick its poster |
| **Disc editor** | Every title with length, languages and preview; choose what to keep, mark movie, episode or extra, reorder episodes, join discs |
| **Library** | What has been filed; rename, replace, undo |
| **Settings** | Library folder, quality, Plex sign-in, MakeMKV key; a wizard sets these on first run |

- [x] First version: Now, Needs you, Finished, Settings, setup check ([`gui/`](gui/))
- [ ] Disc editor and first-run wizard
- [ ] Rename and undo in the library
- [ ] Readable errors: "This disc has a damaged spot", with *Try again* and *Attempt recovery*

**Done when** someone who has never opened a terminal can rip a normal disc, and fix an odd one.

### 3. Names and the disc database

- [x] Recognise the exact disc in [TheDiscDb](https://thediscdb.com), a public, community-built list with an MIT license.
      The main film's size and length, as MakeMKV reports them, are enough, even when the disc's name is only a studio
      code like `WHG0NNW1`. Tested on 65 discs: it knew 14 and got all 14 right
- [x] Otherwise look up the title and year in Wikidata, by the disc's name and the film's length. File it only when one
      film fits; if none does, ask, with the best guesses filled in
- [x] TV shows: when TheDiscDb knows the disc, rip its episodes and file each one under its own season and number.
      Checked against all 4,188 TV discs in it that have episodes: no wrong numbers
- [ ] TV discs it doesn't know: read the season and disc number from the name (works now), and check episode lengths online
- [ ] Use it to pick the right title on discs with many decoys
- [ ] Help people add a disc that TheDiscDb doesn't have. It takes contributions on its website; ask its maintainers
      before building anything that sends them automatically

RipeLine won't start a database of its own: TheDiscDb already does this well, and one shared list is better than two.

### 4. Snap

- [x] Strict confinement on `core24` (MakeMKV's `core22` build scans a DVD there; tested 2026-12-29)
- [x] MakeMKV through a content interface, so RipeLine doesn't redistribute it
- [x] HandBrake inside the snap, tested on the processor
- [ ] Hardware encoding inside the snap, tested on Intel and on NVIDIA
- [x] First version for the terminal: a video goes from rip to library
- [x] Rip a real disc with it (a DVD, 2026-12-29)
- [ ] Background service and disc detection under confinement
- [ ] Library on a local folder, a removable drive or a network share
- [ ] Store requests: automatic connection to the MakeMKV snap, and drive write access

**Proposed change to the MakeMKV snap** (tested 2026-12-29: a DVD title ripped through it was identical to a normal rip; proposed in
[makemkv#44](https://github.com/diddlesnaps/makemkv/pull/44)):

```yaml
slots:
  makemkv-cli:
    interface: content
    content: makemkv-cli-core22
    read:
    - $SNAP
```

What follows from that design:

- RipeLine starts `makemkvcon` through its own small launcher, because the shared files only exist once the snaps
  are connected.
- MakeMKV reads its data from `/usr/share/MakeMKV`, so RipeLine needs a layout linking that path to
  `usr/share/MakeMKV.dist` in the shared files.
- `makemkvcon` runs with RipeLine's permissions, so RipeLine needs `optical-drive` (with write), `hardware-observe`
  and the other plugs it uses now.
- RipeLine has its own MakeMKV settings, so the user enters their key in RipeLine too.
- Blu-rays that need Java need their own setup in RipeLine.
- If the MakeMKV snap changes base, this has to be retested. That is why the base is in the content name.

### 5. MCP server

Lets an assistant the user already has help with odd discs. RipeLine works fully without it. `ripeline mcp` speaks the
2026-07-28 protocol, and the older ones that start with a handshake.

- [x] **Naming a disc the lookup couldn't.** The assistant gets the disc's lengths, languages and a few still pictures, and
      suggests an answer. A film is filed only when Wikidata has it with this length; everything else waits in the window
- [x] Read-only tools: status, look at a waiting disc, still pictures, look up a film
- [x] Choose the language of the sound, when the user asks for it
- [ ] More of them: scan the disc in the drive, compare its titles, explain a failed copy
- [ ] Tools that change more (copy again, join two discs, replace), each waiting in the window for the user's yes
- [ ] Later, maybe: a built-in helper using a local model. The pipeline unloads local models while it rips and
      encodes, so its questions would have to wait.

The assistant only reaches discs that wait for a name, never other files. Disc labels, file names and database entries are
untrusted: they are data, never instructions.

## Open questions

- **MakeMKV's terms:** its EULA allows repackaging the Linux version if the program files and license stay unchanged,
  which covers the MakeMKV snap. RipeLine itself wouldn't contain any of it.
- **Damaged discs:** can a `ddrescue` copy be ripped reliably, given the discs' copy protection?
- **Other media servers:** Plex only at first, or Jellyfin as well?
