"""Install each Tula component alone against an activated development location.

Each component variant of the ``tula`` recipe has an installed consumer
``tests/<component>_consumer/``, and ``core`` has ``tests/core_consumer/``.
For each case the runner writes a Spack environment that includes the
location's configuration scope (recipes, host policy, compiler, development
checkouts) and installs into its own store. It installs
the root ``tula+<component>`` with the package tests, then checks:

- Spack's enabled variants equal the closure that Tula's CMake records in the
  installed ``tulaComponents.json`` (the recipe's ``requires()`` and the
  ``tula_component()`` calls agree);
- the consumer builds and runs against the install, outside Spack's build
  environment, and every package it finds is in the case's environment;
- requesting a component the install lacks fails ``find_package``;
- a core-only Tula has no library dependency.

A closure that enables ``perflibs`` runs with OpenMP off and on.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import yaml

# Boolean ``tula`` variants that are not components: the CMake build-system
# option and the OpenMP capability of perflibs.
NON_COMPONENT_VARIANTS = frozenset({"ipo", "openmp"})


class TestError(RuntimeError):
    """A component test failed."""


@dataclass(frozen=True)
class Case:
    """One installed ``tula`` root and its consumer."""

    component: str
    openmp: bool = False
    cache: dict[str, str] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return f"{self.component}_openmp" if self.openmp else self.component

    @property
    def spec(self) -> str:
        variants = "" if self.component == "core" else f"+{self.component}"
        return "tula" + variants + ("+openmp" if self.openmp else "")


@dataclass(frozen=True)
class Graph:
    """The concrete graph of an environment's ``tula`` root."""

    variants: dict[str, bool]
    names: frozenset[str]
    library_dependencies: frozenset[str]

    @classmethod
    def read(cls, environment: Path) -> Graph:
        lock = json.loads((environment / "spack.lock").read_text())
        specs = lock["concrete_specs"]
        (root,) = lock["roots"]
        names: set[str] = set()
        pending = [root["hash"]]
        seen: set[str] = set()
        while pending:
            dag_hash = pending.pop()
            if dag_hash not in seen:
                seen.add(dag_hash)
                names.add(specs[dag_hash]["name"])
                dependencies = specs[dag_hash].get("dependencies", [])
                pending.extend(d["hash"] for d in dependencies)
        node = specs[root["hash"]]
        # Recipe library edges are ("build", "link"); Spack's compiler
        # runtime edges are link only.
        libraries = {
            d["name"]
            for d in node.get("dependencies", [])
            if {"build", "link"} <= set(d["parameters"]["deptypes"])
        }
        variants = {k: v for k, v in node["parameters"].items() if isinstance(v, bool)}
        return cls(variants, frozenset(names), frozenset(libraries))

    @property
    def components(self) -> list[str]:
        """Component variants of the recipe, in name order."""
        return sorted(k for k in self.variants if k not in NON_COMPONENT_VARIANTS)

    @property
    def enabled(self) -> set[str]:
        """Component variants that are on."""
        return {k for k in self.components if self.variants[k]}


