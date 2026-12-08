import os
import re
import json
import urllib.request
from pathlib import Path
from datetime import datetime, timezone

SOURCE_URL = os.environ["SOURCE_URL"]
EXCLUDE_PREFIX = "https://bhns.bhns"

OUTPUT_FILE = Path("playlist.m3u")
STATUS_FILE = Path("status.json")

status = {
    "status": "ERROR",
    "sourceOK": False,
    "totalSourceChannels": 0,
    "excludedChannels": 0,
    "totalOutputChannels": 0,
    "excludedPrefix": EXCLUDE_PREFIX,
    "lastUpdate": datetime.now(timezone.utc).isoformat(),
    "error": None
}

try:
    request = urllib.request.Request(
        SOURCE_URL,
        headers={"User-Agent": "Mozilla/5.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        content = response.read().decode("utf-8-sig")

    content = content.replace("\r\n", "\n").replace("\r", "\n").strip()

    if not content.startswith("#EXTM3U"):
        raise ValueError("Invalid M3U source")

    blocks = re.split(r"(?m)(?=^#EXTINF:)", content)
    header = blocks[0].strip()
    channels = blocks[1:]

    if not channels:
        raise ValueError("No channels found")

    status["sourceOK"] = True
    status["totalSourceChannels"] = len(channels)

    kept = []
    excluded = 0

    for block in channels:
        lines = block.strip().splitlines()

        stream_urls = [
            line.strip()
            for line in lines
            if line.strip().lower().startswith(
                ("http://", "https://")
            )
        ]

        if any(
            url.lower().startswith(EXCLUDE_PREFIX)
            for url in stream_urls
        ):
            excluded += 1
            continue

                # Tukar group-title dan group-logo
        for i, line in enumerate(lines):
            if line.startswith("#EXTINF:"):

                line = re.sub(
                    r'\s+group-title="[^"]*"',
                    "",
                    line
                )

                line = re.sub(
                    r'\s+group-logo="[^"]*"',
                    "",
                    line
                )

                line = line.replace(
                    "#EXTINF:-1",
                    '#EXTINF:-1 group-title="Sports Live Event" '
                    'group-logo="https://i.ibb.co/v4FN00JH/images-modified-1.png"',
                    1
                )

                lines[i] = line
                break

        kept.append("\n".join(lines))

    status["excludedChannels"] = excluded
    status["totalOutputChannels"] = len(kept)

    if not kept:
        raise ValueError("No channels remaining after filter")

    playlist = header + "\n" + "\n".join(kept) + "\n"

    temp_file = OUTPUT_FILE.with_suffix(".tmp")
    temp_file.write_text(playlist, encoding="utf-8")
    temp_file.replace(OUTPUT_FILE)

    status["status"] = "OK"

except Exception as error:
    status["error"] = str(error).replace(
        SOURCE_URL, "[SOURCE_URL]"
    )

    status["backupAvailable"] = OUTPUT_FILE.exists()

    if OUTPUT_FILE.exists():
        status["status"] = "BACKUP"

finally:
    STATUS_FILE.write_text(
        json.dumps(status, indent=2),
        encoding="utf-8"
    )

    print(json.dumps(status, indent=2))
