# Changesets

Each pull request that changes a watch face adds a changeset: which watch face, a patch, minor or major bump, and a line for its CHANGELOG.

```bash
pnpm changeset
```

On `main`, the `Release` workflow opens a "Version watch faces" pull request that bumps the versions and writes the CHANGELOGs. Merging it publishes the watch faces whose version changed on the Pebble appstore, visible at once. See the README, Releasing.
