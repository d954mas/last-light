# Release

`node tools/game.mjs verify --target itch` runs the release tests, builds and
packages the game and checks the ZIP in a browser. The ZIP lands in
`release/artifacts/`, which is not tracked; symbols and the manifest next to it
stay private.

The itch.io page kit is `store/itch/`: `listing.txt` lists the page settings and
the order of the images, `manifest.json` records where each file came from and
its hash.
