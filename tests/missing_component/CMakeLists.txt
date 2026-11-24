cmake_minimum_required(VERSION 3.25)

project(tula_missing_component LANGUAGES CXX)

# A component the installed Tula does not provide; configuring must fail.
set(
    TULA_MISSING_COMPONENT
    ""
    CACHE STRING
    "A Tula component that the installed package lacks"
)
if(TULA_MISSING_COMPONENT STREQUAL "")
    message(FATAL_ERROR "Set TULA_MISSING_COMPONENT")
endif()

find_package(
    tula 3.1 CONFIG REQUIRED
    COMPONENTS ${TULA_MISSING_COMPONENT}
)
