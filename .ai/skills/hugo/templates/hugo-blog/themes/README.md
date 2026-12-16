# Vendored themes (hugo-blog)

The theme folders below are vendored into the `hugo-blog` template. The `.gitmodules` file in `hugo-blog/` declares PaperMod as a submodule at `themes/PaperMod`, but the committed copy is plain files, not a submodule gitlink.

| Folder | Theme name (`theme.toml`) | Upstream repository | Version / commit |
|---|---|---|---|
| `PaperMod/` | PaperMod | https://github.com/adityatelange/hugo-PaperMod (`.gitmodules` URL; `theme.toml` homepage) | unknown |
| `codemaster/` | Coder | https://github.com/luizdepra/hugo-coder (`theme.toml` homepage) | unknown |

- The folder name `codemaster` does not match the theme name `Coder`. Whether this copy is unmodified upstream code or a fork is unknown.

Provenance: these themes are copied into the template as plain files. Nothing in the copy records a version, tag or commit.

- Source URLs are the ones stated in the copy itself (see the table). Upstream repositories were reachable when this file was written (`git ls-remote` HEAD, 2026-12-16); that does not identify the vendored commit.
- Version and commit: **unknown** for every theme here.
- Changes made to a vendored theme are local modifications. Record them in this file.
- When re-vendoring or upgrading, record the upstream tag or commit SHA and the date here, and keep the upstream `LICENSE` with the copy.
