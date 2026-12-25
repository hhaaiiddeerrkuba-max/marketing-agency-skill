# First run and «Find the setup»

A skill cannot run code the moment it is installed. So the setup runs **the first time the user uses the skill**, once, and its result is saved to the user's own Google Drive. Every later call (any new chat) finds it and uses it automatically.

Constants: folder title **`Marketing Agency Studio`** (the brand name may follow: `Marketing Agency Studio — <brand>`). Files inside: `identity-card.md`, `assets-index.md`, subfolders `Fonts`, `Logo`, `Images`, `References`, `Outputs`.

## 0. A card in the user's message (any platform, any time)
If the user's message (or an attached text/.md/.txt file) contains a block starting with `=== VISUAL IDENTITY ===`, that is a card from the skill's identity page (`assets/identity-system.html`). Use it as the setup input: import it with the rules in `identity-system.md` section 0, show a 5-line summary, ask only for what a card cannot hold (tone and spelling, allowed facts, forbidden things, logo, signature line) in one batch, then save per section 2 Step 6. Never rerun the full interview. If a saved card already exists, a newly pasted card is a **proposed change**: show the difference and wait for a yes (section 3). A card pasted in a brand-new chat with no storage still works for that chat; remind once how to keep it.

## 1. Find the setup (every call, silent)
1. Are Google Drive tools available (a search/read/create-file tool of a Drive connector)? 
   - **Yes:** search Drive for a folder whose title contains `Marketing Agency Studio`. Found → read `identity-card.md` and `assets-index.md` from it (read/download the file content). Use them. Not found → go to section 2.
   - **No:** run SearchMcpRegistry with keywords like ["google drive", "files"], then SuggestConnectors so the user sees the one-click option; say in one line why («حتى تنحفظ هويتك مرة وحدة وتنقرا تلقائياً»). If the user declines or it is not possible, use **local mode** (section 5).
2. If the Projects tool is available and the conversation is inside a claude.ai Project, also look for a doc `marketing-agency/identity-card.md` there (secondary copy). Prefer Drive when both exist.
2b. In a Project that has a folder of creative docs instead of a card (for example a `VISUAL_IDENTITY.md`), read those docs and use them as the saved identity. Newer dated decisions win over older ones. Do not run the setup.
3. If the saved card holds several projects, follow SKILL.md section C («Projects»): take the one named, or ask which. A saved card is read silently. Never repeat the interview for what is saved. If the card is missing a field a recipe needs, ask only for that field and offer to add it.

## 1c. The first message after installing
The order is always: skill → identity page → card → content. The user installs once, then writes the start phrase or any request.
1. Look for a saved identity (section 1), silently, in Drive or the project only if such a tool is already connected. Do not stop to ask for a connection here.
2. Found → «هويتك جاهزة: <name>. شنو تريد نسوي؟» and stop.
3. Not found → give the page **in this same reply** (Step 1b): the user's own artifact; if that fails, the file; if that fails, the five questions in the chat. The user never leaves without a way to choose. Do not ask first, do not show the menu, do not start the Drive step yet.
4. Reply with at most four short lines: what the page is, «اضغط الصورة اللي تعجبك وانسخ البطاقة والصقها هنا», that colours and font are under «ألواني وخطي», and that text work (hooks, scripts, captions) can start now without it.
5. Card pasted → import it (section 0), then offer to save it (Steps 2, 3 and 6), then ask «شنو أول محتوى تريده؟». If they already asked for something, go straight back to that request instead.
If the first message is a request, do not lose it: words-only work is done at once; designed work gets the page or «كمل بألوان جاهزة».

## 2. First run (once)
Do the steps in order. Keep each message short, in the user's dialect.

**Step 1: welcome + credit (one short card).** Say what the skill is: a studio that makes videos, scripts, images and ads in the user's own identity; that it is made by Haider (instagram.com/haiderkubbba); that the setup takes a few minutes and happens once; that the easiest way is the **identity page** (one offline page where they press a picture they like, pick colours and font, then copy a card and paste it here; offer it per `identity-system.md` section 0), or they can answer a few short questions instead; and that their finished images and videos come out clean, with no watermark and no one else's account on them.

