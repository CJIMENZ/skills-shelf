# Public release review

Run this checklist against the exact files selected for release.

- [ ] Read the complete list of paths and file contents. Include only the curated skills with their scripts and references, synthetic exercises, local validation, index, review notes and license.
- [ ] Verify that every character and note in an example is fictional. Check free text, scripts, fixtures and expected outputs for identifying details, credentials, environment-specific paths and private history.
- [ ] Follow each example skill from its index entry using only the supplied mock request. Apply its acceptance checks and at least one variation. The briefing must respect the selected IDs even if other cards are present.
- [ ] Run `python3 tests/check_examples.py` and `python3 tests/check_skills.py` from the repository root, and the self-test of any skill that has one. Open each local link. Confirm the public companion target or mark its publication as pending.
- [ ] Confirm that any skill able to upload, delete, spend or reach an account says so, asks first and starts with a dry run. Confirm the README names it. Check that dependency and license notes cover every distributed file.
- [ ] Compare the intended publication against the reviewed SHA-256 manifest before upload. Rebuild the manifest and review any changed files.
