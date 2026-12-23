---
name: youtube-api-upload
description: Send one finished, approved film to YouTube through the Data API, always private, with the made-for-kids and AI answers set, captions and cover added, quota counted, an interrupted transfer resumed instead of sent twice, and private proved by reading it back. Includes an offline pre-flight check that refuses any request body whose privacy is not exactly the word private. Use when the owner has said yes to uploading an exact cut, when a brief says "upload it private", "push it to YouTube by API", "the upload stopped halfway", "did it go up private" or "quotaExceeded", and when someone writes or reviews code that calls videos.insert. Skip for writing the title, description, tags and cover (prepare-video-for-upload) and for sharing a film anywhere else.
---

# Upload a film to YouTube by the API, privately

**The one thing to remember.** Leave privacy out of the request and the film is **public** (F01). Google held unreviewed projects' uploads private until November 2 2026; that safety net is gone (F02).

## What this skill does and does not bring

It brings the checks, the order of the calls, and a pre-flight script. It does not bring an uploader or a sign-in: you need one that can send in resumable parts, save the session address, add captions and read the video back. **Until you have one, do steps 1 to 3 and then use "By hand in Studio".** Do not go looking for a token. Before trusting an existing uploader, read its code for three things: does it ever set public, does it pass the description and AI label through, and can it resume? We found one that failed the first two. "The lane" below means your one uploader; send every film through it.

| You were asked | Go to |
|---|---|
| Upload this film | Steps 1 to 8 with a working uploader; steps 1 to 3 and "By hand in Studio" without one |
| "It stopped halfway", or a pack marked started | "If it stopped halfway" |
| "Did it go up private?" | "Prove it worked". With no signed-in reader, ask the owner to look at Visibility in Studio. The receipt alone is only what we wrote down |
| `quotaExceeded`, `uploadLimitExceeded` | "Quota" |
| Review code that calls `videos.insert` | Steps 4 to 6, "Traps", and run its body through `--check` as in step 2. Return a list of changes; do not repair and run it |

## Steps

**1. Find the approval and any earlier send.** Find the recorded yes for this exact cut, with its SHA-256. "Held" or "looks good" is not a yes to uploading. If a newer cut replaced it, use the newer one and get its own yes. A missing pack or picture check must be fixed first. If the pack holds `UPLOAD-STARTED.md` or `UPLOAD-RECEIPT.md`, do not send. Neither shows uploads made by hand, so the owner also looks for the title in Studio.

**2. Pre-flight.** It sends nothing and holds no key. `scripts/preflight.py` is beside this file; use its full path.
```
python3 scripts/preflight.py PACK --film "/full/film.mp4" --sha256 APPROVED_HASH --kids no --ai yes --write /your/job/request.json
```

- `PACK` holds `title.txt` (first line used), `description.txt`, `tags.txt` (one per line). None yet? Use `prepare-video-for-upload`.
- Take the hash from the approval. Hashing the file now would only prove it equals itself.
- `--kids` and `--ai` are the owner's recorded answers, with no default. See "The two answers".
- `--category` defaults to 22, the number in Google's sample (F34).
- Keep all packs under one folder and set `UPLOAD_PACKS` to it; otherwise it looks only beside this pack. Claims go to `~/.youtube-upload-claims`, or to `UPLOAD_CLAIMS` if you set it.
- It refuses a film already marked in this pack, in another pack, or in the shared claims folder, and checks lengths and characters (F41). It finds a mark in another pack only if the film's hash is written there. A `REFUSED` line means stop; never edit the check to get past it.
- It does not open the captions. Check that the `.srt` is UTF-8, has times, and ends near the end of this cut: `iconv -f UTF-8 -t UTF-8 FILE.srt | grep -e "-->" | tail -1`
- Several films: one pack, one run and one `request-NAME.json` each. A refusal stops that film, not the others.

To check a body that already exists, yours or one under review:
```
python3 scripts/preflight.py PACK --check request.json --film "/full/film.mp4" --sha256 APPROVED_HASH
```

**PASS covers the body only.** It cannot see the request address, so check by eye that the address has `part=snippet,status` and `notifySubscribers=false`. Leave off `--claim`, `--channel` and `--by` here: `--claim` marks the film as started and blocks it.

