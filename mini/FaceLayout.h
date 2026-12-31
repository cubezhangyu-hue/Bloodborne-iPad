// SPDX-License-Identifier: GPL-3.0-or-later
#pragma once
#include <stdint.h>
#include <string.h>
// SDL3 positions 0..3 are south, east, west, north. These pair exchanges
// are self-inverse. They apply only to physical gamepads, never a PS4 replay.
enum { MiniPadAuto, MiniPadNormal, MiniPadAB, MiniPadXY, MiniPadBoth, MiniPadCount };
static inline int bb_default_face_pairs(const char *model) {
    // In Switch Pro mode the X5 reports east/south and north/west for
    // the Xbox-labeled bottom/right and left/top keys.
    // Other controllers (including other modes of the X5) keep SDL positions.
    return model && strcmp(model,"GameSir-X5 Lite_S")==0 ? 3 : 0;
}
static inline int bb_face_pairs(int mode,const char *model) {
    return mode>=MiniPadNormal && mode<MiniPadCount?mode-MiniPadNormal:bb_default_face_pairs(model);
}
static inline int bb_face_button(int pairs,int button) {
    return (unsigned)button<4u && (pairs&(1<<(button/2))) ? (button^1) : button;
}
