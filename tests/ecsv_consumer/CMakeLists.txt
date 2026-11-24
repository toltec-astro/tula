cmake_minimum_required(VERSION 3.25)

project(tula_ecsv_consumer LANGUAGES CXX)

find_package(tula 3.1 CONFIG REQUIRED COMPONENTS ecsv)

add_executable(tula_ecsv_consumer main.cpp)
target_compile_features(tula_ecsv_consumer PRIVATE cxx_std_23)
target_link_libraries(tula_ecsv_consumer PRIVATE tula::ecsv)

enable_testing()
add_test(NAME tula_ecsv_consumer COMMAND tula_ecsv_consumer)