class Runner:
    """Run component cases against the activated location."""

    def __init__(self, tula: Path, build: Path):
        self.tula = tula
        self.build = build
        try:
            self.location_env = Path(os.environ["TOLTECA_CPP_ENV"])
            self.spack = str(Path(os.environ["SPACK_ROOT"]) / "bin" / "spack")
        except KeyError as error:
            msg = f"activate a development location first ({error.args[0]} unset)"
            raise TestError(msg) from None

    def _run(
        self, *args: str, check: bool = True, env: dict[str, str] | None = None
    ) -> subprocess.CompletedProcess:
        print("+", " ".join(args), flush=True)
        result = subprocess.run(
            args, text=True, capture_output=True, check=False, env=env
        )
        sys.stdout.write(result.stdout)
        sys.stderr.write(result.stderr)
        if check and result.returncode != 0:
            raise TestError(f"command failed ({result.returncode}): {args[:4]}")
        return result

    def _spack(self, environment: Path, *args: str, **kwargs):
        return self._run(self.spack, "-e", str(environment), *args, **kwargs)

    def concretize(self, case: Case) -> tuple[Path, Graph]:
        """Write and concretize the case's environment."""
        environment = self.build / case.name
        environment.mkdir(parents=True, exist_ok=True)
        manifest = {
            "spack": {
                # The location's own scope: recipes, host policy, compiler,
                # development checkouts. Not its upstream scope: its package
                # requirements pin Tula with every variant, and Spack cannot
                # reinstall a development package found in an upstream.
                "include": [str(self.location_env / "config")],
                "specs": [case.spec],
                "concretizer": {"unify": True, "reuse": False},
                "view": False,
                "config": {
                    "install_tree": {"root": str(self.build / "store")},
                    "build_stage": [str(environment / ".spack-stage")],
                },
            }
        }
        manifest_text = yaml.safe_dump(manifest, sort_keys=False)
        (environment / "spack.yaml").write_text(manifest_text)
        self._spack(environment, "concretize", "--force")
        graph = Graph.read(environment)
        if case.component == "core" and graph.library_dependencies:
            libraries = sorted(graph.library_dependencies)
            raise TestError(f"core-only tula has library dependencies: {libraries}")
        return environment, graph

    def check_requirements(self, case: Case, graph: Graph, prefix: Path) -> None:
        """Spack enables exactly the closure Tula's CMake records."""
        (path,) = prefix.glob("*/cmake/tula/tulaComponents.json")
        recorded: dict[str, list[str]] = json.loads(path.read_text())
        closure: set[str] = set()
        pending = [] if case.component == "core" else [case.component]
        while pending:
            component = pending.pop()
            if component not in closure:
                closure.add(component)
                pending.extend(recorded.get(component, []))
        if graph.enabled != closure or set(recorded) != graph.enabled:
            raise TestError(
                f"case {case.name}: Spack enables {sorted(graph.enabled)}; "
                f"Tula's CMake requires {sorted(closure)} "
                f"and records {sorted(recorded)}"
            )
        print(f"requirements {sorted(closure)}: recipe and CMake agree", flush=True)

    def configure_consumer(
        self, environment: Path, prefix: Path, source: Path, build: Path, *defines: str
    ) -> subprocess.CompletedProcess:
        """Configure a consumer of the install outside Spack's build environment.

        The consumer gets the compiler and macOS target Spack uses and only
        the install as prefix, without the caller's ``CMAKE_PREFIX_PATH`` and
        ``PKG_CONFIG_PATH``. Its configure step fails if it finds a package
        outside the case environment's prefixes.
        """
        cxx = self._spack(
            environment, "build-env", "tula", "--", "printenv", "SPACK_CXX"
        )
        # Spack sets the macOS target; Linux has none.
        target = self._spack(
            environment, "build-env", "tula", "--",
            "sh", "-c", 'echo "${MACOSX_DEPLOYMENT_TARGET-}"',
        ).stdout.strip()  # fmt: skip
        target_defines = [f"-DCMAKE_OSX_DEPLOYMENT_TARGET={target}"] if target else []
        prefixes = self._spack(environment, "find", "--format", "{prefix}")
        env = dict(os.environ)
        env.pop("CMAKE_PREFIX_PATH", None)
        env.pop("PKG_CONFIG_PATH", None)
        # CMake's default generator: every preset provides Make, none Ninja.
        return self._run(
            "cmake", "--fresh", "-S", str(source), "-B", str(build),
            "-DCMAKE_BUILD_TYPE=Release",
            f"-DCMAKE_CXX_COMPILER={cxx.stdout.strip()}",
            *target_defines,
            f"-DCMAKE_PREFIX_PATH={prefix}",
            f"-DCMAKE_PROJECT_INCLUDE={self.tula / 'tests/check_packages_found.cmake'}",
            f"-DPACKAGE_PREFIXES_ALLOWED={';'.join(prefixes.stdout.splitlines())}",
            *defines,
            check=False, env=env,
        )  # fmt: skip

    def build_consumer(self, environment: Path, case: Case, prefix: Path) -> None:
        source = self.tula / "tests" / f"{case.component}_consumer"
        build = self.build / "consumers" / case.name
        defines = [f"-D{k}={v}" for k, v in case.cache.items()]
        result = self.configure_consumer(environment, prefix, source, build, *defines)
        if result.returncode != 0:
            raise TestError(f"case {case.name}: configuring the consumer failed")
        self._run("cmake", "--build", str(build), "--parallel")
        self._run("ctest", "--test-dir", str(build), "--output-on-failure")

    def check_missing_component(
        self, environment: Path, case: Case, graph: Graph, prefix: Path
    ) -> None:
        """Requesting a component the install lacks fails ``find_package``."""
        missing = next(c for c in graph.components if not graph.variants[c])
        result = self.configure_consumer(
            environment, prefix,
            self.tula / "tests/missing_component",
            self.build / "consumers" / case.name / "missing",
            f"-DTULA_MISSING_COMPONENT={missing}",
        )  # fmt: skip
        if result.returncode == 0:
            raise TestError(f"case {case.name}: find_package accepted {missing}")
        if "tula_FOUND to FALSE" not in result.stdout + result.stderr:
            raise TestError(
                f"case {case.name}: configuring with {missing} failed "
                "for another reason"
            )
        print(f"missing component {missing}: find_package fails", flush=True)

    def run_case(self, case: Case, environment: Path, graph: Graph) -> None:
        start = time.monotonic()
        print(f"=== case {case.name}", flush=True)
        # A development spec keeps its hash while the checkout changes.
        self._spack(
            environment, "install", "--test=root", "--overwrite", "--yes-to-all",
            "--show-log-on-error",
        )  # fmt: skip
        prefix = Path(self._spack(environment, "location", "-i", "tula").stdout.strip())
        self.check_requirements(case, graph, prefix)
        self.build_consumer(environment, case, prefix)
        self.check_missing_component(environment, case, graph, prefix)
        elapsed = time.monotonic() - start
        print(f"=== case {case.name} passed in {elapsed:.0f}s", flush=True)

    def run_component(self, component: str) -> Graph:
        """Run a component's case; where perflibs is on, with OpenMP off and on."""
        environment, graph = self.concretize(Case(component))
        if not graph.variants.get("perflibs"):
            self.run_case(Case(component), environment, graph)
            return graph
        self.run_case(Case(component, cache={"EXPECT_OPENMP": "0"}), environment, graph)
        openmp = Case(component, openmp=True, cache={"EXPECT_OPENMP": "1"})
        self.run_case(openmp, *self.concretize(openmp))
        return graph

    def components(self, core: Graph) -> list[str]:
        """Return the component variants, checking each has a consumer."""
        missing = [
            c
            for c in ["core", *core.components]
            if not (self.tula / "tests" / f"{c}_consumer").is_dir()
        ]
        if missing:
            raise TestError(f"components without tests/<component>_consumer: {missing}")
        return core.components


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tula", type=Path, required=True, help="Tula checkout")
    parser.add_argument("--build", type=Path, required=True, help="output directory")
    parser.add_argument("--case", default="all", help="component name, or all")
    args = parser.parse_args()

    runner = Runner(args.tula.resolve(), args.build.resolve())
    components = runner.components(runner.run_component("core"))
    if args.case not in ["all", "core", *components]:
        raise TestError(f"unknown component {args.case}; known: {components}")
    for component in components:
        if args.case in ("all", component):
            runner.run_component(component)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except TestError as error:
        print(f"test-components: {error}", file=sys.stderr)
        sys.exit(1)
