# Tula agent guide

Tula is the shared C++ utility library for TolTEC software: a component-based
CMake package with its own Spack recipe. Zhiyuan Ma <zhiyuanma@umass.edu> is
the maintainer.

## Read first

1. `design/spec.md`: the contract. Its domains are the guides in `docs/`, in
   the same order. TulaCMake's `design/spec.md` holds the build conventions
   Tula follows.
2. `design/decisions/`: the decision records. Only records with
   `status: "accepted"` are binding.
3. `design/architecture.md`: the mechanisms that realize the contract.
4. `docs/`: the user guides.

## Ownership

- Tula owns the `tula::` components, their variants and the edges between
  them, and the adapters that only Tula components use (`tula-bitmask`,
  `tula-meta-enum`, `tula-clipp`, `tula-grppi`).
- TulaCMake owns the build conventions and the shared `tula_deps::`
  adapters; Spack owns the concrete dependency graph;
  `tolteca_deploy` owns the deployment locations.

## Development

- Build and test from an activated `tolteca_deploy` development location:
  `just test` (package tests) and `just test-components` (each component
  alone), as `README.md` "Development" describes.
- A new component needs its variant and `requires()` edges in the recipe,
  a `tula_component()` call in `CMakeLists.txt` with the same requirements,
  a behavior test, and an installed consumer `tests/<component>_consumer/`,
  which makes it a `test-components` case.
- Follow the `tolteca-coding-guideline` skill for names, terms and
  docstrings, and the `design-records` skill for `design/`. The skills are in
  [`tolteca_agent`](https://github.com/toltec-astro/tolteca_helpdesk/tree/main/src/tolteca_agent/data/skills).
  In the TolTECA development workspace, also follow its workspace rules. Do
  not copy their text here.
