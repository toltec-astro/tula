#include <tula/config.h>
#include <tula/logging.h>

int main()
{
    static_assert(TULA_HAS_LOGGING == 1);
    tula::logging::init(false);
    SPDLOG_INFO("tula logging consumer");
    return 0;
}
