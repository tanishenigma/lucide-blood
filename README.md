# lucide for Blood

The [Lucide](https://lucide.dev) icon set (release 1.97.0, 2215 icons) for Blood's `ui`.
Icons from Lucide. This is a community package, not affiliated with Lucide or Blood.
Built and tested with Blood 0.0.28.

![every icon](docs/gallery.png)

## Add it

```sh
blood pkg add github:tanishenigma/lucide-blood@v0.1.0 --path lucide --allow-ffi
```

`ui` needs native access, so the first run prints a grant. Put it in `package.blood`
(or `workspace.blood`) and run the command again:

```blood
grants: [Grant { via: ["lucide", "ui"], source: .Blood, allow_ffi: true, allow_callbacks: ["blood_ui_live_relayout_cb"] }]
```

## Use it

```blood
lucide.view(mut v, "home", lucide.icon.HOUSE, color: ink)
lucide.view(mut v, "fav", lucide.icon.HEART, size: 48.0, color: accent, stroke: 1.5)
```

| Field | Default | Meaning |
|---|---|---|
| `color` | required | `ui.Color` |
| `size` | `24.0` | width and height in points |
| `stroke` | `2.0` | stroke width on the 24-unit grid; scales with `size` |
| `absolute` | `false` | `true`: `stroke` is in points at every size |

Names are Lucide's in capitals: `arrow-up-right` is `lucide.icon.ARROW_UP_RIGHT`. Upstream
aliases (old names) are not included. Keys must be unique among siblings, as for any node.

To draw inside your own canvas: `lucide.paint(mut ctx, icon, style, layer)`. It returns how
many canvas boxes the icon needs at that size; call it for each `layer` below that number.

## Binary size

Only the icons you name are linked. `lucide.all` (`get(i)`, `name(i)`, `COUNT`) is for
pickers and galleries and links the whole set. Linux x86_64, `blood build`:

| Program | Bytes |
|---|---|
| example app without any icon | 1,249,704 |
| example app with 3 icons (includes the painter) | 1,274,680 |
| gallery with all 2215 icons | 2,142,456 |

## Develop

```sh
blood check && blood test lucide
blood build app.main -o build/app && ./build/app build/app.png
blood build gallery.main -o build/gallery && ./build/gallery docs/gallery.png
./build/gallery build/page.png 0 64     # 64 icons from index 0, large, with names
```

A fetched `ui` cannot link a wgpu-native installed outside `/usr/local`. In that case run
`tools/local.sh <dir with Blood's pkg/{abi,color,gpu,motion,ui}> <new dir>` and run the same
commands there, with `BLOOD_CC` pointing at a clang wrapper for your wgpu-native.

## Update Lucide

Extract the release source into an empty directory outside this repository, then:

```sh
python3 -I tools/gen.py <lucide dir> <tag> <commit>
```

## Limits

Each segment is a separate stroke, so a colour with alpha below 1 looks darker where
segments meet. Use opaque colours, or fade a whole group instead.

## License

ISC, with the MIT notice for icons derived from Feather. See [LICENSE](LICENSE).
