#include <tula/config.h>
#include <tula/config/yamlconfig.h>

#include <tuple>

int main()
{
    static_assert(TULA_HAS_YAML == 1);
    const auto config =
        tula::config::YamlConfig::from_str("runtime: {workers: 4}\n");
    return config.get_typed<int>(std::tuple{"runtime", "workers"}) == 4 ? 0 : 1;
}
