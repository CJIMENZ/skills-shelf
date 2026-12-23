---
name: vercel-preview-then-promote
description: Put a site change on a Vercel address for review, send exactly the reviewed build live, take it back, and check environment settings by name without seeing a value. Covers the difference between promoting a preview (a new build with production settings) and promoting a staged production build (the same build). Use when a brief or the owner says preview link, staging, promote, "put up the one I looked at", roll back, undo the deploy, "I pushed but the site did not change", missing environment variable, or works on preview but not live. Skip for the ordinary merge of a reviewed branch, and for making database copies.
---

# Vercel: preview, promote, undo

Start local: the owner reviews the site on localhost, then it is pushed and deployed once, after his yes. Most changes need only that: a branch, a pull request and a merge.
Use this skill when localhost cannot show the thing (hosting settings, sign-in return addresses, a real phone away from home), when the exact build matters, or when something live must be undone.

## The one thing to get right
| | Preview | Staged production build |
|---|---|---|
| Made by | Pushing a non-production branch, or `vercel deploy` (F01) | Production branch with auto-assign off (F09), or `vercel deploy --prod --skip-domain` (F14) |
| Settings it carries | Preview | Production; testing it can change real data (F07) |
| What promote does | **Builds again**, with production settings (F05, F06) | Moves the domains to that same build, no rebuild (F08) |
| Is the live build the one he saw? | No. New build, different settings, and the same code only if nothing was pushed or merged since | Yes |

So "promote exactly what the owner approved" is only true for a staged production build. Never say it of a preview.

## Choose the route
| Need | Route |
|---|---|
| Localhost shows everything | Localhost, his yes, then push, pull request and merge as usual. Stop reading |
| Must be seen hosted, and preview settings point at test data | A: preview |
| The exact build must be approved, and clicking around is safe with real data | B: staged build |
| He already approved a preview and says "put exactly that live" | Tell him the live one must be a new build from the same code. Do "Same code" below, fill missing settings, then B, and get his yes to the staged ID |
| "I pushed but the site did not change" | The table under Undo |
| Both | A first for clicking, then B for a last look without writing anything |
| Live site is wrong now | Undo |

