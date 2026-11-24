cmake_minimum_required(VERSION 3.25)

project(
    tula
    VERSION 3.1.0
    DESCRIPTION "The C++ utility library for TolTEC"
    HOMEPAGE_URL "https://toltec-astro.github.io/tula"
    LANGUAGES CXX
)

include(CTest)
include(GNUInstallDirs)

find_package(TulaCMake 3 CONFIG REQUIRED)

option(TULA_ENABLE_OPENMP "Expose OpenMP through perflibs and GrPPI" OFF)

set(tula_export_targets)
set(tula_components core)
set(TULA_CONFIG_DEPENDENCIES "")
set(TULA_COMPONENT_REQUIREMENTS "{}")

add_library(tula_core INTERFACE)
add_library(tula::core ALIAS tula_core)
set_target_properties(tula_core PROPERTIES EXPORT_NAME core)
tula_cmake_target_defaults(TARGET tula_core)
target_include_directories(
    tula_core
    INTERFACE
        "$<BUILD_INTERFACE:${CMAKE_CURRENT_SOURCE_DIR}/include>"
        "$<INSTALL_INTERFACE:${CMAKE_INSTALL_INCLUDEDIR}>"
)
list(APPEND tula_export_targets tula_core)

# Declare a component: its option, the components it requires, the packages
# it finds and the targets it links. Each component is declared after the
# components it requires. The declaration is the only statement of the
# component's requirements in CMake: it checks them, links them, adds the
# package lookups to the installed tulaConfig.cmake, and records the enabled
# component's requirements in the installed tulaComponents.json.
function(tula_component name)
    cmake_parse_arguments(
        PARSE_ARGV 1 component "" "DESCRIPTION" "REQUIRES;PACKAGES;LINKS"
    )
    string(TOUPPER "${name}" upper)
    option(TULA_ENABLE_${upper} "${component_DESCRIPTION}" OFF)
    set(TULA_HAS_${upper} "${TULA_ENABLE_${upper}}" PARENT_SCOPE)
    set(tula_components ${tula_components} ${name} PARENT_SCOPE)
    if(NOT TULA_ENABLE_${upper})
        return()
    endif()

    set(links tula::core)
    set(requires_json "[]")
    foreach(required IN LISTS component_REQUIRES)
        string(TOUPPER "${required}" required_upper)
        if(NOT TULA_ENABLE_${required_upper})
            message(
                FATAL_ERROR
                "TULA_ENABLE_${upper} requires TULA_ENABLE_${required_upper}"
            )
        endif()
        list(APPEND links "tula::${required}")
        string(JSON index LENGTH "${requires_json}")
        string(JSON requires_json SET "${requires_json}" ${index} "\"${required}\"")
    endforeach()

    set(dependencies "${TULA_CONFIG_DEPENDENCIES}")
    foreach(package IN LISTS component_PACKAGES)
        separate_arguments(package_args UNIX_COMMAND "${package}")
        find_package(${package_args} CONFIG REQUIRED)
        string(APPEND dependencies "find_dependency(${package} CONFIG)\n")
    endforeach()
    set(TULA_CONFIG_DEPENDENCIES "${dependencies}" PARENT_SCOPE)

    add_library("tula_${name}" INTERFACE)
    add_library("tula::${name}" ALIAS "tula_${name}")
    set_target_properties("tula_${name}" PROPERTIES EXPORT_NAME "${name}")
    target_link_libraries(
        "tula_${name}"
        INTERFACE ${links} ${component_LINKS}
    )
    set(tula_export_targets ${tula_export_targets} "tula_${name}" PARENT_SCOPE)

    string(
        JSON requirements
        SET "${TULA_COMPONENT_REQUIREMENTS}" "${name}" "${requires_json}"
    )
    set(TULA_COMPONENT_REQUIREMENTS "${requirements}" PARENT_SCOPE)
endfunction()

