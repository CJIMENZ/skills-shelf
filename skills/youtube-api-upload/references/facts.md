# Facts behind youtube-api-upload

Each line: the fact in our words, where it was read, and when. Pages change: read the page again before you rely on a line.

## Privacy
- **F01** If status.privacyStatus is left out of an upload, the video is public. No body field is required, so nothing warns you. [page](https://developers.google.com/youtube/v3/docs/videos/insert) read 2026-12-23
- **F02** Since November 2 2026 uploads from unverified API projects are no longer held private; a missing privacy value gives public, though some account settings may make it private. [page](https://developers.google.com/youtube/v3/revision_history) read 2026-12-23
- **F03** publishAt publishes a never-published private video at that time; a time in the past publishes at once. [page](https://developers.google.com/youtube/v3/docs/videos) read 2026-12-23
- **F34** Google's sample resumable request uses category 22 and privacyStatus public. [page](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) read 2026-12-23

## Declarations
- **F05** selfDeclaredMadeForKids can be set on insert or update, and comes back from videos.list only to the authorised channel owner. [page](https://developers.google.com/youtube/v3/docs/videos) read 2026-12-23
- **F06** An undated help page says the audience setting is not yet in the API and to use Studio for made-for-kids uploads. [page](https://support.google.com/youtube/answer/9527654) read 2026-12-23
- **F07** containsSyntheticMedia declares realistic altered or synthetic content. Write responses echo it; videos.list never returns it. [page](https://developers.google.com/youtube/v3/docs/videos) read 2026-12-23
- **F08** Realistic AI content and meaningful changes need disclosure; clearly unrealistic content and minor edits do not. [page](https://support.google.com/youtube/answer/14328491) read 2026-12-23
- **F33** AI-generated music needs disclosure, above all when it is the main focus; cloning your own voice for a voice over does not. [page](https://support.google.com/youtube/answer/14328491) read 2026-12-23

## Limits
- **F11** Uploads over 15 minutes need a verified account; the ceiling is 256 GB or 12 hours, whichever is less. [page](https://support.google.com/youtube/answer/71673) read 2026-12-23
- **F12** notifySubscribers is true unless the request says false. [page](https://developers.google.com/youtube/v3/docs/videos/insert) read 2026-12-23
- **F41** Title up to 100 characters, description 5,000, no angle brackets in either. Tags share 500 characters, counting separators and 2 extra for a tag with a space; overlong, single-character and repeated tags vanish without an error. [page](https://developers.google.com/youtube/v3/docs/videos) read 2026-12-23

## Quota
- **F13** Default allowance: 100 uploads a day in their own bucket, plus 10,000 units a day for everything except search and upload; reset at midnight Pacific. [page](https://developers.google.com/youtube/v3/determine_quota_cost) read 2026-12-23
- **F14** captions.list costs 50 units and captions.insert costs 400. [page](https://developers.google.com/youtube/v3/determine_quota_cost) read 2026-12-23
- **F15** thumbnails.set costs 50 units, videos.list 1, videos.update 50. [page](https://developers.google.com/youtube/v3/determine_quota_cost) read 2026-12-23
- **F16** uploadLimitExceeded means the channel's own daily limit, which is separate from the project's API quota. [page](https://developers.google.com/youtube/v3/docs/errors) read 2026-12-23

## Resume
- **F18** Starting a resumable upload returns the session address in the Location header. [page](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) read 2026-12-23
- **F35** Range counts from 0 and is absent if nothing arrived. Resume at exactly one after its last number, with Content-Length for the bytes left and Content-Range naming first byte, last byte and total. [page](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) read 2026-12-23
- **F42** An empty PUT with Content-Range bytes */TOTAL asks how far it got: 308 means unfinished, a finished upload repeats its original answer. 500, 502, 503 and 504 can be resumed with growing waits; an expired session gives 404 and means starting again. [page](https://developers.google.com/youtube/v3/guides/using_resumable_upload_protocol) read 2026-12-23

## Dressing
- **F22** A caption upload needs a timed file up to 20 MiB, with videoId, language and name in the snippet. [page](https://developers.google.com/youtube/v3/docs/captions/insert) read 2026-12-23
- **F23** captions.insert accepts only the youtube.force-ssl or youtubepartner scope. [page](https://developers.google.com/youtube/v3/docs/captions/insert) read 2026-12-23
- **F25** videos.update clears an omitted description and tags and turns off embedding when a part is resent incomplete. [page](https://developers.google.com/youtube/v3/docs/videos/update) read 2026-12-23
- **F36** Plain .srt in UTF-8 without styling is an accepted caption file; .vtt is accepted too. [page](https://support.google.com/youtube/answer/2734698) read 2026-12-23
- **F37** Google's machine-readable API description says the caption upload address takes a multipart request. [page](https://www.googleapis.com/discovery/v1/apis/youtube/v3/rest) read 2026-12-23
- **F38** A cover is sent as the raw bytes of a JPEG or PNG with no JSON body, up to 50 MiB (2 MiB for Movies category); for a Short, only after processingStatus is succeeded. [page](https://developers.google.com/youtube/v3/docs/thumbnails/set) read 2026-12-23

## Sign-in and read-back
- **F26** Reading a private video needs the owner's sign-in; an id you cannot see is simply missing from items. The youtube.force-ssl scope can read. [page](https://developers.google.com/youtube/v3/docs/videos/list) read 2026-12-23
- **F27** videos.insert accepts youtube.force-ssl as well as the narrower youtube.upload. [page](https://developers.google.com/youtube/v3/docs/videos/insert) read 2026-12-23
- **F28** While a Google project's consent screen is in Testing, its refresh token dies after 7 days. [page](https://developers.google.com/identity/protocols/oauth2) read 2026-12-23

## Our own tests
- **F31** Some packs hold a sentence, not true or false, in ai_disclosure, and null in visibility. (our own reading, one Mac) read 2026-12-23
- **F39** Tested December 23 2026 on scratch copies of real packs: refuses bad privacy, publishAt, undeclared answers, words that differ from the pack, a wrong film hash, and a film marked in another pack; of six claims started together from two packs exactly one won. (our own reading, one Mac) read 2026-12-23

## By hand in Studio
- **F43** In Studio the default visibility for an adult's account is public. The upload form also holds the AI disclosure and the subscriber notification choice. Closing it before visibility is chosen leaves the film private; Schedule publishes it later. [page](https://support.google.com/youtube/answer/57407) read 2026-12-23
- **F44** Captions in Studio: Subtitles, the film, Add language, Add, Upload file, With timing, Save. [page](https://support.google.com/youtube/answer/2734796) read 2026-12-23
