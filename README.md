# sweethome3d-tools

Sweet Home 3D tools: git-tracked editing of your 3D home.
Upstream is pinned at `2da4c95` and was reviewed before use ([security review](docs/security-review-FloorplanToBlender3d.md)); its code runs inside `bwrap --unshare-all`.

![Preview render of a 3D model built from a floor plan](docs/example-model.png)

The preview render that `make models` writes for upstream's sample plan `Images/Examples/example.png` (GPL-3.0, like the `vendor/` submodule), without calibration.

## Setup

Linux, or WSL on Windows. You need git, `make` and:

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

Before any target runs upstream code, `make vendor-guard` checks that the submodule is at the reviewed commit with no changed or extra files; on a mismatch it stops and prints the fix.

## Quick start

```bash
git clone --recurse-submodules https://github.com/KristjanHS/sweethome3d-tools
cd sweethome3d-tools && make sync
make demo                          # sample plan -> output/demo/demo_UNSCALED_persp.png
cp plans.example.yaml plans.yaml   # set each floor's PDF and two calibration points
make models
```

The demo prints `WARNING … outline_cover 0.470 < 0.97`. That is expected, not a failure: windows and doors split the sample's walls into separate pieces, and the number is how much of the drawing the biggest piece spans.

## What it does

- PDF to `.blend`, `.glb` and `.obj` plus a preview image, scaled to metres from two calibration points.
- Round-trips a Sweet Home 3D home and its unpacked `Home.xml` with `make pull`, `make push` and `make validate` (DTD check). [docs/sweethome3d-workflow.md](docs/sweethome3d-workflow.md) says when to reach for the GUI, a `make` target or Claude Code.
- Draws walls into the gaps between rooms with `make walls`; a re-run replaces only the walls you left unedited.
- `homes/`, `sh3d_src/` and `backups/` hold your own homes; the repo ships none. Put a saved home at `homes/<name>.sh3d` and `make pull NAME=<name>` unpacks it to `sh3d_src/<name>/`.

## Tests

`make check` runs the whitespace check, ruff, pyright and pytest. CI (`ci.yml`) runs `make sync`, `make check` and upstream's own tests in the sandbox (`make upstream-test`) on every push and pull request; `make setup-hooks` runs the same gate as a pre-push hook.
The make targets that run upstream code (`models`, `convert`, `probe`, `upstream-test`, `test-legacy`) use the author's `vendor-guard` tool for that check when it is installed, and `scripts/vendor_check.sh` otherwise. Without the tool, the commit hook skips its vendored-code check.

## Limits

- Linux or WSL only: the upstream sandbox needs `bwrap`.
- Upstream runs on OpenCV 5 and NumPy 2 only through 2 local shims ([upstream-pr-candidates.md](docs/upstream-pr-candidates.md)).
- Plan images shrink to an 1800 px long side unless `max_side` in `plans.yaml` says otherwise.

Built with Claude Code, following the method in [claudeconf](https://github.com/KristjanHS/claudeconf).

## License

MIT for this repo's code, except `scripts/ftb_generate.py` (GPL-3.0, because it imports upstream). The upstream submodule under `vendor/` is GPL-3.0.