The body it saves:
```json
{"snippet": {"title": "...", "description": "...", "tags": ["..."], "categoryId": "22"},
 "status": {"privacyStatus": "private", "selfDeclaredMadeForKids": false, "containsSyntheticMedia": true}}
```

**3. Get the yes.** It must name this file, this channel and private. **Without a working uploader, stop here.**

**4. Confirm the channel, then claim the film.** The lane calls `channels.list?part=id&mine=true` and compares the id. Then, just before the request that starts an upload, it runs the step 2 `--check` command again with `--claim --channel UC... --by YOUR_JOB` added.

Only the sender claims: the lane, or the worker helping the owner by hand. This writes `UPLOAD-STARTED.md` in the pack and a claim named by the film's hash in the claims folder. Only one worker can win it, even from two packs (F39). No `CLAIMED` line, no upload. Never delete a mark: it is all that tells the next worker a film may be half sent.

**5. Send.**
1. `POST https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status&notifySubscribers=false`. Body is `request.json`. Headers: `Content-Type: application/json; charset=UTF-8`, `X-Upload-Content-Length` (film bytes), `X-Upload-Content-Type: video/mp4`. Notify is on unless we say false (F12).
2. Save the `Location` header, the session address (F18), **before sending a byte**. It belongs in the lane's own private receipt, `FILMHASH.json` in its data folder, readable only by the lane. Treat it like a password: never in the pack, claim, a report or a log. Remove it after step 6 passes.
3. `PUT` the film to that address. Success returns the video. Write its `id`, and `status.containsSyntheticMedia` from the reply, in the receipt at once.

**6. Read it back now**, before captions or cover: "Prove it worked". Not private is an emergency: tell the owner at once and have it set to Private in Studio.

**7. Captions, then cover.**
- Captions: `POST https://www.googleapis.com/upload/youtube/v3/captions?part=snippet`, a multipart request (F37) with `{"snippet": {"videoId": "ID", "language": "en", "name": "English"}}` and the pack's `.srt`: UTF-8, no styling (F36), with times, up to 20 MiB (F22). The exact multipart layout is not on the pages we read; use Google's client library and test first.
- Cover: `POST https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId=ID`, the raw JPEG or PNG as the whole body, `Content-Type` to match. Up to 50 MiB, or 2 MiB in the Movies category. For a Short, wait for `succeeded` or it may not stick (F38).

**8. Read back again and write `UPLOAD-RECEIPT.md`** in the pack: title, channel, visibility as read, time, link, id, film hash, both answers as sent. Leave the started mark in place.

## By hand in Studio

The worker prepares and records; the owner does everything in Studio. Do steps 1 to 3 first.
1. **Worker, when the owner is ready to start:** claim the film as in step 4, with `--by "owner, by hand"`, so no lane sends it meanwhile. Give him the film path, title, description, tags, `.srt`, cover, and both answers in words.
2. **The owner:** check it is the agreed channel, then upload that exact file. Studio may offer the file name as the title; paste ours.
3. **The owner sets, for each film:**
   - Made for kids and AI use: his recorded answers.
   - Notify subscribers: off, on the same form (F43).
   - Captions: Subtitles, Add language, English, Upload file, With timing, the `.srt`, Save (F44). Then the pack's recommended cover.
   - **Visibility: Save or publish, then Private. An adult's account starts on Public (F43).** Never Schedule: it goes public by itself.
4. **The owner reads back** from the Content page: Visibility says Private, right channel, and the link. If it is not Private, change it at once.
5. **Worker:** write `UPLOAD-RECEIPT.md` as in step 8, adding "uploaded by hand, read in Studio by the owner at TIME". The full film hash must be in it, or other packs will not see it. Leave the started mark.

If he changes his mind before uploading anything, close the marks as in "If it stopped halfway", 6.

## If it stopped halfway

