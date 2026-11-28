cmake_minimum_required(VERSION 3.20)
project(fls_dsp LANGUAGES CXX)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)

add_library(fls_dsp STATIC
    src/acoustic_physics.cpp
    src/dc_blocker.cpp
    src/chirp_filter.cpp
    src/beamformer.cpp
    src/fresnel_beamformer.cpp
)
target_include_directories(fls_dsp PUBLIC include)
target_compile_options(fls_dsp PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(fls_dsp_golden src/golden_cli.cpp)
target_link_libraries(fls_dsp_golden PRIVATE fls_dsp)
target_compile_options(fls_dsp_golden PRIVATE -Wall -Wextra -Wpedantic -Werror)

add_executable(fls_dsp_sim src/sim_cli.cpp)
target_link_libraries(fls_dsp_sim PRIVATE fls_dsp)
target_compile_options(fls_dsp_sim PRIVATE -Wall -Wextra -Wpedantic -Werror)

enable_testing()
add_executable(test_dsp tests/test_dsp.cpp)
target_link_libraries(test_dsp PRIVATE fls_dsp)
target_compile_options(test_dsp PRIVATE -Wall -Wextra -Wpedantic -Werror)
add_test(NAME test_dsp COMMAND test_dsp)
