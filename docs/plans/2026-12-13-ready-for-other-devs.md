# Make sweethome3d-tools usable by a developer who has only the README

Status: OPEN. Stages 1-4 done; Stage 5 in progress. Written 2026-12-13 against `9342602`.

**Goal:** a stranger clones the repo, installs the listed tools and gets a 3D model from a sample floor
plan with one command, then repeats it with their own plan.

**Why:** the pipeline works, but its headline command cannot run on anyone else's machine. On
2026-12-13, `make models` on upstream's bundled sample image took 24 s on the author's machine and
gave a recognisable model (166 wall objects, 3 rooms). A stranger cannot reproduce that today.

| # | Blocker | Evidence | Stage |
| --- | --- | --- | --- |
| 1 | `make models` refuses to run without a private tool | `Makefile:86-90`; README Quick start ends in this command | 1 |
| 2 | Nothing to try it on | `plans.example.yaml` points at `input/ground.pdf`, which is not shipped | 2 |
| 3 | Setup details are scattered | Blender version, download and the Sweet Home 3D source fetch are in `NOTES.md` | 3 |
| 4 | `make push` and `make window-lib` exit non-zero outside WSL | both recipes end in `wslpath -w` (`Makefile:169,173`) | 3 |

**Out of scope:** better wall detection, Windows or macOS support, replacing upstream, changing the
sandbox.

Each stage is one commit. Run `make check` before each commit.

## Stage 1: upstream code runs without the private tool

Focus files: `Makefile` (`vendor-guard` target), `.github/workflows/ci.yml`, a test file, `README.md`
(lines on `vendor-guard`).

The guard exists to refuse upstream code that differs from what was reviewed. Git can answer that on
any clone, because the submodule is pinned to the reviewed commit.

1. If `vendor-guard` is on `PATH`, keep using it, unchanged.
2. Otherwise run a built-in check that passes only when all of these hold:
   - the submodule is checked out
   - its `HEAD` equals the commit recorded in this repo (`git ls-tree HEAD vendor/FloorplanToBlender3d`)
   - `git status --porcelain --ignored` inside it prints nothing, so there are no changed or extra files
3. Each failure prints its fix, for example `git submodule update --init`.
4. The `bwrap` sandbox stays mandatory in both cases.
5. Add `make vendor-guard` to CI. The runner does not have the private tool, so this proves the
   fallback works for a stranger.

Verify, on a scratch clone with `vendor-guard` off `PATH`:
- clean submodule: exit 0
- one edited upstream file, one added file, a different checked-out commit, an uninitialised submodule:
  each exits non-zero

Hedge: upstream runs may leave ignored files such as `__pycache__` in the submodule. The sandbox mounts
the repo read-only, so they should not appear; if they do, find the writer before loosening the check.

## Stage 2: `make demo`

Focus files: new `examples/demo.yaml`, `Makefile`, `README.md`.

1. `examples/demo.yaml` has one floor named `demo`, with
   `pdf: ../vendor/FloorplanToBlender3d/Images/Examples/example.png`. Paths resolve relative to the
   plans file (`scripts/plans.py`, `load`), and the `pdf` field already accepts an image.
2. `make demo` runs `make models PLANS=examples/demo.yaml`, then prints the path of the preview image.
3. The demo has no calibration, so its files are named `demo_UNSCALED*`. Print one line saying so and
   pointing to the calibration step. Do not invent a scale.
4. `make help` lists `demo` first.

Verify:
- `make demo` exits 0 and writes `output/demo/demo_UNSCALED_persp.png`. Look at the image.
- It does not touch other floors' files in `work/` or `output/`.

Known and fine: the demo prints `WARNING … outline_cover 0.470 < 0.97`. Explain it in the README line
about the demo, or a newcomer will read it as a failure.

## Stage 3: setup in one place, and no WSL-only failures

Focus files: `README.md`, `Makefile`, `docs/sweethome3d-workflow.md`.

1. Move the needed setup from `NOTES.md` into the README: Blender 5.2.4 LTS download with its sha256,
   `uv`, `bwrap`, and how to point to Blender (`BLENDER=`).
2. `models`, `convert`, `export` and `demo` check for Blender and `bwrap` first. If one is missing, print
   its name and where to get it.
3. Add `make sh3d-src` for the Sweet Home 3D source zip. `scripts/sh3d.py` already pins its sha256 and
   refuses a mismatch before opening it; reuse that URL and hash, do not copy them.
4. `make push` and `make window-lib`: use `wslpath -w` when it exists, otherwise print the plain Linux
   path and exit 0.
5. Update the README Limits section and `docs/sweethome3d-workflow.md` ("The setup assumes WSL").

Verify:
- With `blender` off `PATH`, `make demo` names Blender and exits non-zero before doing any work.
- With `wslpath` off `PATH`, both recipes exit 0 and print a path that exists.
- `make sh3d-src` followed by `make sh3d-dtd` works with an empty `work/sh3d-src/`. A corrupted zip is
  still refused.

Check, not assumed: Ubuntu 23.10 and later restrict unprivileged user namespaces, which can stop
`bwrap --unshare-all` with a "Permission denied" error. Run the sandbox on a stock Ubuntu 24.04 (the
GitHub runner will do). If it fails there, document the supported fix in the README. Never fall back to
running upstream code outside the sandbox.

## Stage 4: README that leads with the result

Focus file: `README.md`.

1. Order: what it does, the image, prerequisites, `make demo`, your own plan, Sweet Home 3D editing.
2. "Your own plan": show where the calibration points come from (`make preprocess` writes
   `work/<name>_grid.png`), so `plans.yaml` can be filled in without reading source.
3. Split the two uses clearly: scanned plan to 3D model, and git-tracked editing of a Sweet Home 3D
   home. They have different prerequisites.
4. Say what to expect: walls are a starting shell to refine, doors and windows are not generated on
   Linux, and plans with thin double-line walls work better when traced in Sweet Home 3D. These limits
   are already recorded in `NOTES.md`.
5. Remove the statement that `make models` needs a private tool.

Verify: run every README command in order on a fresh clone with `vendor-guard` off `PATH`.

## Stage 5: newcomer test and release check

1. Push, and confirm CI is green.
2. Give a fresh agent only the repo and the README, with no access to this plan. Tasks: run the demo,
   then convert another bundled upstream image (`example2.png` to `example6.png`) through its own
   `plans.yaml` with a calibration. It reports every point where it had to read source code.
3. Pass: both models are produced and no source reading was needed. Otherwise fix the README and repeat
   once.
4. Run a code review over the whole range.

## Privacy rule for this work

Own plans, homes and renders stay in the gitignored `input/`, `homes/`, `work/` and `output/`. Use only
upstream's sample images in examples, tests, screenshots and commit messages.

## Backlog

- A small synthetic `.sh3d` home, so the editing targets can be tried without an existing home.
- Run `make demo` in CI. It needs a Blender download on every run or a cache.