Never send a second `POST`: it can make a second video. **No signed-in uploader? Go straight to 6.**
1. Ask: an empty `PUT` to the saved address, `Content-Length: 0`, `Content-Range: bytes */TOTAL`.
2. Success means it had finished. Take the id and go to step 6 (F42).
3. `308` with `Range: bytes=0-N`: `PUT` the rest from byte N+1 to the same address, with `Content-Length: TOTAL-N-1` and `Content-Range: bytes N+1-LAST/TOTAL`, sums worked out, where LAST is TOTAL-1. For N=999999 of 3000000: length 2000000, `bytes 1000000-2999999/3000000`. No `Range`: send from byte 0 (F35). Trust N, not a percentage on screen. Broken again? Back to 1.
4. 500, 502, 503, 504: wait 10 seconds, double it each time, stop after 6 tries (our limit) and report.
5. 401 or 403: keep the address, ask for sign-in, then go back to 1. Do not start a new upload.
6. 404 means the session expired (F42). No saved address, or no lane, leads here too. Send nothing, and:
   - Read the mark: time, sender, channel, hash. Confirm that sender has stopped, by asking its owner or lead. If nobody can say, treat it as running and wait. Do not stop it yourself.
   - Then ask the owner to open Studio **on the channel in the mark**, check the channel id, and look under Content for the title, Shorts and unfinished uploads included.
   - Found: he sets it to Private if it is not, and nobody sends it again. Record the id. Finish it by "By hand in Studio" from step 3.
   - Not found, right channel, sender stopped: the lead agrees in writing, renames both marks to end `-closed-DATE`, and it starts again at step 1 with a new yes. If any of the three is unsure, leave the marks.

Report: "not finished, N+1 of TOTAL bytes held at TIME, no id yet", or "marked started at TIME by WHO; arrival not confirmed; not resent".

## The two answers

| Question | How to choose |
|---|---|
| Made for kids? | The owner decides for each film. Never guess from the series name |
| AI disclosure? | Yes for realistic AI scenes (F08) and for AI-generated music (F33). Not needed for clearly unrealistic animation (F08) or the owner's own cloned voice (F33). An ordinary AI narrator is not addressed: if it could pass for a real person, propose yes |

**Pages disagree on kids.** The API page documents the field (F05); an undated help page says to use Studio for kids' films (F06). Send the field, read it back, and if it does not match, set it in Studio before anything goes public.

## Quota

Uploads have their own 100 a day; everything else shares 10,000 units, reset at midnight Pacific (F13). One film costs about 500: captions 400, listing captions 50 (F14), cover 50, reads 1 each (F15). So about 20 full films a day. Set your own lower cap, and count by hand if nothing enforces it. `quotaExceeded`: the project's allowance. Wait for the reset. Retrying costs units too. `uploadLimitExceeded`: the channel's own limit (F16). No number is published. Try once the next day.

## Traps

- **A sentence where true or false belongs.** Some packs say "Owner to confirm" in `ai_disclosure` (F31). That is a question for the owner, not a yes. Likewise, approval of a file with "private review" burned in does not cover a clean copy.
- **`publishAt` makes a private film public by itself**, a past time at once (F03). Google's sample body says `public` (F34); never copy it.
- **Sign-in:** `youtube.upload` can send (F27), but captions need `youtube.force-ssl` (F23), which also sends and reads (F26, F27). It dies after 7 days while the Google project is in Testing (F28).
- **`videos.update` wipes what you leave out**: description, tags, embedding (F25). Fix small things in Studio.
- Over 15 minutes needs a verified account (F11). Confirm, then add `--long-ok`. Check your uploader's own size limit too.

## Needs the owner's yes

The upload, private included. The channel. Both answers. Any sign-in or wider permission. Going public, unlisted or scheduled. Deleting or replacing a video. More quota.

## Prove it worked

`GET https://www.googleapis.com/youtube/v3/videos?part=snippet,status,processingDetails&id=ID`, signed in as the owner:
- [ ] `items` holds our id. An empty list means "cannot see it", not "private" (F26)
- [ ] `status.privacyStatus` is `private`, with no `status.publishAt`
- [ ] `snippet.channelId` is the agreed channel; title and description match the pack
- [ ] `status.selfDeclaredMadeForKids` matches the owner's answer
- [ ] AI answer never appears here (F07): take it from the upload's reply, or Studio
- [ ] `processingStatus` is `succeeded`. Check every 5 minutes for up to 2 hours (our limit). `failed`, `terminated` or still going: report and stop, do not resend
- [ ] After step 7: `captions.list` shows our track, and a person saw the cover in Studio

Say "uploaded, private, read back at TIME", or "sent, privacy not confirmed".

Sources: `references/facts.md`. Only the pre-flight has been run (F39); no upload was made with these steps, so try them first on a film that does not matter.
