# sweethome3d-tools

Two tools for floor plans, usable separately:

1. **Scanned plan to 3D model.** A PDF or image of a floor plan becomes `.blend`, `.glb` and `.obj` files plus a preview image. It wraps [FloorplanToBlender3d](https://github.com/grebtsew/FloorplanToBlender3d).
2. **Git-tracked editing of a [Sweet Home 3D](https://www.sweethome3d.com/) home.** `make` targets unpack a `.sh3d` file into text, check it, change it and pack it again.

![Preview render of a 3D model built from a floor plan](docs/example-model.png)

This is what `make demo` builds from the sample plan `Images/Examples/example.png` (GPL-3.0, like the `vendor/` submodule).

## Setup

Linux, or WSL on Windows. Both tools need git, `make` and uv. Only the plan-to-3D tool needs `bwrap` and Blender.

- [uv](https://docs.astral.sh/uv/getting-started/installation/). It fetches Python 3.12 itself.
- `bwrap`: `sudo apt install bubblewrap`.
- Blender 5.2.4 LTS, as `blender` on `PATH` or passed as `BLENDER=/path/to/blender` to `make`:

```bash
curl -LO https://download.blender.org/release/Blender5.2/blender-5.2.4-linux-x64.tar.xz
echo "2fd14c50987426897ba60237ee996edf2b4151f4b1a72a460ca20be58c1d2d86  blender-5.2.4-linux-x64.tar.xz" | sha256sum -c
mkdir -p ~/.local/opt ~/.local/bin
tar xf blender-5.2.4-linux-x64.tar.xz -C ~/.local/opt
ln -s ~/.local/opt/blender-5.2.4-linux-x64/blender ~/.local/bin/blender   # ~/.local/bin must be on PATH
```

Ubuntu 23.10 and later block `bwrap` by default ("setting up uid map: Permission denied"). Turn on the AppArmor profile Ubuntu ships for it:

```bash
sudo apt install apparmor-profiles
sudo install -m 644 /usr/share/apparmor/extra-profiles/bwrap-userns-restrict /etc/apparmor.d/
sudo apparmor_parser -r /etc/apparmor.d/bwrap-userns-restrict
```

## Try the demo

```bash
git clone --recurse-submodules https://github.com/KristjanHS/sweethome3d-tools
cd sweethome3d-tools
make sync
make demo
```

Clone anywhere except under `/tmp`, which the sandbox hides. The demo takes under a minute and prints the path of the preview image, `output/demo/demo_UNSCALED_persp.png`. The 3D files are next to it.

Two messages are expected:

- `WARNING … outline_cover 0.470 < 0.97`: windows and doors split the sample's walls into separate pieces, and the number is how much of the drawing the biggest piece spans.
- `UNSCALED`: the sample has no calibration, so its sizes are not real.

## Your own plan

1. Copy the example config and describe your plan in it:

   ```bash
   cp plans.example.yaml plans.yaml
   ```

   ```yaml
   floors:
     - name: ground             # letters, digits, _ and -; names the output files
       pdf: input/ground.pdf    # PDF or image, relative to plans.yaml
       page: 1                  # the first page is 1; use 1 for an image
       wall_height_m: 2.6
   ```

   Leave out the example's `calibration` line for now.
2. Run `make preprocess`. It writes `work/ground_grid.png`: the walls it found, under a red grid with a line every 100 pixels.
3. Pick two points in that image whose real distance you know, such as two wall corners with a dimension on the plan. Read their pixel positions off the grid and add them, with the distance in metres, under the same floor:

   ```yaml
       calibration: { p1: [120, 340], p2: [540, 340], metres: 4.20 }
   ```

4. Run `make models`. The result is in `output/ground/`: `ground.blend`, `ground.glb`, `ground.obj` and preview images. A re-run repeats only the steps whose inputs changed.

What to expect:

- The walls are a starting shell to refine, not a finished model. Doors and windows are not generated on Linux.
- Thick, solid walls work best. If your plan draws walls as thin double lines, trace it in Sweet Home 3D instead.
- Plan images shrink to an 1800 px long side. Changing `max_side` or `dpi` in `plans.yaml` moves the calibration points, so pick them again.

Your files stay out of git: `plans.yaml`, `input/`, `work/` and `output/` are ignored.

## Edit a Sweet Home 3D home

This needs no Blender or `bwrap`. Your homes go in `homes/`, and their unpacked text goes in `sh3d_src/`, which is a git repo of its own:

```bash
make sh3d-src                      # once: the Sweet Home 3D source, which holds the file format definition
git init sh3d_src                  # once
mkdir -p homes                     # then save your home there as homes/myhome.sh3d
make pull NAME=myhome              # unpack to sh3d_src/myhome/
git -C sh3d_src add myhome && git -C sh3d_src commit -m "myhome: first pull"
make inspect NAME=myhome           # tables of levels, walls, rooms and furniture
```

Edit `sh3d_src/myhome/Home.xml`, then `make validate NAME=myhome` and `make push NAME=myhome` check it and pack it back into `homes/myhome.sh3d`. The old file is kept in `backups/`. Commit in `sh3d_src` after each step: the targets refuse to overwrite uncommitted edits.

`make walls NAME=myhome` draws walls into the gaps between rooms; a re-run replaces only the walls you left unedited. [docs/sweethome3d-workflow.md](docs/sweethome3d-workflow.md) has the full workflow and says when to use the GUI, a `make` target or Claude Code. `make help` lists every target.

## How upstream code is run

FloorplanToBlender3d is pinned at `2da4c95` and was reviewed before use ([security review](docs/security-review-FloorplanToBlender3d.md)). Its code runs only inside `bwrap --unshare-all`: no network, and no access to your home directory. Before each run, `make vendor-guard` checks that the submodule is at the reviewed commit with no changed or extra files; on a mismatch it stops and prints the fix.

It runs on OpenCV 5 and NumPy 2 only through two local shims ([upstream-pr-candidates.md](docs/upstream-pr-candidates.md)).

## Tests

`make check` runs the whitespace check, ruff, pyright and pytest. CI (`ci.yml`) runs `make sync`, `make check` and upstream's own tests in the sandbox (`make upstream-test`) on every push and pull request; `make setup-hooks` runs the same gate as a pre-push hook.

`make vendor-guard` uses `scripts/vendor_check.sh`, or the author's own `vendor-guard` tool where that is installed. You do not need the tool; without it the commit hook skips its vendored-code check.

Built with Claude Code, following the method in [claudeconf](https://github.com/KristjanHS/claudeconf).

## License

MIT for this repo's code, except `scripts/ftb_generate.py` (GPL-3.0, because it imports upstream). The upstream submodule under `vendor/` is GPL-3.0.
