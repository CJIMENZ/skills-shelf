# House style and data file

## Style

- Fill the whole window. On a large screen everything fits without scrolling; on a phone the cards stack.
- Pictures first: rings, bars, charts, big numbers, thumbnails. Drop as many words as possible: labels of one to three words, no explanations on the page.
- What is happening now comes first, then how long is left, then the rest. History is a list by time, newest first.
- One bar at the top, the same on every page, set in `pages.json`.
- One color per thing, everywhere: SSD blue `--ssd`, Mac orange `--mac`, Drive or done green `--drive`, trouble red `--bad`. Red is only for trouble.
- Trouble is a short red label at the top, such as "SSD unplugged". No trouble, no label.
- Light and dark both work. Use the color names from `house.css`, never fixed colors.
- `house.css` and `house.js` were taken from `storage.html`, which carries its own copy. Change both or neither.

`house.js` gives you `ring(percent, color, big, unit, from, label)`, `draw(id, rows, series, options)`, `facts([[value, label]])`, `put(id, html)`, `esc(text)`, and formats `num`, `gib`, `bytes`, `dur`, `at`. A card is `<section class="card"><h2>Title</h2>...</section>`.

## Data file for the starter page

```json
{
  "title": "Renders",
  "updated_epoch": 1798000000,
  "stale_after_seconds": 60,
  "alerts": ["Render stopped"],
  "cards": [
    {"type": "ring", "title": "Done", "value": 42, "of": 75, "from": 10, "color": "drive", "facts": [["33", "left"]]},
    {"type": "number", "title": "Speed", "value": 24, "unit": "a minute", "points": [[1797999000, 20], [1798000000, 24]]},
    {"type": "line", "title": "Free space", "unit": "GiB", "color": "mac", "wide": true, "points": [[1797999000, 90], [1798000000, 96]]},
    {"type": "bars", "title": "Per hour", "unit": "files", "points": [[1797996400, 5], [1798000000, 9]]},
    {"type": "list", "title": "Next", "rows": [{"name": "scene 4", "value": 12, "label": "12 GiB"}]}
  ]
}
```

- `updated_epoch` is when the numbers were read, in seconds. Older than `stale_after_seconds` and the page says "No reading".
- `points` are `[time in seconds, value]`, oldest first. `big` replaces the large text of a ring or number.
- `color` is `ssd`, `mac`, `drive` or `bad`. `wide` takes two columns. The last card fills the rest of its line.
