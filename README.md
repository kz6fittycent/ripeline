<p align="center"><img src="store/banner.png" alt="RipeLine: Put in a disc. Watch the movie."></p>

RipeLine turns your DVDs and Blu-rays into video files you can watch on any screen in the house. Put in a disc and walk
away. RipeLine finds the movie or the episodes, copies them, converts them, names them and ejects the disc.

<p align="center"><img src="docs/screenshots/now.png" width="640" alt="RipeLine copying one disc and converting another"></p>

> **Not in the Snap Store yet.** RipeLine is being tested, and is waiting for a
> [change to the MakeMKV snap](https://github.com/diddlesnaps/makemkv/pull/44) and for the store's approval. The install
> steps below will work once both are done.

## What you need

- A Linux computer that can run [snaps](https://snapcraft.io/docs/installing-snapd), with a 64-bit Intel or AMD processor
- A DVD or Blu-ray drive
- Free disk space while it works: about 10 GB for a DVD, or 60 GB for a Blu-ray (more for 4K discs)
- Nice to have: Intel graphics or an NVIDIA card, which make converting much faster

## Install

1. Install RipeLine and MakeMKV, the app it uses to read discs:

   ```
   sudo snap install ripeline makemkv
   ```

2. Let RipeLine use MakeMKV and your disc drive:

   ```
   sudo snap connect ripeline:makemkv-cli makemkv:makemkv-cli
   sudo snap connect ripeline:optical-drive
   sudo snap connect ripeline:optical-write
   sudo snap connect ripeline:hardware-observe
   ```

3. Open **RipeLine** from your apps, and turn on **Copy discs automatically**.

If something is missing, RipeLine shows a **Set up** button with the commands to fix it.

## Use it

1. **Put in a disc.** RipeLine ejects it when it's copied. You can put in the next one right away.
2. **Check "Needs you".** RipeLine looks up films and TV episodes online. When it isn't sure, it asks you, usually with
   the right answer already filled in.
3. **Watch it.** Films are in `Videos/RipeLine/Library`, in the `Movies` and `TV Shows` folders. Add those to Plex or
   Jellyfin, or just open the files.

| It asks when it isn't sure | You say what it is |
|---|---|
| ![Two discs waiting for a name](docs/screenshots/needs-you.png) | ![Giving a disc its title and year](docs/screenshots/name.png) |

**Use an AI assistant?** It can look at a disc nobody can name and suggest what it is. It's optional:
[how to set it up](https://github.com/kz6fittycent/ripeline/wiki/AI-Assistants).

**If RipeLine asks for a MakeMKV key:** MakeMKV has a free trial and then needs a key, for DVDs too. See
[MakeMKV key](https://github.com/kz6fittycent/ripeline/wiki/MakeMKV-Key).

## Help

- **[The guide](https://github.com/kz6fittycent/ripeline/wiki)** covers setup, settings and problem discs.
- **Did it get a disc wrong?** [Report the disc](https://github.com/kz6fittycent/ripeline/issues/new?template=disc.yml).
  It's the most useful thing you can send.
- **Want to help build it?** See [CONTRIBUTING.md](CONTRIBUTING.md) and the [roadmap](ROADMAP.md).
- **Running a server without a screen?** There is also an [Ansible setup for Debian](ansible/README.md).

## Support RipeLine

RipeLine is free: no price, no ads, no account. If it saved you some time, you can
[buy me a coffee on Ko-fi](https://ko-fi.com/kz6fittycent) or [support me on Patreon](https://www.patreon.com/kz6fittycent).

## Copying discs and the law

RipeLine is for discs you own, for your own use. Some countries don't allow copying even then, so check your local rules.
RipeLine contains no decryption code or keys.

## License

[GPL-3.0-or-later](LICENSE). RipeLine is not affiliated with MakeMKV, HandBrake, Plex or Jellyfin.
