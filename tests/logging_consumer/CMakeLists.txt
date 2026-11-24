cmake_minimum_required(VERSION 3.25)

project(tula_logging_consumer LANGUAGES CXX)

find_package(tula 3.1 CONFIG REQUIRED COMPONENTS logging)

add_executable(tula_logging_consumer main.cpp)
target_compile_features(tula_logging_consumer PRIVATE cxx_std_23)
target_link_libraries(tula_logging_consumer PRIVATE tula::logging)

enable_testing()
add_test(NAME tula_logging_consumer COMMAND tula_logging_consumer)
