<div align="center">

<img src="https://raw.githubusercontent.com/wiki/OpenUserJS/OpenUserJS.org/images/violentmonkey_icon.min.svg?sanitize=true" width="88" alt="Violentmonkey">

<h1>ViolentMonkey — AddDomain Fork</h1>

<p><b>Violentmonkey for Firefox on Android, with one-tap "add this site to my script", a touch-friendly popup and a cleaner editor.</b></p>

[![Build](https://img.shields.io/github/actions/workflow/status/BlazeFTL/ViolentMonkey_AddDomain/BuildFork.yml?branch=master&label=Build&logo=github&style=flat-square)](https://github.com/BlazeFTL/ViolentMonkey_AddDomain/actions)
[![Upstream](https://img.shields.io/badge/upstream-violentmonkey-7c3aed?style=flat-square&logo=github)](https://github.com/violentmonkey/violentmonkey)
[![Platform](https://img.shields.io/badge/Firefox-Android-FF6611?style=flat-square&logo=firefox-browser&logoColor=white)](https://addons.mozilla.org/firefox/addon/violentmonkey/)

</div>

---

## What is this?

[Violentmonkey](https://violentmonkey.github.io/) runs userscripts: small scripts that change how websites look or work. Each script has `@match` lines that say which sites it runs on. In upstream Violentmonkey you must edit those lines by hand, which is slow on a phone.

This fork keeps everything Violentmonkey does and adds:

- **Add a site to a script in one tap.** No header editing.
- **A better popup.** Search your scripts, bigger touch targets, clearer menus.
- **A better editor.** Find and replace panel, and fixes for copy and paste with Gboard.
- **A clean white look.** Rounded cards, light and dark mode.

It stays up to date. A daily job merges upstream changes and builds a new release.

---

## What this fork adds

| Area | What you get |
|---|---|
| **Add domain** | "+" button on every script, one-tap domain chips, shorthand in `@match`, `example.*` support |
| **Popup** | Script search with history, find-scripts links, enabled/total badge, command tree with icons, icon menus |
| **Editor** | Two-row header, find/replace panel, copy/paste/select-all fixes for mobile keyboards |
| **Look** | White theme, rounded cards, bigger tap targets on touch screens |
| **Build** | Readable (unminified) code, self-updating install |

---

## Add a domain to a script

Tap **+** on a script. It is in the popup script row and on each dashboard script card.

1. A box opens, pre-filled with `*.domain` of the site you are on.
2. Tap a chip to use another form:

   | Chip | Example | Saved as | Matches |
   |---|---|---|---|
   | `domain` | `example.com` | `*://example.com/*` | That exact host |
   | `*.domain` | `*.example.com` | `*://*.example.com/*` | The domain and all subdomains |
   | `domain.*` | `example.*` | `*://example.*/*` | Any ending: `.com`, `.net`, `.co.uk` |

3. Tap **OK**. The new line is added after the script's last `@match`, and a banner confirms it.

Details:

- **Duplicates:** if the pattern already exists, you get a note and nothing is written.
- **Dashboard:** the chips use the last tab you opened the popup on. **Current tab** re-fills the box from that tab.
- **Table view:** **+** opens a dialog with the same buttons.
- **Wildcard TLD:** upstream flags `example.*` as a bad pattern. This fork accepts it.

---

## Type shorthand in `@match`

In the editor, write short forms. They are expanded when you save, and the editor refreshes to show the result.

```js
// You type                           // After saving
// @match  example.com                // @match  *://*.example.com/*
// @match  example.com,xyz.*          // @match  *://*.example.com/*
                                      // @match  *://xyz.*/*
// @match  https://a.com/path/*       // @match  https://a.com/path/*   (unchanged)
```

Rules:

- Commas split one line into several `@match` lines.
- A bare host (`y.com`) becomes the subdomain form: `*://*.y.com/*`.
- A host with `*` in it (`xyz.*`, `*.y.com`) keeps it and is wrapped as `*://host/*`.
- A missing scheme becomes `*://`. A missing path becomes `/*`.
- Patterns that are already valid are left exactly as written.
- Only `@match` lines are changed.

---

## Popup upgrades

- **Search scripts.** Tap the magnifier in the top bar and type. A script is shown if its name contains all your words. Tap **X** to clear the text; tap it again to close search.
- **Search history.** Recent searches are saved on your device (up to 30). The newest four show first, **Show more** reveals the rest. Remove one entry with its **X**, or use **Clear all**.
- **Find more scripts.** A card with links to GreasyFork and OpenUserJS for the site you are on.
- **Group headers.** Headers such as "Matched scripts" are aligned and show an enabled / total badge. The header stays pinned while you scroll.
- **Script commands as a tree.** Commands that a script adds to the menu are drawn as a tree with connector lines. Each gets an icon picked from its name (settings, debug, donate, update, copy, download and more). The chevron on the right hides the names and leaves a row of icon buttons.
- **Bigger menus with icons.** The 3-dot menu on a script shows the script's name (first three words) and icon rows. **Remove** is red. The top-bar menu uses the same style.

---

## Editor upgrades

- **Two-row header.** Top row: script name, plus search, copy and paste buttons. Second row: tabs on the left, **Save**, **Save & Close** and **Close** on the right. The long `@require/@resource` tab is now just **Resources**, so **Close** is never pushed off screen.
- **Find and replace panel.** The search button opens a panel under the header with a match count, previous/next, a clear (X) button in each box, **Replace** and **Replace all**, regex and case toggles, and go-to-line.
- **Mobile keyboard fixes (Gboard and similar):**
  - Copy no longer includes line numbers.
  - Pasting several lines works. Before, it threw a `removeChild` error.
  - Cut and delete on a selection work.
  - "Select all" selects the whole script, not only the visible part.

---

## Look and feel

- White background with an indigo accent. Dark mode follows the system setting.
- Soft gray borders and light shadows instead of heavy outlines.
- Rounded inputs, buttons, menus, dialogs and toasts.
- **Popup:** scripts are rounded cards.
- **Dashboard:** one white header, pill-shaped search box, rounded script cards. Table view stays flat.
- **Settings:** each section is a rounded card with a light indigo title bar.
- **Touch screens only:** popup script rows are at least 52 px tall, names wrap to two lines, and action buttons are 38 px round targets.

Original text sizes are kept.

---

## Screenshots

<img width="702" height="1560" alt="Screenshot_20260626-151626_Spark Launcher" src="https://github.com/user-attachments/assets/d62fff25-34c4-43f9-ad6a-747c1446253e" />
<img width="702" height="1560" alt="Screenshot_20260626-153758_Spark Launcher" src="https://github.com/user-attachments/assets/43a6e2f1-449d-401c-8e6a-c4f11b890cb2" />
<img width="702" height="1560" alt="Screenshot_20260626-153833_Spark Launcher" src="https://github.com/user-attachments/assets/053938d8-c11f-4fd8-adcd-f7b83ae78d6c" />
<img width="702" height="1560" alt="Screenshot_20260626-153840_Spark Launcher" src="https://github.com/user-attachments/assets/8f332b42-0ec3-4bf7-b4c9-c652060130cd" />

---

## Installation

1. Open [**Releases**](../../releases) and pick the latest:
   - `V2.x.y` — stable build
   - `V2.x.y-Beta` — beta build (based on upstream beta)
2. Download the `.xpi` (or the `-Unsigned.zip`).
3. Install in Firefox:
   - **Permanent:** open the `.xpi`. Builds are unsigned, so set `xpinstall.signatures.required` to `false` in `about:config` first. This works on Nightly, Developer Edition and ESR.
   - **Temporary:** `about:debugging` → **Load Temporary Add-on** → pick any file inside the zip.

Installed builds check this repo for updates on their own.

---

## Publish to Greasy Fork

Every script card in the dashboard has an upload button. It opens a dialog that:

- checks the header against Greasy Fork's rules: `@name`, `@description`, `@version`, `@namespace`, `@match`/`@include`, `@license`, `// @key` spacing, header on the first line. **Fix header** adds what is missing and saves it to the local script.
- finds the script on your account: saved link from an earlier publish, install URL, exact name, then a similar name (trailing numbers ignored).
- asks before updating, and flags a name mismatch (rename or keep the Greasy Fork name) and a version mismatch (bump to the next version).
- opens Greasy Fork in a new tab and posts through its documented prefill form, using your own login. **Publish now** presses the post button for you. **Review on Greasy Fork** stops at the filled form.

No password or token is stored. If Greasy Fork shows a warning or a captcha, you finish it in the tab.

## How it is built

This is not a full copy of Violentmonkey. The repo is upstream plus five Python scripts. Each script edits the upstream source and adds new files. That keeps upstream merges easy.

| Script | What it adds |
|---|---|
| `apply_patches_addmatch.py` | "+" add-domain UI (popup and dashboard), shorthand expansion, `example.*` support, toasts, English strings, unit tests, unminified build, `update_url` |
| `apply_patches_material.py` | `material.css`: white theme, rounded cards, touch targets |
| `apply_patches_popup.py` | Popup search and history, find-scripts card, group header, command tree and icons, icon menus |
| `apply_patches_editor.py` | Two-row editor header, find/replace panel, Gboard copy/paste/select-all fixes, line numbers drawn outside the text |
| `apply_patches_greasyfork.py` | "Publish to Greasy Fork" button on every dashboard script card: header check and one-tap fix, publish new or update existing, name and version mismatch prompts |

Each edit looks for an exact piece of upstream code. If that code appears anywhere other than exactly once, the script stops with an error instead of patching the wrong place. When upstream changes, the build fails loudly, so nothing breaks silently.

### Build from source

```bash
git clone https://github.com/BlazeFTL/ViolentMonkey_AddDomain
cd ViolentMonkey_AddDomain
pnpm i

# run in this order, on a clean upstream tree
python3 apply_patches_addmatch.py
python3 apply_patches_material.py
python3 apply_patches_popup.py
python3 apply_patches_editor.py
python3 apply_patches_greasyfork.py

pnpm run ci    # lint + tests
pnpm build     # output → dist/
```

Set `FORK_UPDATE_URL` before `pnpm build` to write an `update_url` into the manifest.

---

## Workflows

| Workflow | Trigger | Does |
|---|---|---|
| `BuildFork.yml` | Manual (`create_release` option) | Apply the four patches → install → lint and test → build → upload artifact → optional release and `updates.json` |
| `sync-upstream.yml` | Daily, or manual | Merge upstream `master` (keeps this README on conflict), then start `BuildFork.yml` with a release |

Build details:

- **Version:** `<major>.<minor>.<beta>.<commit count>`, for example `2.50.2.1234`.
- **Release tag:** `V<package version>` for stable, `V<major.minor.beta>-Beta` for beta.
- **Assets:** `ViolentMonkey_AddDomain-V<version>.xpi` and `ViolentMonkey_AddDomain-V<…>-Unsigned.zip`.
- **Updates:** a release run force-pushes `updates.json` (with SHA-256) to the `updates` branch. Installed builds read it.

---

## Good to know

- Built for Firefox, mainly on Android. Builds are unsigned.
- New interface text is English only.
- Search history is stored in the popup's local storage, on your device only.

---

## Credits

Built on top of [violentmonkey/violentmonkey](https://github.com/violentmonkey/violentmonkey).
All original license terms apply — see [LICENSE](LICENSE).
