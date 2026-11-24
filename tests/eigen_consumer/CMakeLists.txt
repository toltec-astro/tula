cmake_minimum_required(VERSION 3.25)

project(tula_eigen_consumer LANGUAGES CXX)

find_package(tula 3.1 CONFIG REQUIRED COMPONENTS eigen)

add_executable(tula_eigen_consumer main.cpp)
target_compile_features(tula_eigen_consumer PRIVATE cxx_std_23)
target_link_libraries(tula_eigen_consumer PRIVATE tula::eigen)

enable_testing()
add_test(NAME tula_eigen_consumer COMMAND tula_eigen_consumer)
