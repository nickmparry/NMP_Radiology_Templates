# Reporting templates app

A single page for finding and copying report templates: five pinned
buttons, a search box that filters instantly, and a browsable folder
tree for everything else. Click any template to copy its text to the
clipboard. Dark theme throughout.

This version is fully self-contained: `docs/index.html` has every
template's text baked directly into the page - no server, no network
calls, no dependency on GitHub being reachable. That means it works by
double-clicking it in any browser, on any computer, completely offline
(a USB stick, a locked-down machine with no terminal access, no
Python required - nothing to run).

## Folder layout

- `templates/` - the actual template files, organised by modality. This
  is what you edit day to day. It lives in this Google Drive folder, so
  it stays editable from the Drive web app, mobile, or desktop sync,
  same as before.
- `app/config.json` - the 5 pinned buttons, and which modalities go in
  the left / right / bottom box.
- `build.py` - reads `templates/` and `app/config.json` and writes
  `docs/index.html`. Run it locally after editing templates:
  ```
  python3 build.py
  ```
- `docs/index.html` - the generated, self-contained app. This is what
  GitHub Pages serves, and what you copy onto a USB stick for offline
  use. Don't hand-edit it - it gets overwritten every build.
- `.github/workflows/build.yml` - a GitHub Action that reruns
  `build.py` automatically on every push, as a safety net for edits made
  directly on GitHub's website (where you can't run the local script).

## A note on Google Drive + git together

You asked for this to live in the Drive-synced folder, which works, but
worth knowing upfront: git and continuously-syncing cloud folders don't
always get along. Git writes lots of small files very quickly during
commits, and Drive's sync engine can occasionally lock a file mid-write
or - in rarer cases - create a conflicted duplicate copy, which can
corrupt the `.git` folder's internals. If your version of Google Drive
for desktop lets you exclude a specific subfolder from syncing, excluding
just `.git` (while keeping `templates/`, `app/`, `docs/`, etc. syncing
normally) removes that risk entirely. If you hit strange git errors
that a normal `git status` / `git fsck` can't explain, that's the first
thing to check.

## Try it immediately (no setup needed)

`docs/index.html` already works right now - open it directly in a
browser (double-click it) and the whole app runs, pinned buttons,
search, copy-to-clipboard, everything. This is the same file you'd copy
to a USB stick.

## One-time GitHub setup (for access from any computer online)

1. **Create a GitHub repo.** github.com → New repository. Set it to
   **Public** (a private repo needs a paid plan to publish Pages).
2. **Push this folder to it:**
   ```
   git init
   git add .
   git commit -m "Initial templates app"
   git branch -M main
   git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPO.git
   git push -u origin main
   ```
3. **Enable GitHub Pages.** Repo → Settings → Pages → Source: Deploy
   from a branch → branch `main`, folder `/docs`. Save.
4. **Visit the site.** The Pages URL appears on that same Settings page,
   usually `https://YOUR_USERNAME.github.io/YOUR_REPO/`. Takes about a
   minute to go live after the first push.

From then on, that URL works from any browser, any computer, with
internet access. The USB / offline copy is just `docs/index.html`
grabbed from this folder (or downloaded from the repo) whenever you want
to refresh it.

## Day-to-day: adding or editing a template

1. Add or edit a `.md` file under `templates/<Modality>/<Subcategory>/`,
   same as before - name it `NN_Template_Name.md`, the app strips the
   number and turns underscores into spaces for display.
2. Run `python3 build.py` locally to refresh `docs/index.html` right
   away (so you can copy it to a USB stick immediately, or just use it
   locally without waiting).
3. Commit and push. The GitHub Action rebuilds it again server-side as a
   backup, in case you skip step 2 or edited the file on GitHub's
   website instead.

If you add a whole new modality/category, also add it to
`"columns"` in `app/config.json` (which box it appears in) and
`"categoryColors"` (pick from: amber, blue, green, red, purple, gray).

## Changing pinned buttons or box layout

Edit `app/config.json` - `"pinned"` for the 5 quick-access buttons,
`"columns"` for which modalities appear in which box. Then run
`python3 build.py` (or push and let the Action do it).

## Troubleshooting

- **`docs/index.html` looks out of date** - you edited templates but
  forgot to run `python3 build.py` (or the push hasn't finished
  rebuilding yet - check the Actions tab on GitHub).
- **GitHub Pages shows a 404** - double check Settings → Pages is set to
  branch `main`, folder `/docs`, and that `docs/index.html` exists in
  the repo (the Action needs to have run at least once).
- **Odd git errors / missing files after a while** - see the Drive +
  git note above; consider excluding `.git` from Drive sync.