tula_component(
    logging
    DESCRIPTION "Enable logging and formatting"
    PACKAGES TulaLogging
    LINKS tula_deps::logging
)
tula_component(
    perflibs
    DESCRIPTION "Enable Threads and optional OpenMP"
    PACKAGES TulaPerflibs
    LINKS tula_deps::perflibs
)
tula_component(
    eigen
    DESCRIPTION "Enable Eigen helpers"
    REQUIRES logging
    PACKAGES TulaEigen3
    LINKS tula_deps::eigen3
)
tula_component(
    yaml
    DESCRIPTION "Enable YAML-backed configuration"
    REQUIRES logging
    PACKAGES TulaYamlCpp
    LINKS tula_deps::yaml_cpp
)
tula_component(
    enum
    DESCRIPTION "Enable reflected enums and typed flags"
    REQUIRES logging
    PACKAGES TulaBitmask TulaMetaEnum
    LINKS tula_deps::bitmask tula_deps::meta_enum
)
tula_component(
    ecsv
    DESCRIPTION "Enable complete ECSV typed-table support"
    REQUIRES logging yaml eigen
    PACKAGES TulaCsvParser
    LINKS tula_deps::csv_parser
)
tula_component(
    netcdf
    DESCRIPTION "Enable NetCDF C++ helpers"
    REQUIRES eigen
    PACKAGES TulaNetcdfCxx4
    LINKS tula_deps::netcdf_cxx4
)
tula_component(
    cli
    DESCRIPTION "Enable command-line construction"
    REQUIRES logging enum
    PACKAGES TulaClipp
    LINKS tula_deps::clipp
)
tula_component(
    grppi
    DESCRIPTION "Enable parallel-pattern helpers"
    REQUIRES logging enum perflibs
    PACKAGES TulaGrppi
    LINKS tula_deps::grppi
)
tula_component(
    fitting
    DESCRIPTION "Enable Ceres-backed fitting helpers"
    REQUIRES logging eigen
    PACKAGES "Ceres 2.2"
    LINKS Ceres::ceres
)

if(TULA_ENABLE_OPENMP AND NOT TULA_ENABLE_PERFLIBS)
    message(FATAL_ERROR "TULA_ENABLE_OPENMP requires TULA_ENABLE_PERFLIBS")
endif()
set(TULA_HAS_OPENMP "${TULA_ENABLE_OPENMP}")
if(TULA_ENABLE_GRPPI AND TULA_ENABLE_OPENMP)
    target_compile_definitions(tula_grppi INTERFACE GRPPI_OMP)
endif()

tula_cmake_generate_config_header(
    TARGET tula_core
    INPUT "${CMAKE_CURRENT_SOURCE_DIR}/include/tula/config.h.in"
    OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/generated/tula/config.h"
    BUILD_INCLUDE_DIR "${CMAKE_CURRENT_BINARY_DIR}/generated"
)
set(TULA_PACKAGE_SPEC "" CACHE STRING "Concrete Spack package spec")
set(TULA_DAG_HASH "" CACHE STRING "Concrete Spack dependency DAG hash")
tula_cmake_generate_version_header(
    TARGET tula_core
    OUTPUT "${CMAKE_CURRENT_BINARY_DIR}/generated/tula/version.h"
    BUILD_INCLUDE_DIR "${CMAKE_CURRENT_BINARY_DIR}/generated"
    NAMESPACE "tula::build"
    VERSION "${PROJECT_VERSION}"
    SOURCE_DIR "${CMAKE_CURRENT_SOURCE_DIR}"
    PACKAGE_SPEC "${TULA_PACKAGE_SPEC}"
    DAG_HASH "${TULA_DAG_HASH}"
)

install(
    DIRECTORY include/
    DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}"
    PATTERN ".DS_Store" EXCLUDE
    PATTERN "config.h.in" EXCLUDE
)
install(
    FILES
        "${CMAKE_CURRENT_BINARY_DIR}/generated/tula/config.h"
        "${CMAKE_CURRENT_BINARY_DIR}/generated/tula/version.h"
    DESTINATION "${CMAKE_INSTALL_INCLUDEDIR}/tula"
)
tula_cmake_install_package(
    PACKAGE tula
    EXPORT tulaTargets
    NAMESPACE tula::
    VERSION "${PROJECT_VERSION}"
    TARGETS ${tula_export_targets}
    CONFIG_TEMPLATE "${CMAKE_CURRENT_SOURCE_DIR}/cmake/tulaConfig.cmake.in"
)
file(
    WRITE "${CMAKE_CURRENT_BINARY_DIR}/tulaComponents.json"
    "${TULA_COMPONENT_REQUIREMENTS}\n"
)
install(
    FILES "${CMAKE_CURRENT_BINARY_DIR}/tulaComponents.json"
    DESTINATION "${CMAKE_INSTALL_LIBDIR}/cmake/tula"
)

option(
    TULA_BUILD_TESTS
    "Compile and run the enabled Tula module surface"
    "${PROJECT_IS_TOP_LEVEL}"
)
if(TULA_BUILD_TESTS)
    set(
        TOLTECA_TEST_DATA_ROOT
        ""
        CACHE PATH
        "Path to the tolteca_test_data checkout used by real ECSV tests"
    )
    if(NOT TOLTECA_TEST_DATA_ROOT)
        set(_tolteca_test_data_candidate
            "${CMAKE_CURRENT_SOURCE_DIR}/../tolteca_test_data")
        if(IS_DIRECTORY "${_tolteca_test_data_candidate}")
            cmake_path(
                ABSOLUTE_PATH _tolteca_test_data_candidate
                NORMALIZE
                OUTPUT_VARIABLE TOLTECA_TEST_DATA_ROOT
            )
        endif()
    endif()
    add_subdirectory(tests)
endif()
