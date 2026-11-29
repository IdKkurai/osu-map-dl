#!/bin/sh
# Install or update osu-map-dl for the current user. No sudo needed.
set -e
src=$(cd "$(dirname "$0")" && pwd)
app="$HOME/.local/share/osu-map-dl"
bin="$HOME/.local/bin"

python3 -c 'import sys; sys.exit(sys.version_info < (3, 8))' || { echo "Python 3.8 or newer is required."; exit 1; }
mkdir -p "$app" "$bin"
cp "$src/osu_map_dl.py" "$app/"
# an existing config.json holds the user's settings, so never overwrite it
[ -e "$app/config.json" ] || python3 -c 'import json, os, sys
json.dump({"directory": os.path.expanduser("~/osu-maps"), "concurrency": 5}, open(sys.argv[1], "w"), indent=2)' "$app/config.json"
printf '#!/bin/sh\nexec python3 "$HOME/.local/share/osu-map-dl/osu_map_dl.py" "$@"\n' > "$bin/osu-map-dl"
chmod +x "$bin/osu-map-dl"

echo "Installed. Settings: $app/config.json"
case ":$PATH:" in
  *":$bin:"*) echo "Run: osu-map-dl" ;;
  *) echo "$bin is not in your PATH. Run: $bin/osu-map-dl"
     echo "To use the short name, add this line to your shell config (~/.bashrc or ~/.zshrc):"
     echo '  export PATH="$HOME/.local/bin:$PATH"' ;;
esac
