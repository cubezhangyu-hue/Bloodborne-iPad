// SPDX-License-Identifier: GPL-3.0-or-later
// A full-detail configuration is kept separately. A performance launch cannot
// overwrite the original user-selected LOD, shadows or post effects.
static NSString *effectPreset(const char *v) {
    if(v && !strcmp(v,"clear"))return @"model_lod=0\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=0\neffect_game_aa=1\neffect_dynamic_shadows=0\neffect_ssr=0\neffect_bloom=0\n";
    if(v && !strcmp(v,"lit"))return @"model_lod=0\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=1\neffect_game_aa=1\neffect_dynamic_shadows=0\neffect_ssr=0\neffect_bloom=0\n";
    if(v && !strcmp(v,"close"))return @"model_lod=-1\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=1\neffect_game_aa=1\neffect_dynamic_shadows=0\neffect_ssr=0\neffect_bloom=1\n";
    if(v && !strcmp(v,"detail"))return @"model_lod=0\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=1\neffect_game_aa=1\neffect_dynamic_shadows=1\neffect_ssr=1\neffect_bloom=1\n";
    if(v && !strcmp(v,"materials"))return @"model_lod=0\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=1\neffect_game_aa=1\neffect_dynamic_shadows=0\neffect_ssr=0\neffect_bloom=1\n";
    if(v && !strcmp(v,"middle"))return @"model_lod=1\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=1\neffect_game_aa=1\neffect_dynamic_shadows=0\neffect_ssr=0\neffect_bloom=1\n";
    if(v && !strcmp(v,"low"))return @"model_lod=1\neffect_dof=0\neffect_motion_blur=0\neffect_dynamic_shadows=0\neffect_ssr=0\n";
    if(v && (!strcmp(v,"min") || !strcmp(v,"aa")))return [@"model_lod=2\neffect_chromatic_aberration=0\neffect_dof=0\neffect_motion_blur=0\neffect_ssao=0\neffect_game_aa=0\neffect_dynamic_shadows=0\neffect_ssr=0\neffect_bloom=0\n" stringByReplacingOccurrencesOfString:@"effect_game_aa=0" withString:!strcmp(v,"aa")?@"effect_game_aa=1":@"effect_game_aa=0"];
    return @"";
}
