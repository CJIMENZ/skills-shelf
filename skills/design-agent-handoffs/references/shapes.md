# Shapes and prompts for the files agents pass
Replace /full/path/to. All examples belong to the contract in SKILL.md, step 2.

## facts.tsv (builder)
Tab-separated, this header, one row for each item and field. No tabs or line breaks inside a cell. `date +%F` gives the date.

```tsv
item	field	value	source	quote	read_on
shop-one.example	price	24.00	https://shop-one.example/mug	Blue mug $24.00	2026-12-23
shop-one.example	delivery	not found	https://shop-one.example/mug		2026-12-23
shop-two.example	price	19.50	https://shop-two.example/p/7	Now $19.50	2026-12-23
shop-two.example	delivery	5.00	https://shop-two.example/help	Flat rate shipping $5.00	2026-12-23
```

- `value`: as the source writes it. Never worked out, rounded or remembered. A sum or conversion belongs in the product, marked as worked out.
- `not found`: a good answer. `source` is then the page or file that was searched, and `quote` stays empty.
- Two sources disagree: keep the one closest to the owner of the fact, and put the other in `not_proven` with its address.
- Several finds for one item: leave `fields` out of the contract and number them, `promise 1`, `promise 2`.

## handoff.json (builder)
```json
{
  "job": "prices-a", "made_by": "builder-1", "status": "done",
  "made": [{"path": "/full/path/to/prices-a/facts.tsv", "what": "prices and delivery, 2 shops"}],
  "results": [{"id": "C1", "got": "5"}, {"id": "C2", "got": "2 of 2"}],
  "not_proven": ["shop-one.example: no delivery price shown"],
  "next": "checker opens every source in facts.tsv"
}
```
`status` is `done`, `partial` or `blocked`. The last two also need `why_stopped`.

## verdict-<job>.json (checker, one for each part)
`rows` is needed only when the contract names a facts file.

```json
{
  "job": "prices-a", "checked_by": "checker-1",
  "results": [{"id": "C1", "saw": "5 lines", "passes": true},
              {"id": "C2", "saw": "both pages show the blue mug", "passes": true}],
  "rows": [
    {"item": "shop-one.example", "field": "price", "saw": "$24.00 on the page", "agrees": true},
    {"item": "shop-one.example", "field": "delivery", "saw": "searched page and footer, none", "agrees": true},
    {"item": "shop-two.example", "field": "price", "saw": "$19.50 on the page", "agrees": true},
    {"item": "shop-two.example", "field": "delivery", "saw": "flat $5.00", "agrees": true}
  ]
}
```

## Add to the builder's prompt
"Your contract is <path>; do not edit it. Cover only the items it lists. After each finished item, save it and update CHECKPOINT.md in your folder: done, next, paths. If the contract names a facts file, every value needs its source and the exact words; if it is not there, write `not found`, which is a good answer. A value from memory is a failure. Write handoff.json last. If you are nearly full, finish the current item, write handoff.json with status `partial` and `why_stopped`, and stop. Shapes: <this file's full path>. Final message: status, the path, and one line on what is not proven."

## The checker's prompt
"Check <product paths> against <contract path>. Change nothing in them. Run or look for yourself, one check at a time. For a facts file, open the source of each row and compare the value and the words; for `not found`, search for it yourself. If you cannot open a source or test a check, it does not pass. One miss fails the part. Write verdict-<job>.json in <your folder>. Shapes: <this file's full path>."
