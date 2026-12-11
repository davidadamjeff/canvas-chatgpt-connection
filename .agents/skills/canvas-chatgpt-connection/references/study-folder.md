# Study folder

Create `Canvas-Study` directly in the user's home folder the first time you help the student get started: `~/Canvas-Study/` on macOS/Linux and `%USERPROFILE%\Canvas-Study` on Windows. On macOS/Linux, create it with access for the user only (0700). If Codex lacks write access, ask the student to grant access to that specific folder or choose a private local folder for browser mode. Continue with whatever reading is possible meanwhile. The API script always uses the default folder.

Older installations used `~/Canvas-studiestod/` with Swedish file names (`CANVAS-AKTUELLT.md`, `KURSINFO.md`, `ATT-GORA.md`, `AI-STUDIEPROFIL.md`, `kurser/`, `webb/`). The script keeps using that folder if it exists and `~/Canvas-Study/` doesn't. Read the old file names there too.

The folder may contain `STUDY-PROFILE.md` with the student's confirmed pace, start term and other details they want to keep. Read it, if present, before deciding what applies to the student. Create or update `TODO.md` when the student asks for planning help. Keep the student's own notes. Use source links and stable IDs where available. Mark a task done only when the student confirms it.

## Browser

- Save the current overview as `browser/CANVAS-CURRENT.md`. Include fetch time, which course rooms and pages were read, and any gaps. Put per-course notes under `browser/courses/<Canvas course ID>/`. Use the ID from the opened course room so a new offering with the same code gets its own folder.
- Save fetched course information in `COURSE-INFO.md` per course room. For each relevant announcement, assignment or page, save title, source link, what it says and dates stated in the source. Update the same entry when the source changes. Compare with the previous fetch when there is one. Keep earlier material if a new attempt fails and note when it was last verified.
- When a file is relevant to the student's request, use Canvas's normal download link if the browser can save the file locally. Put it under the course's `material/` and note the source link and any version in `COURSE-INFO.md`. If Codex can't reach the download, give the file name and target folder and ask the student to download it or grant access to that file. Note it as missing until the file actually exists. Don't download all course files by default.

## API sync

The script saves `CANVAS-CURRENT.md`, `courses/<Canvas course ID>/CANVAS/` and account data in `CANVAS/`. Read these as API material. The file register contains metadata and links; fetch the course file itself through the browser when needed.

Keep course data, private notes and `installation.json` in the student's local folder. Never put them in Git or a shared project. Save only what the student's request needs. An overview may point to personal results in Canvas without copying grades, messages or other students' work unnecessarily.
