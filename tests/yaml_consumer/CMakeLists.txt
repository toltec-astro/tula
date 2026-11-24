cmake_minimum_required(VERSION 3.25)

project(tula_yaml_consumer LANGUAGES CXX)

find_package(tula 3.1 CONFIG REQUIRED COMPONENTS yaml)

add_executable(tula_yaml_consumer main.cpp)
target_compile_features(tula_yaml_consumer PRIVATE cxx_std_23)
target_link_libraries(tula_yaml_consumer PRIVATE tula::yaml)

enable_testing()
add_test(NAME tula_yaml_consumer COMMAND tula_yaml_consumer)
