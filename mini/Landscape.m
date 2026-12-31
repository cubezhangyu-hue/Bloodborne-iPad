// SPDX-License-Identifier: GPL-3.0-or-later
// Adapted from bloodborne-native/bloodborne-ios for iPad, 2026-12-31.
/* The game plays in landscape, the launcher stays as the player holds it (app_main.c,
 * bb_ios_start_game). A black window that allows only landscape covers the launcher first and the
 * scene turns under it, so the launcher's page is never seen sideways; the game's window then
 * opens over it at the landscape size, and SDL's window refuses portrait (SDL_HINT_ORIENTATIONS). */
#import <UIKit/UIKit.h>

@interface BBLandscapeCover : UIViewController
@end

@implementation BBLandscapeCover
- (UIInterfaceOrientationMask)supportedInterfaceOrientations {
    return UIInterfaceOrientationMaskLandscape;
}
- (BOOL)prefersStatusBarHidden {
    return YES;
}
@end

static UIWindow *cover;

void bb_ios_landscape(void) {
    UIWindowScene *scene = nil;
    for (UIScene *candidate in UIApplication.sharedApplication.connectedScenes)
        if ([candidate isKindOfClass:UIWindowScene.class]) {
            scene = (UIWindowScene *)candidate;
            break;
        }
    if (!scene) return;
    for (UIWindow *window in scene.windows) {
        if (![NSStringFromClass(window.rootViewController.class) isEqual:@"MiniHome"]) continue;
        window.hidden = YES;
        window.rootViewController = nil;
    }
    BBLandscapeCover *controller = [BBLandscapeCover new];
    controller.view.backgroundColor = UIColor.blackColor;
    cover = [[UIWindow alloc] initWithWindowScene:scene];
    cover.backgroundColor = UIColor.blackColor;
    cover.rootViewController = controller;
    [cover makeKeyAndVisible];
    [controller setNeedsUpdateOfSupportedInterfaceOrientations];
    if (!UIInterfaceOrientationIsLandscape(scene.effectiveGeometry.interfaceOrientation)) {
        UIWindowSceneGeometryPreferencesIOS *landscape =
            [[UIWindowSceneGeometryPreferencesIOS alloc] initWithInterfaceOrientations:UIInterfaceOrientationMaskLandscape];
        [scene requestGeometryUpdateWithPreferences:landscape
                                       errorHandler:^(NSError *error) {
                                           NSLog(@"Landscape: the rotation was refused: %@", error);
                                       }];
    }
    /* The rotation finishes on the main run loop: at most a second. */
    for (int i = 0; i < 100 && !UIInterfaceOrientationIsLandscape(scene.effectiveGeometry.interfaceOrientation); ++i)
        CFRunLoopRunInMode(kCFRunLoopDefaultMode, 0.01, true);
    printf("iOS PoC: landscape %s\n", UIInterfaceOrientationIsLandscape(scene.effectiveGeometry.interfaceOrientation) ? "set" : "not set");
}

/* The screen's size in pixels, landscape (wider than tall): the game's output takes its shape. */
void bb_ios_screen_pixels(int *width, int *height) {
    const CGRect bounds = UIScreen.mainScreen.nativeBounds;
    const int a = (int)bounds.size.width, b = (int)bounds.size.height;
    *width = a > b ? a : b;
    *height = a > b ? b : a;
}
