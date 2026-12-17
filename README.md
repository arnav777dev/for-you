# For You

**Live:** https://arnav777dev.github.io/for-you/ (add `#Name` to the end of the link for a personal title)

A little Windows gift: pink roses shower down the screen while a bouquet of pink roses and
pink lilies rises up, blooms flower by flower, and sways. Click for a burst of petals. Esc closes it.

![preview](docs/preview.png)

`ForYou.exe` runs on Windows 10 and 11 with nothing to install (it uses .NET Framework 4.8,
which Windows already has).

## Web version

In the browser it's a 3D bouquet whose petals, leaves and wrapping are written from lines of words
(`web/written.html`; the words are the `LINES` list at the top). The first, illustrated version is at
`docs/classic.html`. Add a name after `#` in the link to personalise the title:
`.../#Priya` shows "For Priya" (hyphens become spaces).

Rebuild it after changing the art, layout or `web/page.html`:

```
python3 tools/build_web.py
```

## Change the message

Windows app: edit `Title` and `Subtitle` in `src/Bouquet/Program.cs`, then rebuild.
Web page: edit `LINES` and the `h1` in `web/written.html`, then run `tools/build_web.py`.

## Build

```
cd src/Bouquet
dotnet build -c Release -o ../../dist
```

Works on Windows, macOS or Linux with the .NET SDK.

## Art

The flowers are painted by `tools/make_art.py` (Python, Pillow, numpy) into `src/Bouquet/art`.
Where each flower sits is in `src/Bouquet/layout.txt`. `python3 tools/preview.py out.png` draws the
finished scene to check a change without Windows.
