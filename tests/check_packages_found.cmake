# Included after a test consumer's project() call (CMAKE_PROJECT_INCLUDE).
# At the end of the configure step, every package found in config mode,
# including those that other packages' configs found, must lie under one of
# PACKAGE_PREFIXES_ALLOWED.
include_guard(GLOBAL)

function(check_packages_found)
    get_property(packages GLOBAL PROPERTY PACKAGES_FOUND)
    list(REMOVE_DUPLICATES packages)
    set(outside "")
    foreach(package IN LISTS packages)
        set(dir "${${package}_DIR}")
        if(NOT dir)
            continue()
        endif()
        message(STATUS "Found ${package} in ${dir}")
        foreach(prefix IN LISTS PACKAGE_PREFIXES_ALLOWED)
            cmake_path(IS_PREFIX prefix "${dir}" NORMALIZE inside)
            if(inside)
                break()
            endif()
        endforeach()
        if(NOT inside)
            list(APPEND outside "${package}: ${dir}")
        endif()
    endforeach()
    if(outside)
        list(JOIN outside "\n  " outside)
        message(
            FATAL_ERROR
            "Packages found outside the test environment:\n  ${outside}"
        )
    endif()
endfunction()

cmake_language(
    DEFER DIRECTORY "${CMAKE_SOURCE_DIR}"
    CALL check_packages_found
)
