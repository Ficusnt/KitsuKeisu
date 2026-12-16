# Build Split + Ruff Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Fix the 7 ruff lint errors failing CI on `SOURCE/build.py`, and split the monolithic build script into two separate platform build commands (`build_win.py`, `build_linux.py`) plus a shared `build_common.py`, so touching one platform's build cannot break the other.

**Architecture:**
- `SOURCE/build_common.py` — shared code: `ROOT`, `SPEC`, `DEBUG_DIR`, `IS_WIN`/`IS_LINUX`, `SPEC_EXE_NAME`, `read_version()`, `VERSION`, `_write_version_module()` (single definition), `_rmtree()`, `_which()` (shutil.which wrapper), and a PyInstaller-run helper.
- `SOURCE/build_win.py` — Windows-only entry: `OUT_NAME = KitsuKeisuuWin-{VERSION}.exe`, `main()` runs PyInstaller, moves exe to root, saves warnings. No `--arch` (Windows is always native).
- `SOURCE/build_linux.py` — Linux-only entry: `OUT_NAME = KitsuKeisuu-Tux-{VERSION}`, `main()` with `--arch native|i386`, runs PyInstaller, moves exe to root, builds AppImage (`_build_appimage`) and, with `--arch i386`, the Docker i386 AppImage (`_build_appimage_i386`).
- Delete `SOURCE/build.py` (replaced by the three files above).
- Update `.github/workflows/build.yml` to call the right entry point per platform.

**Tech Stack:** Python 3.11, PyInstaller, ruff, GitHub Actions (windows-latest + ubuntu-latest).

**Spec:** CI lint step `python -m ruff check SOURCE/ INSTALL/ tests/` must pass on both Windows and Linux; the existing `build.yml` build steps must still produce the same artifacts.

## Global Constraints

- `python -m ruff check SOURCE/ INSTALL/ tests/` must exit 0 on both Windows and Linux runners.
- Do not change the public output artifact names: `KitsuKeisuuWin-<VERSION>.exe` (Windows), `KitsuKeisuu-Tux-<VERSION>.AppImage` and `KitsuKeisuu-Tux-i386-<VERSION>.AppImage` (Linux).
- `SOURCE/build.py` must be removed (not left as a broken stub).
- `.clinetemp/` convention applies to any helper scripts (none expected here).
- Shi-chan handles all git commits/pushes — prepare code, hand back for commit.

## Review Focus

1. `_which` undefined — the fix is defining it (via `shutil.which`) in `build_common.py`; verify all 3 call sites resolve.
2. `argparse` undefined — add `import argparse` only in `build_linux.py` (the only file using CLI args).
3. Unused `shutil as _sh` — remove; module-level `shutil` is already imported and used.
4. `subprocess.run` without `check=` — add `check=False` to the Docker `buildx` call at the i386 build step.
5. Duplicate `_write_version_module` — keep exactly one definition in `build_common.py`.
6. Unnecessary `# -*- coding: utf-8 -*-` — remove from all new files.
7. CI must invoke the new entry points per platform; the release job's artifact globs (`KitsuKeisuu-Win-*.exe`, `KitsuKeisuu-Tux-*.AppImage`, `KitsuKeisuu-Tux-i386-*.AppImage`) must still match.

---

### Task 1: Create `SOURCE/build_common.py` with shared code

**Files:**
- Create: `SOURCE/build_common.py`

**Interfaces:**
- Produces: `ROOT`, `SPEC`, `DEBUG_DIR`, `IS_WIN`, `IS_LINUX`, `SPEC_EXE_NAME`, `read_version()`, `VERSION`, `_write_version_module()`, `_rmtree()`, `_which(name)`.

- [ ] **Step 1: Write `build_common.py`**

Move shared code from `build.py` into `build_common.py`: constants (`ROOT`, `SPEC`, `DEBUG_DIR`, `IS_WIN`, `IS_LINUX`, `SPEC_EXE_NAME`), `read_version()`, `VERSION` computation, single `_write_version_module()`, `_rmtree()`, and `_which()` implemented as `return shutil.which(name)`. Remove the coding declaration. `VERSION` is computed once at import; each platform file derives its own `OUT_NAME` from it.

- [ ] **Step 2: Verify `build_common.py` imports cleanly**

Run: `python -c "import sys; sys.path.insert(0,'SOURCE'); import build_common; print(build_common.VERSION, build_common.ROOT)"` on Windows.
Expected: prints version and root path, no import errors.

---

### Task 2: Create `SOURCE/build_win.py` (Windows build command)

**Files:**
- Create: `SOURCE/build_win.py`
- Modify: (none yet; CI update is Task 4)

