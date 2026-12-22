# Watch faces

My watch faces, one folder each, with a folder per platform: [Rebble](https://rebble.io) / Pebble SDK 3, and Wear OS.

```
lslt/
  shared/    ← what its versions share: the color presets
  pebble/    ← minimalist variable-font animation
  wear-os/   ← the same as a Wear OS watch face (Watch Face Format)
fwc26/
  pebble/    ← World Cup 2026
claude-fails/
  pebble/    ← archived: earlier WC2026 PDC approach
tools/
  font/         ← glyph generation scripts
  screenshots/  ← emulator capture + grid compositor
site/        ← the watch faces' pages (privacy policy), on GitHub Pages
```

---

## fwc26 — World Cup 2026

A watchface inspired by the FWC2026 typeface. Digits are drawn as filled polygons scaled at runtime. Three display modes (logo, overlap, classic) with per-team color themes.

| basalt                                                  | chalk                                                  |
| ------------------------------------------------------- | ------------------------------------------------------ |
| ![](fwc26/pebble/screenshots/basalt/france/logo.png)    | ![](fwc26/pebble/screenshots/chalk/france/logo.png)    |
| ![](fwc26/pebble/screenshots/basalt/france/sup_hm.png)  | ![](fwc26/pebble/screenshots/chalk/france/sup_hm.png)  |
| ![](fwc26/pebble/screenshots/basalt/france/classic.png) | ![](fwc26/pebble/screenshots/chalk/france/classic.png) |

[→ Full grid](fwc26/pebble/screenshots/grid.png) · [→ README](fwc26/pebble/README.md)

---

## lslt — variable font animation

Digits interpolate between a thin and bold weight as time progresses — hour digits grow bolder over the hour, minute digits over the minute.

| thin                                              | mid                                              | bold                                              |
| ------------------------------------------------- | ------------------------------------------------ | ------------------------------------------------- |
| ![](lslt/pebble/screenshots/basalt/blue/thin.png) | ![](lslt/pebble/screenshots/basalt/blue/mid.png) | ![](lslt/pebble/screenshots/basalt/blue/bold.png) |

[→ README](lslt/pebble/README.md) · [→ Wear OS version](lslt/wear-os/README.md)

---

## Releasing

Versions and CHANGELOGs are kept by [Changesets](https://github.com/changesets/changesets). A pull request that changes a watch face adds a changeset, which says which watch face changes, how (patch, minor, major) and what, in a line for its CHANGELOG:

```bash
pnpm changeset
```

On `main`, the `Release` workflow gathers the pending changesets in a "Version watch faces" pull request, which bumps the `version` of each `package.json` and writes its CHANGELOG. Merging that pull request publishes each Pebble watch face whose version changed, visible at once on Core Devices' appstore, with its store screenshots when it has some, with the workflow below: merging the pull request is releasing. For a Wear OS watch face whose version changed, it runs the Wear OS workflow, whose `lslt-wear-os-bundle` artifact is the signed bundle to upload on Google Play.

The repository lets GitHub Actions create pull requests (Settings, Actions, General, Workflow permissions), for the "Version watch faces" one.

## Publishing on the Pebble appstore

The `Publish a Pebble watch face` workflow uploads a watch face as a new release on Core Devices' Pebble appstore. Run it from `main` (Actions, Run workflow) and choose the watch face. It sends:

- the `.pbw`, built in a job that cannot get a store token;
- the `version` of its `package.json`, and the notes of that version's section in its `CHANGELOG.md` (`## 0.7.0` or `## v0.1.0 — …`);
- to the app whose ID is `pebble.appStoreId` in its `package.json`, as in the app's dashboard URL.

The release is a draft unless "visible" is checked. With "screenshots" checked, the store's screenshots are replaced, platform by platform, by the watch face's `screenshots/store/<platform>/*.png`, after its animation, `screenshots/store/animation/<platform>.gif`, when it has one (the `Pebble animated GIFs` workflow captures those of `screenshots/store/animation/animation.json`'s platforms in the emulator): the `Pebble` workflow takes them in the emulator from `screenshots/store/config.json`. Otherwise the store keeps its screenshots. `screenshots/store/previous/` keeps a copy of what the store had before. The `Release` workflow runs it for each new version; run it by hand to publish again.

The upload signs in with the workflow's GitHub OIDC token: no password is stored. The store accepts it only for an app whose dashboard trusts it, under "Publish from GitHub Actions", with this repository, `.github/workflows/pebble-publish.yml` and `main`. It only adds releases to an app already on the store: publish a new watch face once from the dashboard, or with `pebble login` and `pebble publish`, then add its `appStoreId` and its name to the workflow's choices.

Rebble's appstore no longer shares Core's apps: upload the `.pbw` there by hand, on [dev-portal.rebble.io](https://dev-portal.rebble.io).

---

## Development

The repository uses [`@dume/dev-config`](https://github.com/smndhm/dev-config), as my other repositories do: Prettier, oxlint and Stylelint, the pre-commit hook, the Claude Code settings it copies (`dev-config sync`), the Renovate preset, and its setup action in the workflows. On Node.js 24 (`.nvmrc`) and pnpm:

```bash
pnpm install
pnpm lint
pnpm test
```

`pnpm test` checks that the files the generators write (`lslt/pebble/generate.py`, `lslt/wear-os/generate.py`) are up to date. The `CI` workflow runs both on pull requests, next to the `Pebble` and `Wear OS` builds.

## Dependencies

[Renovate](https://docs.renovatebot.com) keeps the dependencies up to date, with `renovate.json` extending `smndhm/dev-config`'s preset: the npm packages, the GitHub Actions pinned to a commit, the Android Gradle plugin and the Gradle wrapper of `lslt/wear-os`, and `pebble-tool` in the Pebble workflows. Minor and patch updates are merged on their own once the `Renovate branch` workflow's checks (`pnpm lint`, `pnpm test`) pass, with the changesets of the updated watch faces. The ones that only the Pebble and Wear OS builds can check, Gradle, `@rebble/clay` and `pebble-tool`, go through a pull request, where those builds run.
