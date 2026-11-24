#include <tula/config.h>
#include <tula/meta.h>

int main()
{
    // A core-only install enables no other component.
    static_assert(TULA_HAS_LOGGING == 0);
    static_assert(TULA_HAS_YAML == 0);
    static_assert(TULA_HAS_ECSV == 0);
    static_assert(TULA_HAS_EIGEN == 0);
    static_assert(TULA_HAS_NETCDF == 0);
    static_assert(TULA_HAS_ENUM == 0);
    static_assert(TULA_HAS_CLI == 0);
    static_assert(TULA_HAS_PERFLIBS == 0);
    static_assert(TULA_HAS_OPENMP == 0);
    static_assert(TULA_HAS_GRPPI == 0);
    static_assert(TULA_HAS_FITTING == 0);
    return 0;
}
