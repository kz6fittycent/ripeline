# Contributing

**The easiest way to help is to [report a disc](https://github.com/kz6fittycent/ripeline/issues/new?template=disc.yml)
that RipeLine got wrong.** Each scan log becomes a test, so the same mistake can't come back.

## Code

- Read the [roadmap](ROADMAP.md) first, and open an issue before starting something big.
- Working today: the scripts in `ansible/roles/rip_pipeline/files/bin/`. They use only Python's standard library and
  Bash.
- The window is `gui/ripeline-gui`, in Python with GTK 4. The snap is in `snap/`.
- When unsure, RipeLine asks the user. Please don't add a guess that can file a disc wrongly.
- Never add decryption code, keys, or anything copied from a disc.

## Artwork

The icon and banners are drawn by `assets/make_art.py`. Change the script, not the files it makes.

## License

By contributing, you agree to license your work under GPL-3.0-or-later.
