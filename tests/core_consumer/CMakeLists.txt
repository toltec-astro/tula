cmake_minimum_required(VERSION 3.25)

project(tula_core_consumer LANGUAGES CXX)

find_package(tula 3.1 CONFIG REQUIRED COMPONENTS core)

add_executable(tula_core_consumer main.cpp)
target_compile_features(tula_core_consumer PRIVATE cxx_std_23)
target_link_libraries(tula_core_consumer PRIVATE tula::core)

enable_testing()
add_test(NAME tula_core_consumer COMMAND tula_core_consumer)