## Before you start
For an undo, do only 3 and 4 now. In 3, the live build is the broken one; your target is the good one before it.
1. Review on localhost first. Get the owner's yes for the push, and say in plain words what it does: "this puts a preview online" or "this builds the live version but does not switch to it".
2. Check the commit author: `git log -1 --format=%ae` must be an address linked to an account your Vercel team accepts. Compare it with the author of the last commit that deployed. On Pro a private-repository author must be a team member, and with Auto Approval on, an outside author with a Vercel account becomes a paid seat without a question (F30).
3. Write down the deployment that is live now (address and ID, from the dashboard's Deployments page, marked Current). That is your undo.
4. Confirm the folder is linked to the right project: `test -f .vercel/project.json && echo linked`. If it is not linked, stop and ask the lead. Do not let the CLI link or create one: a new project's very first deployment is always production (F02).
5. Compare setting names now (see "Environment settings"). The owner adds any name missing in Production **before** the merge or build, because a finished build never picks it up (F22).
6. Ask whether the project is rolled back or has auto-assign off (dashboard, project overview and Branch Tracking). If so, a merge alone will not go live (F09, F18).

**Same code.** Do this before every merge that follows an approval. Read the commit shown on the deployment he approved (approved on localhost: `git rev-parse HEAD` of the folder he looked at), then in the clone (if it is short, `git rev-parse <short>` gives the full one after the fetch):
```bash
git fetch origin
[ "$(git rev-parse origin/<branch>)" = "<approved-full-commit>" ] && echo "branch unchanged" || echo "BRANCH MOVED"
git merge-base --is-ancestor origin/main origin/<branch> && echo "has latest main" || echo "MAIN MOVED"
```
Either capital-letter answer means the merge would ship something he never saw. Update the branch, make a new preview and ask him again.
After the merge, fetch again: `git diff --quiet <approved-full-commit> <merge-commit> && echo same || echo DIFFERENT`. It must say same; this works for squash merges too.

In every command below, `<...>` is a deployment address or ID you copied, never the site's public domain (the one exception is the first check under "Prove it worked").

## Route A: preview
1. Push the branch and open the pull request. Do not merge.
2. Take the preview address from the pull request or the Deployments page, then run `vercel inspect <preview-address> --wait --timeout 5m`. Go on only if it says Ready and the target is preview. If the wait runs out, it is not ready.
3. Open it. With Standard Protection every address except the live domains is locked (F03), so the owner must be signed in to Vercel. A preview is only safe to click through if its settings point at test data; ask the lead whether they do, because the names alone cannot tell you. If nobody knows, look without writing. A shareable link opens it for **anyone** who has the link (F04), so making one needs his yes.
4. After his yes, and after "Same code" and the setting names pass, **merge the pull request**. This is the normal way: the live build comes from main, so code and site agree. It is a new build with production settings, so check the live page as if it were new.
5. Promote the preview itself (`vercel promote <preview-address>`) only if the owner wants that branch live without merging. It asks first, then makes a new production build (F12) and returns before that build is done (F13). Find the new deployment and inspect it with `--wait`. Main still lacks the change, so the next merge will replace it.

## Route B: staged build, then promote the same one
**Usual way.** In the project: Settings, Environments, Production, Branch Tracking, turn off "Auto-assign Custom Production Domains" (F09). This is a setting change, so the owner decides, once per project. After a rollback, skip this: builds already wait as Staged (F18). Then:

1. After his yes to build, and after "Same code" and the setting names pass, merge to main. The build waits as "Staged"; the live site does not move.
2. In Deployments, open the staged build. Check its commit is the merge commit, and that the merge matches the approved code (last line of "Same code"). Record its address and ID.
3. Look at it without writing anything: no forms, orders, sign-ups or uploads. It uses production settings (F07).
4. The owner says yes to **that ID**. If anything is built after this, his yes does not carry over.
5. Promote that ID:
   ```bash
   vercel inspect <staged-id>              # target must say production, status Ready
   vercel promote <staged-id>              # this is the publish; no question asked (F33)
   vercel promote status                   # run inside the linked folder
   ```
   If it asks to build a new deployment, you have a preview in hand. Answer no. If Rolling Releases is on, promote starts a gradual rollout (F08), so ask the lead first; the proof below will show mixed results until it reaches everyone.

**One-off way, setting left on.** In the linked folder, with `git status --short` empty and `git rev-parse HEAD` equal to the approved commit, `vercel deploy --prod --skip-domain` makes a staged build and leaves the domains alone (F14). Leaving out `--skip-domain` publishes at once. Merging the same code to main afterwards makes another build that goes live by itself, so prefer the usual way.

## Undo
Check the target first; a rollback is as instant as a promote. If there was more than one publish since the good version, the one just before is not the target. Pick by date and commit, read from the Deployments page. If the bad publish changed the database structure, ask the lead before rolling back.
```bash
vercel inspect <previous-live-id>          # production, Ready, and created on the date the owner means
vercel rollback <previous-live-id>         # acts at once in CLI 54.6.1: no question (F33)
vercel rollback status
```
The two "no question" notes come from reading the installed CLI's source, not from running it. Treat Enter as final.

- Same thing by dashboard: the Production Deployment tile, Instant Rollback. It shows the domains before you confirm, so prefer it when the owner is there.
- The target must have been live before. Pro can go back to any such build, Hobby only one step (F15), and only while Vercel keeps it: 30 days is the default on both (F20, F21).
- It brings back the old build with its old settings (F16) and its old scheduled jobs (F17). Do not expect it to restore database contents; plan that separately.
- **Afterwards new merges do not go live** (F18). This is the usual reason for "I pushed but the site did not change". Main still holds the bad change, so revert it there (`git revert` in a pull request) or the next promoted build brings it back. Let the revert or fix build, then promote that production build; this also turns auto-assign back on (F19).
- A setting added for the change can stay; the old build does not see it. Remove it only if the owner asks.
- No previous ID written down? The dashboard's Instant Rollback list shows the eligible ones; pick with the owner or the lead.
- If this project had auto-assign off on purpose, check the switch after that promote. The docs do not cover that case.
- A build that was live before cannot be promoted again; use rollback to return to it (F10).
- One job runs at a time. If a rollback is refused, wait and check status; after 3 minutes a stuck job stops blocking (F11).

**"I pushed but the site did not change."** Look at the newest rows in Deployments and match:

| What you see | Cause | Next |
|---|---|---|
| Newest is Preview | The push went to a side branch (F01) | Merge, after his yes |
| Newest production build is Staged | A rollback, or auto-assign off (F18, F09) | Check it, then route B from step 2 |
| Failed | The build broke | `vercel inspect <id> --logs`, fix, push again |
| No row for the commit | The author may not be accepted (F30), or it never reached the remote | Author check; `git fetch`, then look for it on `origin/main` |
| It is Current | The change is live | Reload signed out; look for the new words |

## Environment settings, by name only
- Start with the code, on the branch that will ship. Never search or open `.env` files.
  ```bash
  grep -rhoE "(process|import\.meta)\.env(\.|\[['\"])[A-Za-z_][A-Za-z0-9_]*" --include='*.'{ts,tsx,js,jsx,mjs,cjs,vue,svelte,astro} --exclude-dir={node_modules,.next,.git,.vercel,dist} . | sed -E "s/.*[.'\"]//" | sort -u
  grep -rnoE '\{[^}]*\} *= *(process|import\.meta)\.env' --include='*.'{ts,tsx,js,jsx,mjs,cjs} --exclude-dir={node_modules,.next} .
  ```
  The second line finds names unpacked in braces. Names read through a helper file or a package's own code are still missed; check the project's README and settings file.
- Then compare with Vercel. **No list command here is names-only.** `vercel env ls` shows the start of any plainly stored value (F32), and its JSON form gives readable values in full (F25). Ask the owner or the lead to read you the names, or, if the lead agrees, let only the first column through:
  ```bash
  vercel env ls production 2>/dev/null | awk '$1 ~ /^[A-Za-z_][A-Za-z0-9_]*$/ && $1!="name"{print $1}' | sort -u
  ```
  Repeat with `preview` and `development`. An empty result may mean an error, not "none set".
- Off limits: `vercel env pull`, `vercel env run`, `vercel pull`, and `vercel env ls` without the filter or with `--format json`. They fetch or show values (F27). In agent mode the CLI may suggest `env pull` as the next step; ignore it.
- A missing name or a wrong value: tell the owner the name and which environment. He types the value in the dashboard and picks Secret, which nobody can read back later (F24).
- A changed setting reaches only new deployments (F22). Rolling back or promoting a staged build made earlier will not pick it up; build again. With no code change, the dashboard's Redeploy does it (F35), on the row whose commit you want live. That is usually the current production row, but **after a rollback Current is the old code**: rebuild from the corrected commit instead, and check the new build's commit before promoting. Treat that as a publish: the docs do not say whether it waits as Staged.
- Works on preview, not live: compare names in both lists, and look for a branch-only preview value that overrides the general one (F23).

## Traps
- **Check your version first: `vercel --version`.** We used CLI 54.6.1; the docs describe newer ones (F31). `--environment` and `--git-branch` on `env` need 64.6.0 (F26). In the older one the environment is a plain word: `env ls preview`. For inspect use `--format=json`, not `--json`. Do not upgrade on your own.
- **`vercel help promote` and `vercel help rollback` were not help in 54.6.1.** They looked for deployments with those names in the real account (F34). Run no signed-in tool just to see its help; read the docs page.
- Never add `--yes` to promote. It skips the only warning that you are promoting a preview (F12).
- `vercel curl` can create a bypass secret in the project (F28). Use a signed-in browser.
- A sign-in page is not your site. Look for words that exist only in the new version.

## Needs the owner's yes
Any push, preview or staged build; each promote, naming the ID; a rollback, unless he gave a standing yes for emergencies; shareable links; any change to auto-assign, protection, members or environment settings.

## Prove it worked
1. `vercel inspect <the site's public domain>` shows the deployment ID you meant. After route B it equals the approved ID; after a preview promote it is a new ID.
2. Open the public address signed out, at desktop and phone width, and find the new words.
3. After an undo: the old version shows, and the log says "new merges are held until a promote".
4. Write in the job log: the ID before, the ID after, the time, the owner's words, and the undo command filled in.

Sources, dates and exact lines: `references/facts.md`.
