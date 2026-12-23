# Owner-only steps by goal type

Workers prepare each step up to the owner's click and list it in OWNER-QUEUE.md (ordered, with what to check first and what is parked behind it). Nothing here is done by a worker or the head, even if a worker asks.

## Installs: always asked separately
A numbered list in the intake message, one line each: what, where (project-local, user-level, system), size, how to undo. Each needs a yes by name; a general "yes" approves no install. Includes the lean worker types, package managers, runtimes, IDEs and simulators, models, project-local `npm`/`pip` packages beyond what a contract lists, and anything needing admin (never by a worker). A brief may only list installs already approved by name.

## By goal type
| Goal | Owner-only steps |
|---|---|
| Any | Sign-ins, accepting terms or licences, purchases and any spending, deletions outside the enterprise folders, changing settings, sharing any file or link, exposing a local server beyond `127.0.0.1`. |
| App (mobile) | Developer account enrolment and fee; signing certificates and provisioning; registering the bundle ID; creating the store app record; privacy and age-rating answers; uploading builds; beta-tester invites; store submission; in-app purchase or payment setup. Screenshots use fixture accounts and fake data, never real personal data. |
| App or site (web) | Buying a domain; DNS changes; hosting or cloud accounts; deploys to any public URL; payment provider setup; analytics or crash-report keys; sending email from the product. |
| Report, slides, spreadsheet | Nothing is sent, shared, uploaded or posted, including cloud-document links. Paywalled sources need the owner's sign-in or purchase. Interviews or surveys of real people are the owner's call. |
| Video, audio, images | Nothing is published or uploaded, including private or unlisted links. Licensed music, fonts, stock or models are purchases. Likeness or voice of a real person needs the owner's confirmation of rights. |
| Data pipeline | Production credentials; any write to a production system; scheduled jobs that run unattended. |
| Earning goal | Outreach, ads, listings, sign-ups and launches; see finance-and-earning.md. |

## Added in v1.5

- **Options before the irreversible click.** An engine installer began with default options the instant the owner accepted the licence, before options could be set. Settle the options decision (path, components, size) in the install list first, and tell the owner exactly which click starts the install.
- **Keep owner-only steps with the owner, one short message each.** Sign-ins, licence and agreement acceptance and per-deletion confirmation were prepared by workers to the click and each cost the owner one short message. Never do them for the owner.
