# The Last Light

Pilot a small motorboat through a storm, find the pier, climb the lighthouse, and send a signal. The game runs in a WebGL 2 browser using C17, WebAssembly, and Neotolis Engine. The in-game text is in English.

## Do I need AI Studio?

**To build from source, yes.** This repository contains the game. The public [AI Studio repository](https://github.com/d954mas/game-67-idle) provides the build tools, shared features, and the [Neotolis Engine](https://github.com/d954mas/neotolis-engine) submodule. You only need the files on disk. No editor, AI account, or API key is required. The game-ready models, textures, and audio are included, so you can skip Blender.

**To play a built copy, no.** Serve the web build over HTTP and open it in a WebGL 2 browser. Opening the HTML file directly via `file://` is unsupported.

## Build from source

### 1. Install the prerequisites

Use Git, Node.js 24, Python 3.12 with venv, CMake, Ninja, and Clang. On Windows, install Visual Studio Build Tools with C++ support, the Windows SDK, and Python 3.14; step 3 installs the pinned Clang, CMake, and Ninja, and the build stops on other versions. Use Developer PowerShell and a workspace path without spaces.

On Ubuntu 24.04, install Node.js 24 and the following packages.

```bash
sudo apt-get update
sudo apt-get install -y git cmake ninja-build clang python3.12-venv libwayland-bin libwayland-dev wayland-protocols libxkbcommon-dev libxrandr-dev libxinerama-dev libxcursor-dev libxi-dev libgl1-mesa-dev
```

### 2. Clone Studio and the game

Start in an empty working directory. This checkout pins Studio to a version whose engine submodule and features match [dependencies.json](dependencies.json). The game directory must sit under `studio/games/`.

```sh
git clone https://github.com/d954mas/game-67-idle.git studio
cd studio
git checkout 06ef11124744f3e27ee98a6aa606c8c578cd4321
git submodule update --init --recursive
git clone https://github.com/d954mas/last-light.git games/last-light
git clone --depth 1 --branch 7.0.0 https://github.com/emscripten-core/emsdk.git .toolchains/emsdk
```

### 3. Prepare Python and Emscripten

Run the block for your operating system from the Studio root. Keep the same terminal open for the next step. In a new terminal, set `NT_EMSDK` again using the absolute path to the SDK.

**Windows · Developer PowerShell**

```powershell
py -3.14 external/neotolis-engine/scripts/setup_toolchain.py llvm build
node ai_studio/dev_environment/python_setup.mjs --base-python (py -3.12 -c "import sys; print(sys.executable)")
.\.toolchains\emsdk\emsdk.bat install 7.0.0
.\.toolchains\emsdk\emsdk.bat activate 7.0.0
$env:NT_EMSDK = (Resolve-Path .toolchains/emsdk).Path
```

**Ubuntu · Bash**

```bash
node ai_studio/dev_environment/python_setup.mjs --base-python "$(command -v python3.12)"
./.toolchains/emsdk/emsdk install 7.0.0
./.toolchains/emsdk/emsdk activate 7.0.0
export NT_EMSDK="$PWD/.toolchains/emsdk"
```

### 4. Build and serve

```sh
cd games/last-light
node tools/build_web.mjs --preset wasm-debug
node ../../ai_studio/game_tools/serve_web.mjs --preset wasm-debug --port 8147
```

Open [localhost on port 8147](http://127.0.0.1:8147/). The first build compiles the native asset packer and compresses the textures. Subsequent builds reuse cached assets. Stop the server with Ctrl+C.

If the CLI cannot find Studio, check that `../../external/neotolis-engine` exists from the game directory. If the folder is empty, run `git submodule update --init --recursive` from the Studio root.

## Controls

| Action | Keyboard and mouse | Touch |
| --- | --- | --- |
| Set throttle | W or S to change gear. Hold W to accelerate. Space for neutral. | Tap +, −, or STOP. |
| Steer | A or D | Drag horizontally on the left. |
| Look around | Drag with either mouse button. | Drag on the right. |
| Disembark | Stop at the south pier and press E. | Tap GO ASHORE. |
| Walk | WASD relative to your view. Turn with the mouse or arrow keys. | Drag on the left to walk and on the right to turn. |
| Send the signal | Press E on the upper gallery. | Tap SEND SIGNAL. |
| Restart | Press E after the ending. | Tap RESTART. |

Click or press a key to enable sound. The boat holds its throttle setting when you release W or S. Neutral lets it coast. At the first illuminated window, turn right to find the spiral stairs.

## Tests and packaging

Run these commands from `games/last-light`.

```sh
node tools/game.mjs test
node tools/game.mjs verify --target itch
```

The first command runs the core checks. The second runs release verification and builds the itch.io archive. See [GitHub Actions](https://github.com/d954mas/last-light/actions) for Windows and Ubuntu runs.

## Where to look in the code

Code rules are in [CONVENTIONS.md](CONVENTIONS.md), release steps in [release/README.md](release/README.md).

- [Navigation](src/features/navigation.c) handles throttle, steering, walking, and camera motion. [The director](src/features/director.c) schedules lightning, thunder, and encounters.
- [Storm rendering](src/render/storm.c) draws the ocean and atmospheric effects. The main scene uses the full framebuffer. A separate smaller buffer holds highlights for bloom. [The shaders](assets/shaders) handle wet materials, the moving lighthouse beam, and refraction through raindrops.
- [Character and scene rendering](src/render/voyage.c) uses separate hand poses for walking and steering. [The tentacle rig](src/render/tendril.h) preserves segment lengths during the final sequence.
- [Authoring scripts](tools/authoring) and [model metadata](assets/models/origin.json) document the assets. See [artwork rights](assets/ARTWORK.md), [Poly Haven textures](assets/sea/materials.json), [sky](assets/sea/sky.json), and [footstep credits](assets/audio/music/footsteps.json). The ready-to-play assets are checked in.
