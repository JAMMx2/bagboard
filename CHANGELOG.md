# Changelog

## 1.5.0 — 2026-12-20

### Changed
- **New look.** Sharper corners, no pill shapes, hairline borders, sections grouped into cards, monospace numbers, and a calmer dark palette with one green accent.
- Line icons (inline SVG) replace the text symbols in the header, bottom bar, search and empty states.
- Home screen: goal, money and coach sit in their own cards; Rapid dial and Use on your phone share one row.
- Visible keyboard focus on buttons and fields; reduced-motion setting is respected.

No change to data, sync or features.

## 1.4.1 — 2026-12

- **Mac download fixed.** The README linked the Mac launcher on its own, and a browser saves a single downloaded file without permission to run, so double-clicking it failed. Mac users now download `BagBoard.zip`, which keeps the launcher runnable. The release also has a fresh `BagBoard.bat`, `BagBoard.zip` and `BagBoard-Installer.ps1` (the previous release download was still v1.2.0 from July).
- **QR code on the pairing screen.** Pair your phone now shows a QR code for the computer's address, so you point the phone's camera at the screen instead of typing `192.168.1.20:8753`. The address is still shown underneath. The code is drawn by BagBoard itself (no library, nothing loaded from the internet) and is checked in `tests/test_qr.py` against an independent decoder at every size it can produce.

## 1.4.0 — 2026-12

BagBoard is a dial CRM for any business that works a phone list. Nothing in it assumes an industry.

- **Client profiles.** Every lead has a profile: email, other phone, job title, address, city, state, ZIP, birthday, website, best time to reach, plus **your own fields** (any label you like, up to 40 per lead). The profile shows on the lead view and on the dial screen, and **Add a detail** saves what you learn mid-call. Search covers profile text; CSV export includes it.
- **CSV import builds the profile.** Email, address, birthday and similar columns land in the profile. Any other named column becomes one of the lead's own fields instead of being pushed into a note. BagBoard's own export re-imports cleanly, including appointment and follow-up times.
- **Import fixes** (each one reproduced on 1.3.0 before fixing):
  - A Google Contacts export (`Phone 1 - Value`) no longer turns the phone number into a billion-dollar deal value.
  - A date such as `2024-01-15` is never read as money.
  - A `Last Dispo` (or `Last Contact`, `Last Call`) column is no longer mistaken for the last name.
  - `Smith, John` imports as John Smith.
  - `Company Name` is no longer mistaken for a person's name.
