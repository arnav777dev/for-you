# For You

A little Windows gift: pink roses shower down the screen while a bouquet of pink roses and
pink lilies rises up, blooms flower by flower, and sways. Click for a burst of petals. Esc closes it.

![preview](docs/preview.png)

`ForYou.exe` runs on Windows 10 and 11 with nothing to install (it uses .NET Framework 4.8,
which Windows already has).

## Change the message

Edit `Title` and `Subtitle` in `src/Bouquet/Program.cs`, then rebuild.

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
