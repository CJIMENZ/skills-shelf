# Photos to Google Photos: what is known

This is not a finished lane. Only a 20-photo test was run; a full move was never run and needs the owner's yes. No photo tool ships with this skill.

What the test showed:

- All 20 were accepted, but a listing through rclone showed only 3. The listing shows only some of what an app added, so it cannot prove a photo arrived. Keep your own ledger from the upload log.
- Google Photos can return a compressed copy. **It never counts as the confirmed copy that allows a delete.** Keep the original in Drive.
- Two photos with the same name in one album: the second is skipped without a message.
- Deleting from an album does not delete the photo from the library.
- Dates were labelled UTC, so check a few photos around midnight.
- There is a daily limit of about 10,000 requests.
- Screenshots and anything private are left out until the owner says otherwise.

To put photo files in Drive and free the disk, use the ordinary file lane. It works on photos like any other file.
