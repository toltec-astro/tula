#include <tula/config.h>
#include <tula/ecsv/hdr.h>

#include <sstream>

int main()
{
    static_assert(TULA_HAS_ECSV == 1);
    std::stringstream content;
    content << "# %ECSV 0.9\n"
               "# ---\n"
               "# datatype:\n"
               "# - {name: value, datatype: float64}\n"
               "value\n"
               "1.25\n";
    const auto header = tula::ecsv::ECSVHeader::read(content);
    return header.size() == 1 ? 0 : 1;
}