**Interfaces:**
- Consumes: `ROOT`, `SPEC`, `DEBUG_DIR`, `IS_WIN`, `read_version`, `_write_version_module`, `_rmtree` from `build_common`.
- Produces: `OUT_NAME = f"KitsuKeisuuWin-{VERSION}.exe"`, `main()` — runs PyInstaller, moves versioned exe to root, copies PyInstaller warnings to `debug/`, cleans `build/`/`dist/`.

- [ ] **Step 1: Write `build_win.py`**

Windows-only `main()` (no `--arch`): generate version module, confirm PyInstaller installed, clean `build/`/`dist/`/debug and old root exe, run `PyInstaller --noconfirm --clean SPEC`, move `dist/KitsuKeisuuWin.exe` to root `OUT_NAME`, copy warn txt to `debug/`, remove `build/`/`dist/`, print "Build OK!".

- [ ] **Step 2: Verify ruff passes on `build_win.py`**

Run: `python -m ruff check SOURCE/build_win.py` on Windows.
Expected: 0 errors.

---

### Task 3: Create `SOURCE/build_linux.py` (Linux build command)

**Files:**
- Create: `SOURCE/build_linux.py`

**Interfaces:**
- Consumes: `ROOT`, `SPEC`, `DEBUG_DIR`, `IS_LINUX`, `read_version`, `_write_version_module`, `_rmtree`, `_which` from `build_common`; `argparse` for `--arch`.
- Produces: `OUT_NAME = f"KitsuKeisuu-Tux-{VERSION}"`, `_build_appimage(built_exe)`, `_build_appimage_i386()`, `main()` with `--arch native|i386`.

- [ ] **Step 1: Write `build_linux.py`**

Linux-only `main()` with `--arch native|i386`: generate version module, confirm PyInstaller, clean intermediates, run PyInstaller, move `dist/KitsuKeisuuWin` to root `OUT_NAME`, copy warnings, remove `build/`/`dist/`. If not Windows: native → `_build_appimage(root_exe)`; i386 → `_build_appimage_i386()`. Fix ruff issues: add `import argparse`, add `check=False` to the Docker `buildx` `subprocess.run`, remove unused `import shutil as _sh`, define `_which` via import from `build_common`, remove coding declaration.

- [ ] **Step 2: Verify ruff passes on `build_linux.py`**

Run: `python -m ruff check SOURCE/build_linux.py` on Windows (ruff is OS-agnostic for these rules).
Expected: 0 errors.

---

### Task 4: Delete `SOURCE/build.py` and update CI workflow

**Files:**
- Delete: `SOURCE/build.py`
- Modify: `.github/workflows/build.yml`

**Interfaces:**
- Consumes: new entry points `SOURCE/build_win.py` and `SOURCE/build_linux.py`.
- Produces: CI invokes `python SOURCE/build_win.py` on Windows; `python SOURCE/build_linux.py --arch native` then `python SOURCE/build_linux.py --arch i386` on Linux.

- [ ] **Step 1: Delete `SOURCE/build.py`**

Remove the old monolithic file so it can't be called accidentally.

- [ ] **Step 2: Update `build.yml` build steps**

Replace:
```yaml
if [ "$RUNNER_OS" = "Windows" ]; then
  python SOURCE/build.py --arch native
else
  python SOURCE/build.py --arch native
  python SOURCE/build.py --arch i386
fi
```
with:
```yaml
if [ "$RUNNER_OS" = "Windows" ]; then
  python SOURCE/build_win.py
else
  python SOURCE/build_linux.py --arch native
  python SOURCE/build_linux.py --arch i386
fi
```

- [ ] **Step 3: Verify ruff passes on the whole tree**

Run: `python -m ruff check SOURCE/ INSTALL/ tests/` on Windows.
Expected: 0 errors (build.py gone; build_win.py and build_linux.py clean).

---

### Task 5: Final verification

**Files:** none (verification only).

- [ ] **Step 1: Run ruff on full tree**

Run: `python -m ruff check SOURCE/ INSTALL/ tests/`.
Expected: exit 0, no errors.

- [ ] **Step 2: Confirm CI entry points exist and are importable**

Run: `python -c "import sys; sys.path.insert(0,'SOURCE'); import build_win, build_linux, build_common; print('ok')"` on Windows.
Expected: `ok`, no import errors.

- [ ] **Step 3: Hand back to user for commit**

Summarize changes; Shi-chan commits and pushes.

---

**Plan length vs code:** ~130 lines of plan for ~250 lines of new code — proportionate.

**Execution approach recommendation:** Native (I implement each task in this session, then one reviewer checks the whole branch). The tasks are tightly coupled through shared interfaces (`build_common.py`), so subagent-driven would fragment context unnecessarily. A shipped mistake here breaks CI on both platforms, so a single careful pass with end-to-end ruff verification is the right call.

**Please review the plan. Does it capture what you want, and which execution approach should we use — Native or Subagent-driven?**
