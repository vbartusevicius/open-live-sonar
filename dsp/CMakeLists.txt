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
    src/mimo_fdm.cpp
    src/display_processor.cpp
)
target_include_directories(fls_dsp PUBLIC include)
target_compile_options(fls_dsp PRIVATE -Wall -Wextra -Wpedantic -Werror)

if(EMSCRIPTEN)
    add_executable(fls_dsp_wasm src/wasm_api.cpp)
    target_link_libraries(fls_dsp_wasm PRIVATE fls_dsp)
    target_compile_options(fls_dsp_wasm PRIVATE -Wall -Wextra -Wpedantic -Werror)
    set_target_properties(fls_dsp_wasm PROPERTIES
        OUTPUT_NAME "fls_dsp"
        SUFFIX ".mjs"
    )
    target_link_options(fls_dsp_wasm PRIVATE
        "SHELL:-sMODULARIZE=1"
        "SHELL:-sEXPORT_ES6=1"
        "SHELL:-sENVIRONMENT=web,webview"
        "SHELL:-sALLOW_MEMORY_GROWTH=1"
        "SHELL:-sNO_EXIT_RUNTIME=1"
        "SHELL:-sEXPORTED_FUNCTIONS=['_malloc','_free','_fls_sound_speed_mps','_fls_absorption_db_per_m','_fls_beamwidth_deg','_fls_processor_create','_fls_processor_destroy','_fls_processor_reset','_fls_processor_process','_fls_beamform_pixel']"
        "SHELL:-sEXPORTED_RUNTIME_METHODS=['HEAPU8','HEAPU16','HEAP16']"
    )
else()
    add_executable(fls_dsp_golden src/golden_cli.cpp)
    target_link_libraries(fls_dsp_golden PRIVATE fls_dsp)
    target_compile_options(fls_dsp_golden PRIVATE -Wall -Wextra -Wpedantic -Werror)

    add_executable(fls_dsp_sim src/sim_cli.cpp)
    target_link_libraries(fls_dsp_sim PRIVATE fls_dsp)
    target_compile_options(fls_dsp_sim PRIVATE -Wall -Wextra -Wpedantic -Werror)

    add_executable(fls_dsp_mimo_sim src/mimo_cli.cpp)
    target_link_libraries(fls_dsp_mimo_sim PRIVATE fls_dsp)
    target_compile_options(fls_dsp_mimo_sim PRIVATE -Wall -Wextra -Wpedantic -Werror)

    enable_testing()
    add_executable(test_dsp tests/test_dsp.cpp)
    target_link_libraries(test_dsp PRIVATE fls_dsp)
    target_compile_options(test_dsp PRIVATE -Wall -Wextra -Wpedantic -Werror)
    add_test(NAME test_dsp COMMAND test_dsp)

    add_executable(test_mimo_fdm tests/test_mimo_fdm.cpp)
    target_link_libraries(test_mimo_fdm PRIVATE fls_dsp)
    target_compile_options(test_mimo_fdm PRIVATE -Wall -Wextra -Wpedantic -Werror)
    add_test(NAME test_mimo_fdm COMMAND test_mimo_fdm)
endif()