**Step 1b: give the identity page.** If an Artifact tool exists, publish `assets/identity-system.html` as the user's own private artifact, straight from the file on disk as `index.html` (one self-contained file, about 9 MB; publish it as it is, never retype it or rebuild it by hand). Title «هويتي البصرية». What the file is: this skill's own option picker; it is that big because fonts and moving example pictures are embedded as base64; no forms, no sign-in, and the choices stay in the browser. Two things use the network: example fonts come from Google Fonts when there is a connection, and the optional button «ارفعه للـDrive» in the reference section uploads a file the user picked to their own Drive. Do not load the base64 into the chat; if you check the file, read around it with grep. If publishing is slow, fails, or is not allowed, do not retry more than once: send the file. Without the tool, send the file. Then say in two lines: «هاي صفحتك: اضغط صورة الفيديو أو البوست اللي يعجبك، وانسخ البطاقة والصقها هنا. ألوانك وخطك من «ألواني وخطي».» Then wait for the card (section 0). Store the artifact link in the saved card (`identity page: <link>`) so every later chat can give it back for edits. If the file cannot be sent either, ask the five choices in the chat with suggested answers and build the card from them. The user can skip it and answer the short interview instead.

**Step 2: connect Google Drive** (if not connected yet): explain that Drive is where the identity card and the user's logo, fonts and images are saved so they are never asked for again; then SuggestConnectors for Google Drive. Wait for the user. If they refuse: local mode.

**Step 3: create the folder** with the Drive create-file tool: a folder named `Marketing Agency Studio` (mimeType `application/vnd.google-apps.folder`), and the subfolders. If the tool cannot create folders, create the files at the Drive root with the prefix `MAS — ` (for example `MAS — identity-card.md`) and use that prefix as the lookup key in section 1.

**Step 4: the identity** — if the user brings a card from the identity page, import it (section 0 above). Otherwise offer the page or run the interview: follow `references/identity-system.md` («Setup interview»). It has a **Quick path** (pick a preset, 2-3 questions) and a **Full path**. Ask with AskUserQuestion, max 4 questions per card; the suggested option first. Never ask for what the user already gave in the chat.

**Step 5: collect the files the identity needs** (logo, fonts, example images, characters, references). For each file the user attaches or points to:
- Put a copy in the matching Drive subfolder: base64-encode it in the shell and pass it as the content of the create-file tool with the right mimeType. Large files (over a few MB) or tool errors: ask the user to drag the file into that Drive folder and tell you its name; then search for it.
- Record its Drive file id in `assets-index.md` (name · role · Drive id).
- Fonts: if the user has none, use the free fallbacks in `assets/fonts/` and say so. Never use a system font.
- A reference video or link is saved as a link in the card (style notes only), never re-hosted.

**Step 6: save the card.** Write `identity-card.md` (format in identity-system.md) and `assets-index.md` to the Drive folder. Show the card back as one short summary and ask for a clear yes. After the yes (or if no answer and the user moved on, mark `status: draft`), say: «تم تثبيت النظام عندك. من الحين أي محادثة جديدة تقرا هويتك تلقائياً.» Say that only after the write succeeded.

**Step 7:** continue with what the user asked for. Show the menu only if they asked for nothing specific.

## 3. Updating the identity later
- Menu 32, or the user changes something. Show the change, ask for a yes, read the card first, change only the touched fields, bump `version`, write it back. Never silently rewrite the card.
- New files go to the right Drive subfolder and into `assets-index.md`.

## 4. Where outputs go
- Final deliverables go to the user with SendUserFile. If the Drive folder exists and the file is under a few MB, offer once to also save it in `Outputs`; never upload without the user's yes.

## 5. Local mode (no Drive)
- Keep the identity card in the conversation (show it, ask the user to keep it) and, when the Projects tool exists, save it as `marketing-agency/identity-card.md`.
- Each new chat: ask the user to paste the card or attach the logo/fonts again, or reconnect Drive.
- Say once that Drive would remove this repetition.

## 5b. Other platforms and storage options (Claude, ChatGPT, others)
- Storage order: **1)** Google Drive connector (exists in Claude and in ChatGPT; if not enabled, tell the user to enable it in the app's connectors/settings and why) → **2)** the current Project's files/knowledge (upload `identity-card.md` there) → **3)** the platform's memory → **4)** a file the user keeps.
- **Always, at the end of setup (Step 6), also give the card as a file** (`identity-card.md`, plus `assets-index.md`) so the user can attach it in any new chat or any other platform. This is a portable backup, never a replacement for the Drive copy.
- On platforms without Drive access or without an ask-question tool, run the same interview as numbered chat questions (Quick path first). Nothing in the setup depends on a Claude-only tool.
- If the user installs the skill on a second platform, they attach `identity-card.md` once there; the card format is the same everywhere.

## 6. Privacy
- The card holds brand and style choices only. Never store passwords, payment details, ID numbers or private documents in it, and never ask for them.
- Drive access is used only for this folder (and for fonts/images the user points to). Do not browse the user's other files.
