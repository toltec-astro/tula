#include <tula/config.h>
#include <tula/eigen.h>

#include <vector>

int main()
{
    static_assert(TULA_HAS_EIGEN == 1);
    const Eigen::Vector3d values{1.0, 2.0, 3.0};
    const auto copied = tula::eigen_utils::to_stdvec(values);
    return copied == std::vector<double>{1.0, 2.0, 3.0} ? 0 : 1;
}