- **Phone dialing: Auto-call next lead.** In a Power Session on a phone, each new lead starts its own call. The phone asks and you press Call; when you come back, the outcome buttons are in view; tap one and the next lead dials. It will not auto-dial a lead outside your calling hours, and it stands down when you choose to send the follow-up text. Switch it off on the dial screen (the setting is per device).
- **Phone sync no longer loses work.** Before, each device overwrote the shared list with its own copy, so a computer import could vanish when the phone logged a call (reproduced in `tests/test_sync.py` against 1.3.0). Now the two copies are merged: newest change to a lead wins, call logs are combined, deletes and undos stick on both devices, a settings edit is not reverted by the other device, and a device that was offline merges its work when it reconnects.
- **Pairing you can see.** A phone that opens the computer's address is told it is linked. If the computer is closed or out of reach, the phone says so and keeps working; everything is saved on the phone and syncs when the computer is back. If BagBoard is restarted on the computer, open pages relink by themselves (before, they kept a dead link and silently stopped syncing).
- **Mac support.** `server.rb` and `Start-BagBoard-Mac.command` (from PR #1) give Macs the same local server and phone sync as Windows.
- **Removed: call scripts.** The script panel on the dial screen and the script editor in Settings are gone; the profile takes that space. Script text already saved in your data is left untouched.
- **Data version 4.** Older data and backups upgrade in place.
- **Developer:** `tools/build-bat.py` rebuilds `BagBoard.bat` from `index.html`; `tests/` holds browser tests for import, profiles, auto-call, two-device sync and phone pairing.

Not in this release: the per-source stats and calendar (.ics) export from the August branch (PR #2). This release has not been run on a real Windows PC, Mac or iPhone; see the PR notes.

## 1.3.0 — 2026-10

- **Undo.** Every outcome, skip, delete, stage move, tag change, import, de-dupe, restore and erase now shows an **Undo** button (or press **Ctrl/Cmd+Z**). Undoing inside a session also steps the session back to that lead.
- **Local time & calling hours.** BagBoard reads the lead's area code (US + DC) to show their **local time and state** on the dial screen, Rapid Dial and the lead view. Leads outside your calling window (Settings -> default 8 AM–9 PM, lead's time) are flagged and drop to the bottom of the queue. New **"Call now"** filter and **State** filter/sort on the Leads screen.
- **Callback scheduling.** Logging a **Callback** in a Power Session asks *when* — In 1 hr / 3 hrs / Tomorrow 9 AM / 2 PM / 2 days / next week, or an exact date & time. A **Callback** button on the lead view does the same. **Next follow-up** is now editable on the lead form.
- **"Due now" queue.** The dashboard shows how many callbacks/follow-ups are due this minute with a **Call these** button that runs a session on just those leads.
- **Tags & segments.** Tag leads (comma-separated on the form, or **Tag** in bulk-select). Filter by tag, search `#tag`, and tags ride along in CSV import (a `tags`/`labels`/`segment` column) and export.
- **Call scripts.** Four editable scripts (opening, callback, appointment, quoted) with the same `{first} {agent} {product}` tokens as texts, shown on the dial screen for the lead's stage; collapsible.
- **Keyboard power dialing** in Power Session: **1–9, 0** log the outcome in that position, **C** copies the number, **N** jumps to the note, **S** skips without logging, **Esc** ends. A **Skip** button was added too (there was no way to pass on a lead without logging a dial).
- **Accessible sheets.** Every bottom sheet is now a real dialog (`role="dialog"`, `aria-modal`, labelled), focus moves in on open and back to the opener on close, **Tab** is trapped inside, **Esc** closes.
- **Data versioning.** Saved data carries a schema version (`v: 3`) and runs through `migrate()` on load/restore, so older backups upgrade in place and a backup from a newer BagBoard warns instead of silently dropping fields.
- **Smarter CSV.** Import now maps a `stage`/`status` column ("Appointment Set", "Closed", "DNC"…) onto the pipeline and a tags column onto tags. Export adds `state`, `tags`, `lastContact`, `dials` and the lead's notes.
- **Daily stats export** (Stats -> CSV): one row per day with dials, contacts, contact rate, appts, closes and banked.
- **Fixes.** Pressing an outcome twice in quick succession no longer logs two outcomes for the same lead; "best day" personal best is now tracked as you dial (it was never updated); the session note box no longer renders as a white block; Rapid Dial keys no longer fire while a panel is open or while typing.

## 1.2.0 — 2026-07

- **Add notes anywhere.** A note box right on the dial screen and the lead view — no digging through menus.
- **Full call & note memory.** Each lead shows a timeline of every dial, its outcome, and every note, newest first.
- **One-tap quick texts.** Fire the right follow-up (voicemail, callback, appt, quote, thanks) straight from the dialer.
- **Bigger wins.** Confetti and a punchy moment when you close or set an appointment, plus "on fire" streak call-outs.


- **Dial from your phone (pairing).** Run the launcher, share on Wi-Fi, open the address on your phone, and dial the SAME leads from your phone with your own number — outcomes sync both ways.
- **Shared database.** The Windows launcher now stores leads in a local file (`%USERPROFILE%\BagBoard-data.json`) and serves a token-gated `/api/state` endpoint, so the computer and phone share one live list (and data survives a browser-cache wipe). Opening `index.html` as a plain file remains the offline, per-device mode.
- **Pair-your-phone screen** with an optional "number you dial from" field.
- **Smarter CSV import.** Auto-detects the name, phone and other columns from almost any CRM export, ignores decoy columns (policy numbers, dates, emails, disposition tags like "YES"/"WARM"), strips `+1` and formatting, de-dupes, preserves any unmapped columns and a Notes/Comments column into each lead's Notes (nothing is dropped), and reports how many rows were skipped.
- Security & docs updated for the LAN sync posture (trusted networks only).

## 1.0.1 — 2026-07-01

- **Shared-address awareness:** BagBoard now shows a banner when you're running off a shared Wi-Fi
  address (where your leads are actually saved), so data doesn't appear to "vanish" if that address
  later changes.
- **Backup reminder:** a gentle, dismissible nudge when a backup is due, plus your last-backup time
  and where your data is stored, shown in Settings -> Data.
- **Launcher:** clearer startup output (firewall prompt, guest-Wi-Fi client-isolation note, and a
  reminder that only the app is shared, not the data). Re-running while it's already open now just
  reopens it instead of erroring.
- **Docs:** new "Multiple people / same Wi-Fi" guidance in the README and setup guide.

## 1.0.0 — 2026-06-30

First public release.

- Single-file, offline call CRM. Data stored in localStorage; no backend, no accounts, no fees.
- Power Session dialer with prioritized queue; hand-dial friendly (tap-to-call on phones, copy-number on desktop).
- **Rapid Dial** mode: blitz the whole list — big number, tap to copy, Spacebar for next, keys 1-5 for quick outcomes, and optional hands-free auto-advance (1-4s).
- Lead pipeline: stages, scheduled follow-ups, notes; search, sort, filter, multi-select, de-dupe.
- Agenda view (overdue / today / upcoming) and an appointment field on leads.
- Stats: contact & appointment rates, 7-day dials-vs-contacts chart, pipeline by stage, personal bests, and a rank.
- Engagement: daily-goal ring, day streak, in-session momentum meter, milestone moments.
- Synthesized (Web Audio) sound cues with an on/off toggle — no audio files.
- CSV import (paste or file), CSV export, JSON backup/restore.
- One-file **BagBoard.bat** double-click launcher (contains the whole app; no unzip, no install, no admin) plus a PowerShell server for running from source.
- Private by default (localhost only); opt in at startup to share on your Wi-Fi so others on the same network can open it.
