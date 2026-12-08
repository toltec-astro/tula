cmake_minimum_required(VERSION 3.20)
project(tula
    DESCRIPTION
        "The C++ utility library for TolTEC"
    HOMEPAGE_URL
        "https://toltec-astro.github.io/tula"
    LANGUAGES CXX
    )

# Tula at this commit is headers only. It links no dependency: each consumer
# finds the libraries of the headers it uses.
include(GNUInstallDirs)
include(CMakePackageConfigHelpers)

set(TULA_INSTALL_CMAKEDIR "${CMAKE_INSTALL_LIBDIR}/cmake/tula")

add_library(tula_headers INTERFACE)
set_target_properties(tula_headers PROPERTIES EXPORT_NAME headers)
target_include_directories(tula_headers
    INTERFACE
        "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>"
        "$<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>"
    )
# Consumers precompile every Tula header, in this order.
file(GLOB_RECURSE TULA_HEADER_FILES
    RELATIVE "${CMAKE_CURRENT_SOURCE_DIR}/include"
    "${CMAKE_CURRENT_SOURCE_DIR}/include/tula/*.h")
list(TRANSFORM TULA_HEADER_FILES REPLACE "^(.+)$" "<\\1>")
target_precompile_headers(tula_headers INTERFACE ${TULA_HEADER_FILES})
add_library(tula::headers ALIAS tula_headers)

install(DIRECTORY include/tula DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}")
install(TARGETS tula_headers EXPORT tulaTargets)
install(EXPORT tulaTargets
    NAMESPACE tula::
    DESTINATION "${TULA_INSTALL_CMAKEDIR}")
configure_package_config_file(
    cmake/tulaConfig.cmake.in
    "${CMAKE_CURRENT_BINARY_DIR}/tulaConfig.cmake"
    INSTALL_DESTINATION "${TULA_INSTALL_CMAKEDIR}")
install(FILES "${CMAKE_CURRENT_BINARY_DIR}/tulaConfig.cmake"
    DESTINATION "${TULA_INSTALL_CMAKEDIR}")
