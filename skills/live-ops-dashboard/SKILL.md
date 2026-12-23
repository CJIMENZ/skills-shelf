---
name: live-ops-dashboard
description: Build a local, full-screen, picture-first live page in one consistent house style from receipts, logs or any data file, with one menu bar shared by every page. Use whenever the user says "make a dashboard", "show me what's going on", "what's going on with our storage", "I want to see it live", "put that on a page", "add a tab", "make it visual", or "less words", and whenever a long-running job needs a progress view. Includes the finished Storage page for the free-disk-to-cloud lanes and a starter page of rings, big numbers, charts and lists for anything else. Skip for a one-off chart in a chat reply or a public website.
---

# Live dashboard in the house style

The Storage page is the model; copy its look for every new page. It fills the window, uses pictures instead of sentences, and has one menu bar that is the same on every page.

`$SKILL` is the folder this file is in. Python 3 only, nothing to install. Shell variables do not carry over between separate commands in most agent sessions, so set them again each time or write full paths. Read `references/house-style.md` before changing how a page looks.

## What needs the owner's yes

- Making and opening a page on this computer when the owner asked to see something: no extra yes.
- Putting a page online, reachable from another device, or sending it to someone: always ask.
- A button that does something, such as upload, delete, send or approve: always ask first. These pages only show. The bundled server cannot write.
- Starting it at login or on a schedule: always ask.

## First, look for pages that already exist

Keep one place with one bar. Check for a running site: `lsof -nP -iTCP -sTCP:LISTEN | grep -i python`, and look in the project for an existing dashboard folder. If one is there, add your view to it as an item in its bar and follow its own notes. Do not stop or restart a server you did not start. Make a new site only when there is none, or for a different project.

## Storage page

```bash
SITE=/path/to/project/output/dashboard
python3 "$SKILL/tools/selftest.py"
python3 "$SKILL/tools/storage_collector.py" --site "$SITE" --init --ssd-volume "/Volumes/My SSD" --ssd-job /path/to/ssd-lane --mac-job /path/to/mac-lane
python3 "$SKILL/tools/storage_collector.py" --site "$SITE" --once      # one reading; check it for errors

# Then two programs in the background, for as long as the page is wanted:
python3 -u "$SKILL/tools/storage_collector.py" --site "$SITE"
python3 -u "$SKILL/tools/serve.py" "$SITE" --port 8990                 # prints the address
```

The job folders are the ones given to the free-disk-to-cloud tools. Leave out the disk you do not have. Run `--init` before the clean-up starts, because it saves today's free space as "started".

To see the finished look with made-up data: `python3 "$SKILL/tools/selftest.py" --demo /tmp/demo-site`, then `serve.py /tmp/demo-site`. After a minute its Storage page shows "No reading", which is right: nothing is feeding it.

## Any other page

1. Copy the starter and its two shared files into the site folder:

   ```bash
   mkdir -p "$SITE"; cp -n "$SKILL/assets/"{house.css,house.js,bar.js,pages.json} "$SITE/"; cp -n "$SKILL/assets/starter.html" "$SITE/renders.html"
   ```

2. Set the bar in `$SITE/pages.json`, for example `[{"name": "Storage", "href": "storage.html"}, {"name": "Renders", "href": "renders.html"}]`. Every page reads it, so the bar cannot differ between pages.
3. Write a small collector that saves `$SITE/renders.json` every few seconds. The page draws whatever is in the file with the same name. The fields are in `references/house-style.md`. Write to a temporary file and rename it, so the page never reads half a file.
4. Serve it as above, open it, and look.

Get numbers from receipts and the system, not from what an agent said. A number you cannot read is shown as a dash, never as zero or as the last known value.

## Before saying it is done

Open it in the built-in browser and look at a wide window and a phone width, light and dark. Check that nothing is cut off, no large area is empty, and one number on the page matches its source. Then stop the collector for a moment: the page must say "No reading". Leave the page open for the owner.

## Traps

- `rclone --progress` does not write to its log, so a page that reads the log shows a stuck upload. The collector reads how far rclone has got in the file.
- That position runs slightly ahead of what Drive has, by up to 128 MiB.
- A page without an age check keeps showing old numbers as if they were live. Keep the 60-second rule.
- Paths and file names come from outside. Put them on the page through `esc()`.
- Copying the menu bar into each page made the bars drift apart. Keep it in `bar.js` and `pages.json`.
- Two collectors writing the same file fight. The Storage collector refuses to start twice for one site.
- These pages stop when the programs stop, for example at restart. Say so when you hand one over.
