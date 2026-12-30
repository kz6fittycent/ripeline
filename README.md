<p align="center"><img src="store/banner.png" alt="RipeLine: Put in a disc. Watch the movie."></p>

[![License: GPL v3](https://img.shields.io/badge/license-GPL--3.0--or--later-blue.svg)](LICENSE)
[![Ko-fi](https://img.shields.io/badge/Ko--fi-support-ff5e5b?logo=ko-fi&logoColor=white)](https://ko-fi.com/kz6fittycent)
[![Patreon](https://img.shields.io/badge/Patreon-support-f96854?logo=patreon&logoColor=white)](https://www.patreon.com/kz6fittycent)

RipeLine turns your shelf of DVDs and Blu-rays into a library you can watch on any screen in the house. Put a disc in
the drive and walk away: it finds the movie, copies it, converts it, names it, adds it to Plex and ejects the disc.

> **Status: early.** The pipeline works today on Linux, set up with Ansible. The app with windows and buttons, and the
> snap, are being built. See the [roadmap](ROADMAP.md).

## What works today

- **Finds the right title.** Picks the main film, or every episode on a TV disc, and skips decoy playlists.
- **Converts it.** H.265 with the original surround track plus stereo, using Intel QuickSync when there is one.
- **Names and files it** the way Plex expects, and replaces an older copy only with a better one. The old copy is kept
  for 14 days.
- **Asks when it isn't sure.** A disc with a meaningless name waits for you instead of being filed wrongly.
- **Keeps going.** Put in the next disc while the last one converts. A power cut doesn't leave half a movie behind.
- **Tells you.** Optional Telegram messages, with commands to check on it or name a disc from your phone.

## What's coming

- **An app** with a setup wizard and a disc editor. No terminal, no config files.
- **A snap**, so installing it takes one click.
- **A shared disc database**: an odd disc sorted out once is sorted out for everyone.
- **Two-disc films** joined into one movie.
- **Optional AI help** through MCP, for people who already use an assistant. RipeLine never needs it.

## Install

**Today:** on Debian 13, follow [`ansible/README.md`](ansible/README.md).

**Soon:** `sudo snap install ripeline`. The first snap is being tested. It has a simple window and a terminal command, and needs
[a small change to the MakeMKV snap](https://github.com/diddlesnaps/makemkv/pull/44) before it can work for everyone.

RipeLine uses [MakeMKV](https://www.makemkv.com/) to read discs. It isn't part of RipeLine and has its own license:
Blu-rays need a key after the trial, DVDs don't.

## Screenshots

These will come with the app.

## Help and contributing

- **Guide:** the [wiki](https://github.com/kz6fittycent/ripeline/wiki)
- **A disc it got wrong:** [report the disc](https://github.com/kz6fittycent/ripeline/issues/new?template=disc.yml).
  Those reports are the most useful thing you can send.
- **Code:** [CONTRIBUTING.md](CONTRIBUTING.md)

## Support RipeLine

RipeLine is free: no price, no ads, no account. If it saved you some time, you can
[buy me a coffee on Ko-fi](https://ko-fi.com/kz6fittycent) or [support me on Patreon](https://www.patreon.com/kz6fittycent).

## Copying discs and the law

RipeLine is for discs you own, for your own use. The rules on copying discs differ between countries, and some don't
allow it even then. Check yours. RipeLine contains no decryption code or keys.

## License

[GPL-3.0-or-later](LICENSE). RipeLine is not affiliated with MakeMKV, HandBrake or Plex.
