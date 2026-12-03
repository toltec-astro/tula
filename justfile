set shell := ["bash", "-euo", "pipefail", "-c"]

root := justfile_directory()

default:
    @just --list

# Run from an activated tolteca_deploy development location that builds this
# checkout (TOLTECA_CPP_ENV). The real tune-report test needs the sibling
# tolteca_test_data checkout and must run and pass.
# Install Tula with its package tests in the activated location.
test:
    #!/usr/bin/env bash
    set -euo pipefail
    spack="$SPACK_ROOT/bin/spack"
    # A configured development build is reused without reconfiguring; clean
    # it so CMake configures the tests.
    "$spack" -e "$TOLTECA_CPP_ENV" clean tula
    "$spack" -e "$TOLTECA_CPP_ENV" install --test=root --overwrite --yes-to-all \
        --show-log-on-error tula
    prefix="$("$spack" -e "$TOLTECA_CPP_ENV" location -i tula)"
    log="$prefix/.spack/install-time-test-log.txt"
    grep -E "100% tests passed, 0 tests failed out of [1-9][0-9]*" "$log"
    required="$(grep -E 'Test +#[0-9]+: tula::ecsv_reader_real_tunes ' "$log" || true)"
    if [[ -z "$required" ]] || ! grep -q ' Passed ' <<<"$required"; then
        echo "tula::ecsv_reader_real_tunes did not run and pass" >&2
        exit 1
    fi
    printf '%s\n' "$required"

# Each case installs `tula+<component>` alone, against the activated location.
# Install each component alone and check its closure and installed consumer.
test-components case="all":
    # Spack keeps the caller's Python, not the runner's isolated one.
    SPACK_PYTHON="${SPACK_PYTHON:-$(command -v python3)}" \
    uv run --isolated --with pyyaml python \
        "{{ root }}/tests/run_component_tests.py" \
        --tula "{{ root }}" \
        --build "{{ root }}/build-component-tests" \
        --case "{{ case }}"
