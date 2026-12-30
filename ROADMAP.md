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
  which sends only the words in the disc's name, and can be turned off.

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
- [ ] Same test with a Blu-ray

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

- [x] Look up a film's title and year in Wikidata, by the disc's name and exact length. File it only when one film fits;
      otherwise ask, with the best guesses filled in
- [ ] The same for TV shows and seasons
- [ ] Discs that only carry a studio code (`WHG0NNW1`): use the disc database below

A public record of what is on each disc, so a problem solved once is solved for everyone.

- [ ] **First:** check whether [TheDiscDb](https://forum.makemkv.com/forum/viewtopic.php?f=1&p=109559&t=25445) is active,
      how its data is licensed, and whether it covers DVDs. Also check the DVD checksum database from
      [Automatic Ripping Machine](https://www.github.com/automatic-ripping-machine). Contribute there if it fits,
      and keep only what is missing here.
- [ ] Record format: one small text file per disc
- [ ] Look the disc up before guessing
- [ ] Share a correction from the GUI, only after the user says yes

A record would hold the disc label, a fingerprint built from title lengths and sizes, the film or show and year,
a TMDB or IMDb ID, and what each title is (main film, part 2 of 2, episode, extra, credits language).

Never included: video, audio, artwork, decryption keys, or anything about the person or their library. Data is only
copied from sources whose license allows it.

### 4. Snap

- [x] Strict confinement on `core24` (MakeMKV's `core22` build scans a DVD there; tested 2026-12-29)
- [x] MakeMKV through a content interface, so RipeLine doesn't redistribute it
- [x] HandBrake inside the snap, tested on the processor
- [ ] Hardware encoding inside the snap, tested on Intel and on NVIDIA
- [x] First version for the terminal: a video goes from rip to library
- [ ] Rip a real disc with it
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

Lets an assistant the user already has help with odd discs. RipeLine works fully without it.

| Tools | Permission |
|---|---|
| Status, scans, held discs, compare titles, view frames, explain a failed rip, database lookup | Read-only |
| Name, file, re-rip, join, replace, submit to the database | Asks the user first |

- [ ] **First use: naming a disc the lookup couldn't.** The assistant gets the disc's titles, lengths, languages and a few
      frames, and suggests an answer. RipeLine checks it against the film's real length before filing
- [ ] Read-only tools
- [ ] Tools that change things, with approval
- [ ] Later, maybe: a built-in helper using a local model. The pipeline unloads local models while it rips and
      encodes, so its questions would have to wait.

Disc labels, file names and database entries are untrusted: they are data, never instructions.

## Open questions

- **MakeMKV's terms:** its EULA allows repackaging the Linux version if the program files and license stay unchanged,
  which covers the MakeMKV snap. RipeLine itself wouldn't contain any of it.
- **Where the database lives:** in this repo, its own repo, or an existing project.
- **Damaged discs:** can a `ddrescue` copy be ripped reliably, given the discs' copy protection?
- **Other media servers:** Plex only at first, or Jellyfin as well?
