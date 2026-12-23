---
name: prepare-video-for-upload
description: Build the upload pack for a finished video so that publishing is one yes from the owner and one step for the uploader. Produces the title, description with disclosures, tags, captions, cover stills, upload metadata and a checklist of what must be true first, each line with its evidence. Use when a cut has been approved or is close, when asked for a publish pack, a title and description, an upload checklist, or what is left before a video can go out. It uploads nothing and approves nothing. Skip when the request is to review the cut itself, which is the review-video-without-playback skill.
---

# Prepare a video for upload

The pack makes the upload boring: everything the uploader types or attaches already exists as a file, and every gate that must be passed is a line with a yes or a no beside it. Nothing in this skill touches the channel. Bundled tools: `scripts/verify_file.py`, `scripts/stills_for_review.sh`.

## When to use

- The owner approved a cut and the next step is someone else's upload.
- A film is nearly ready and nobody has written its public words.
- A request to another team to upload needs to carry exactly what to publish.

## The pack (one folder per film)

| File | What it holds |
|---|---|
| `title.txt` | The title first, then two or three alternates |
| `description.txt` | The public description, disclosures and credits included |
| `tags.txt` | Tags, one per line |
| `captions.en.srt` | Captions matched to the final timing, if the film has speech |
| `thumbs/` | Cover candidates at full size, a survey sheet, an edge check of top and bottom bands, and a README saying which is recommended and why |
| `upload-metadata.json` | The same title, description and tags in the shape the upload step takes, plus made-for-kids and AI-disclosure flags |
| `checklist.md` | The gates below, each with "met now?" and the evidence path |

## Steps

1. **Pin the file.** Path, bytes, duration, size, frame rate, codecs and SHA-256 at the top of the checklist. `python3 scripts/verify_file.py FILE --expect HASH` against the approval record.
2. **Look for review-only marks on the exact file.** Pull stills from the very file that would be uploaded (the hash from step 1), across the whole film, and look at the bottom band and the corners for a burned-in review label, version slug or watermark. A check of an earlier render or a different export does not count. This is checklist line 0.
3. **Find the approval and read it narrowly.** The owner's own recorded words, tied to this hash. Approval of a cut is not approval to upload: channel, visibility and timing are each still open unless the owner named them. **A yes to one file does not carry to another file.** A clean re-export, a fix or a re-encode has a new hash and needs its own yes.
4. **Write the public words** from the film's own script and records. The description carries every disclosure and credit a rights check asked for, word for word: AI voice, reconstruction or fiction, sources, non-affiliation.
5. **Choose the cover** from sharp frames of your own picture. No third-party stills, logos or seals.
6. **Check for a duplicate.** Local upload receipts say what an uploader wrote on this Mac. They do not show what is on the channel now or who can see it. Say "per local receipt" and leave the channel look to a person.
7. **Check the facts have not aged.** For news, re-open the primary source on the day of release and note the time.
8. **Check rights and voice use are written down for this film**, not borrowed from a sibling film's note.
9. **Fill the checklist honestly.** "Yes", "No", "Partly", "Unknown", or "Yes, in the samples". Put the status line at the top: READY or NOT READY and what is open.
10. **Hand over, do not stage.** Copying the pack into an upload queue or watched folder is an upload step.

## Checklist lines that have earned their place

0. No burned-in review label, version slug or watermark, checked on the exact file named at the top.
1. The owner approved this exact cut, recorded with its SHA-256.
2. The owner said yes to uploading it: channel, visibility, timing.
3. The owner has seen the title and description.
4. A person has watched and listened at normal speed on a phone.
5. Rights and source check done; the credits it requires are in the description.
6. Voice use cleared for public release, in this film's own records.
7. Facts rechecked on the day (news and true stories).
8. No duplicate of this episode on the channel.
9. Nothing automatic can pick the file up before the description is attached.
10. Staged for upload (left "No" by this skill).

## Traps already hit

These are lessons from earlier jobs. None is a fact about the job in front of you. Never report one unless you saw or measured it this time.

- **A private-review plate on every frame of an approved file.** The approval covered that exact file, plate included. A clean copy is a new file, so the yes does not carry over.
- **A file name that said it was a review copy.** An upload page may offer the file name as the default title. Set the title from `title.txt`.
- **A yes that covered less than it seemed.** It settled the cut; channel, visibility, timing, title and description were still open. Record each yes with exactly what it answered and list what it did not.
- **A disclosure that existed nowhere.** "Clear with these credits added" means not clear until they are added.
- **Sources nobody had opened.** If the check used second-hand reports, say so and leave "a person has opened the primary sources" at No.
- **A story with a clock.** News can pass its own freshness limit while waiting.
- **An automatic upload job watching more than was agreed.** Line 9 exists because of it.
- **A newer version already specified.** It is a new file: the checklist, cover and approval all move to it.

## What needs the owner's yes

Everything outward: the upload itself, private and draft uploads included; channel, visibility and timing; the title and description going public; replacing or removing an earlier video. Building the pack needs none. A request posted to another team to upload is itself a message the owner approves.

## Related

`review-video-without-playback` for the review that feeds lines 0 and 4. The release order: video, independent review, owner approval of the exact cut, then upload; no upload, drafts included, before approval.
