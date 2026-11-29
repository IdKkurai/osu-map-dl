# osu-map-dl

Download osu! maps (`.osz`) by beatmap ID, beatmapset ID, osu! link or osu!Collector collection.
Works on Windows and Linux. Needs only Python 3.8 or newer.

## Get it

Open the [latest release](https://github.com/IdKkurai/osu-map-dl/releases/latest), download one file and extract it:

- Windows: `osu-map-dl-windows.zip`
- Linux: `osu-map-dl-linux.zip`

In the source code, the same files are in the `windows` and `linux` folders.
Each folder works on its own. Keep its files together.

## Windows

1. Install Python from <https://www.python.org/downloads/>. Tick **Add python.exe to PATH**.
2. Double-click `start.bat`.
3. Paste IDs or links and press Enter.

## Linux

1. Check Python: `python3 --version`. If missing:
   - Ubuntu / Debian: `sudo apt install python3`
   - Fedora: `sudo dnf install python3`
   - Arch: `sudo pacman -S python`
2. Open a terminal in the extracted folder and run:

   ```sh
   sh start.sh
   ```

3. Paste IDs or links and press Enter.

You can also pass IDs directly: `sh start.sh c44 129891`

### Install as a command (optional)

```sh
curl -L https://github.com/IdKkurai/osu-map-dl/archive/refs/heads/main.tar.gz | tar xz
sh osu-map-dl-main/linux/install.sh
osu-map-dl c44
```

No `sudo` needed. Maps are saved in `~/osu-maps`.
Settings are in `~/.local/share/osu-map-dl/config.json`.
To update, run the first two commands again. Your settings are kept.

To uninstall (downloaded maps stay):

```sh
rm -r ~/.local/share/osu-map-dl ~/.local/bin/osu-map-dl
```

## What to type

| Input | Meaning |
|-------|---------|
| `129891` | beatmap (difficulty) ID |
| `s39804` | beatmapset ID |
| `c44` | osu!Collector collection ID |
| `https://osu.ppy.sh/beatmapsets/39804` | beatmapset link |
| `https://osucollector.com/collections/44/speed-practice` | collection link |

Separate several with spaces or commas. Press Enter on an empty line to quit.

Maps are saved in the `maps` folder. Open a `.osz` file with osu! to import it.
Maps already in that folder are skipped.

## Settings (`config.json`)

```json
{
  "directory": "",
  "concurrency": 5
}
```

- `directory`: save folder. Empty means `maps`. Use forward slashes, for example `"D:/osu maps"` or `"/home/you/osu-maps"`.
- `concurrency`: downloads at the same time, 1 to 10. New downloads start at most 50 per minute.

## Problems

- **Python not found (Windows):** reinstall Python and tick **Add python.exe to PATH**.
- **A map fails:** the free mirrors can be down or rate limited. Wait and run it again.
- **A mapset ID is not found:** put `s` in front of it.
- **Stop downloading:** press Ctrl+C.

Maps come from third-party mirrors (catboy.best, nerinyan.moe, osu.direct). This project is not affiliated with them or with osu!.

## Development

`windows/` and `linux/` hold identical copies of `osu_map_dl.py` and `config.json`.
Edit both, then run `python3 tests/test_offline.py`.

## Credits

Inspired by [roogue/osu-collector-dl](https://github.com/roogue/osu-collector-dl) (MIT). Check it out if you also need `.osdb` collection files.

Code and guide written with help from [Claude](https://claude.ai) by Anthropic.
