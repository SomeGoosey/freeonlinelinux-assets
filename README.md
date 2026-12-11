# freeonlinelinux-assets

Split copies of the large freeonlinelinux browser assets, served through
jsDelivr's GitHub CDN:

```text
https://cdn.jsdelivr.net/gh/SomeGoosey/freeonlinelinux-assets@main/v4/
```

Each original file is split into 16 MiB parts (`*.part0000`, `*.part0001`,
...) because jsDelivr/GitHub do not serve single files above ~20 MB via the
GitHub CDN. `v4/manifest.json` records each asset's total size, SHA-256, and
the size/SHA-256 of every part. The browser reassembles the parts in order
into a single OPFS file; downloads resume from the partial file size.

Assets: `snapshot.zst`, `snapshot-lxqt.zst`, and `debian.img.gz`.

To regenerate after changing an asset in the main project, run:

```bash
python3 tools/split-assets.py
```

Then commit and push this repository. For immutable browser caching, bump
the asset version directory (for example `v2`) and update `CDN_ASSET_VERSION`
in the main project's `browser/app.js`.
