# Facts behind vercel-preview-then-promote

Each line: the fact in our words, where it was read, and when. Pages change: read the page again before you rely on a line.

## Preview
- **F01** A push to any branch other than the production branch, or a CLI deploy without the prod flag, makes a preview by default [page](https://vercel.com/docs/deployments/environments) read 2026-12-23
- **F02** The very first deployment of a new project is always a production one, whatever branch or flag was used [page](https://vercel.com/docs/deployments/environments) read 2026-12-23
- **F03** Standard Protection is recommended and covers every address except the production domains [page](https://vercel.com/docs/deployment-protection) read 2026-12-23
- **F04** A shareable link lets a person outside the account open a protected deployment through a query string; choosing it means anyone with the link gets in [page](https://vercel.com/docs/deployment-protection/methods-to-bypass-deployment-protection/sharable-links) read 2026-12-23
- **F28** vercel curl finds or creates a protection bypass token in the project's settings [page](https://vercel.com/docs/cli/curl) read 2026-12-23
- **F30** On Pro, the author of a private-repository commit must be a team member; with Auto Approval an outside author who has a Vercel account becomes a paid seat with no confirmation [page](https://vercel.com/docs/git) read 2026-12-23

## Promote
- **F05** When a preview is promoted, its variables switch from the preview set to the production set; preview values cannot be used in production [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F06** Promoting a preview is a complete rebuild that creates a new production build [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F07** A staged production build has its own address and uses production variables, so testing it can read or change production data [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F08** Promoting a staged build moves the production domains to that tested build with no rebuild; with Rolling Releases on (Pro or Enterprise) it starts a gradual rollout instead [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F09** Turning off Auto-assign Custom Production Domains, under Environments, Production, Branch Tracking, makes later production-branch builds wait for a manual promotion [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F10** A deployment that was promoted before cannot be promoted again; going back to it is a rollback [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F11** Only one promotion or rollback job runs per project; a different promotion supersedes the running one, and new rollbacks are refused until it ends or goes stale after 3 minutes [page](https://vercel.com/docs/deployments/promoting-a-deployment) read 2026-12-23
- **F12** On the CLI, promoting a preview asks for confirmation because it makes a new production deployment; the yes option skips that question [page](https://vercel.com/docs/cli/promote) read 2026-12-23
- **F13** Promoting a preview returns before the new build finishes, whatever the timeout; wait on the new deployment with inspect [page](https://vercel.com/docs/cli/promote) read 2026-12-23
- **F14** The skip-domain option must go with prod, overrides the project's auto-assign setting, and leaves the domains where they are until a later promote [page](https://vercel.com/docs/cli/deploy) read 2026-12-23

## Undo
- **F15** Pro and Enterprise can roll back to any deployment that once served a production domain, Hobby only to the one before; ordinary previews are not eligible [page](https://vercel.com/docs/instant-rollback) read 2026-12-23
- **F16** A rollback returns to an earlier build and does not pick up variables changed in settings since [page](https://vercel.com/docs/instant-rollback) read 2026-12-23
- **F17** A rollback brings back the cron job definitions of the target deployment [page](https://vercel.com/docs/instant-rollback) read 2026-12-23
- **F18** After a rollback, automatic domain assignment is off, so new pushes to the production branch do not go live [page](https://vercel.com/docs/instant-rollback) read 2026-12-23
- **F19** Promoting a deployment after a rollback, by dashboard or CLI, turns automatic domain assignment back on [page](https://vercel.com/docs/instant-rollback) read 2026-12-23
- **F20** A rollback target exists only while Vercel keeps that deployment; deleting it, by hand or by retention policy, removes the option [page](https://vercel.com/docs/instant-rollback) read 2026-12-23
- **F21** Default retention on Hobby and Pro is 30 days for every kind of deployment unless a custom policy is set [page](https://vercel.com/docs/deployment-retention) read 2026-12-23

## Settings
- **F22** A changed variable needs a redeploy in that environment; existing deployments keep the old value even when read at run time [page](https://vercel.com/docs/environment-variables) read 2026-12-23
- **F23** A variable set for one preview branch overrides the general preview variable of the same name [page](https://vercel.com/docs/environment-variables) read 2026-12-23
- **F24** Config values stay readable to members with access; Secret values cannot be read back after saving [page](https://vercel.com/docs/environment-variables/sensitive-environment-variables) read 2026-12-23
- **F25** The JSON form of the variable list includes readable values [page](https://vercel.com/docs/cli/env) read 2026-12-23
- **F26** The environment and git-branch options of env add, list, remove and update need CLI 64.6.0 or later [page](https://vercel.com/docs/cli/env) read 2026-12-23
- **F27** env pull writes values to a file, and env run fetches values and hands them to a command [page](https://vercel.com/docs/cli/env) read 2026-12-23
- **F35** The dashboard can redeploy a chosen deployment from its row menu, and changed environment variables are a listed reason to do so [page](https://vercel.com/docs/deployments/managing-deployments) read 2026-12-23

## CLI
- **F31** The CLI we used is 54.6.1 (vercel --version, 2026-12-23), older than the docs, which name options from 64.6.0 and 69.0.0 (read in the installed copy: `vercel/dist/version.mjs`) read 2026-12-23
- **F32** In 54.6.1 the plain variable list shows up to 19 characters of any value stored as plain, and says Encrypted for others; its JSON form gives whole plain values. Read in the source, not run (read in the installed copy: `vercel/dist/commands/env/index.js`) read 2026-12-23
- **F33** In 54.6.1 rollback sends the request at once with no question; promote asks only when the target is not a production deployment. Read in the source, not run (read in the installed copy: `vercel/dist/commands-bulk.js`) read 2026-12-23
- **F34** On 2026-12-23 'vercel help promote' and 'vercel help rollback' did not show help: they looked up deployments named promote and rollback in the account and failed. 'vercel help curl' began a project-link step and stopped for confirmation (read in the installed copy: `vercel/dist/index.js`) read 2026-12-23
