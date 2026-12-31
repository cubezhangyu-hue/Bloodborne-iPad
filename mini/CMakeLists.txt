# SPDX-License-Identifier: GPL-3.0-or-later
# iPad target adapted from bloodborne-native/bloodborne-ios, 2026-12-31.
cmake_minimum_required(VERSION 3.25)
project(BBMini LANGUAGES C OBJC)
set(CMAKE_XCODE_GENERATE_SCHEME ON)
get_filename_component(BBROOT "${CMAKE_CURRENT_SOURCE_DIR}/../bloodborne-ios" ABSOLUTE)
set(RT "${BBROOT}/runtime")
set(PREFIX "${RT}/deps/ios-arm64")
set(BB_CORE "ios" CACHE STRING "Core variant")
if(NOT BB_CORE MATCHES "^ios(-a20|-next)?$")
 message(FATAL_ERROR "Unknown core")
endif()
set(GPU "${RT}/out/${BB_CORE}/gpu")
# Always use the project's original illustration, including personal builds.
set(BB_ART "${CMAKE_CURRENT_SOURCE_DIR}/Brand.xcassets")
add_executable(BBMini MACOSX_BUNDLE MiniHome.m Moon.png "${BB_ART}" "${RT}/patches/Bloodborne.xml")
set(MENU_FONTS Typography/MenuHan.ttf Typography/OFL.txt Typography/FontOrigin.txt)
target_sources(BBMini PRIVATE ${MENU_FONTS})
set_source_files_properties(${MENU_FONTS} PROPERTIES MACOSX_PACKAGE_LOCATION Resources/Typography)
set_source_files_properties(Moon.png "${BB_ART}" PROPERTIES MACOSX_PACKAGE_LOCATION Resources)
set_source_files_properties("${RT}/patches/Bloodborne.xml" PROPERTIES MACOSX_PACKAGE_LOCATION Resources/patches)
set_target_properties(BBMini PROPERTIES
 MACOSX_BUNDLE_INFO_PLIST "${CMAKE_CURRENT_SOURCE_DIR}/AppInfo.plist"
 XCODE_ATTRIBUTE_TARGETED_DEVICE_FAMILY "2"
 XCODE_ATTRIBUTE_PRODUCT_BUNDLE_IDENTIFIER "local.bbipad.source.${TEAM}"
 XCODE_ATTRIBUTE_ASSETCATALOG_COMPILER_APPICON_NAME "AppIcon"
 XCODE_ATTRIBUTE_CLANG_ENABLE_OBJC_ARC YES
 XCODE_ATTRIBUTE_CLANG_ENABLE_MODULES YES
 XCODE_ATTRIBUTE_DEVELOPMENT_TEAM "${TEAM}"
 XCODE_ATTRIBUTE_CODE_SIGN_STYLE "Automatic"
 XCODE_ATTRIBUTE_SUPPORTS_MACCATALYST NO
 XCODE_ATTRIBUTE_LD_RUNPATH_SEARCH_PATHS "@executable_path/Frameworks"
 XCODE_ATTRIBUTE_ENABLE_BITCODE NO
 XCODE_ATTRIBUTE_DEAD_CODE_STRIPPING YES)
target_compile_options(BBMini PRIVATE -O2 -Wno-deprecated-declarations)
if(NOT CMAKE_OSX_SYSROOT MATCHES "[Ss]imulator")
 if(BB_ENTITLEMENTS)
   set_target_properties(BBMini PROPERTIES XCODE_ATTRIBUTE_CODE_SIGN_ENTITLEMENTS "${CMAKE_CURRENT_SOURCE_DIR}/${BB_ENTITLEMENTS}.entitlements")
 endif()
 target_sources(BBMini PRIVATE RuntimeEntry.c Landscape.m MiniPad.m "${BBROOT}/app/metal_test.m")
 target_link_libraries(BBMini PRIVATE "-framework MetalFX")
 target_compile_definitions(BBMini PRIVATE BB_IOS_IN_LAUNCHER=1)
 target_include_directories(BBMini PRIVATE "${PREFIX}/include" "${RT}/bbcpu/src")
 target_link_libraries(BBMini PRIVATE "${RT}/out/${BB_CORE}/libbbios.a" "${GPU}/libbbgpu.a" "${GPU}/third_party/sirit/src/libsirit.a")
 foreach(lib IN ITEMS spirv-cross-msl spirv-cross-glsl spirv-cross-core fmt miniz xxhash avformat avcodec swscale swresample avutil boost_container SDL3)
  target_link_libraries(BBMini PRIVATE "${PREFIX}/lib/lib${lib}.a")
 endforeach()
endif()
foreach(fw IN ITEMS AVFoundation AudioToolbox CoreAudio CoreBluetooth CoreFoundation CoreGraphics CoreHaptics CoreMedia CoreMotion CoreVideo Foundation GameController IOSurface Metal OpenGLES QuartzCore Security UIKit UniformTypeIdentifiers VideoToolbox)
 target_link_libraries(BBMini PRIVATE "-framework ${fw}")
endforeach()
target_link_libraries(BBMini PRIVATE -lc++ -lz -lbz2 -liconv)
