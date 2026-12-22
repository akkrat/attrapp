// Minimal UIKit/CoreAnimation accelerator injected into apps under Attrapp's turbo mode.
// Disables UIKit animations and accelerates CoreAnimation layers so transitions finish
// immediately and XCTest idle waits drop. Visual effects (blur, shadows, rasterization)
// stay intact by default so on-demand XCUIScreen/XCUIElement snapshots remain pixel-faithful;
// set ATTRAPP_STRIP_FX=1 to also strip blur/shadow passes.
#import <UIKit/UIKit.h>
#import <QuartzCore/QuartzCore.h>
#import <objc/runtime.h>
#import <stdlib.h>
#import <string.h>

static void (*origSetAnimationsEnabled)(id, SEL, BOOL);
static void TurboSetAnimationsEnabled(id self, SEL _cmd, BOOL enabled) {
    origSetAnimationsEnabled(self, _cmd, NO);
}

static void (*origBecomeKeyWindow)(id, SEL);
static void TurboBecomeKeyWindow(UIWindow *self, SEL _cmd) {
    origBecomeKeyWindow(self, _cmd);
    self.layer.speed = 100.0f;
}

static void (*origSetEffect)(id, SEL, UIVisualEffect *);
static void TurboSetEffect(UIVisualEffectView *self, SEL _cmd, UIVisualEffect *effect) {
    origSetEffect(self, _cmd, nil);
}

static void (*origSetShadowOpacity)(id, SEL, float);
static void TurboSetShadowOpacity(CALayer *self, SEL _cmd, float opacity) {
    origSetShadowOpacity(self, _cmd, 0.0f);
}

static void (*origSetShouldRasterize)(id, SEL, BOOL);
static void TurboSetShouldRasterize(CALayer *self, SEL _cmd, BOOL flag) {
    origSetShouldRasterize(self, _cmd, NO);
}

static void SwizzleMethod(Class cls, SEL sel, IMP replacement, IMP *original, BOOL classMethod) {
    Method method = classMethod ? class_getClassMethod(cls, sel) : class_getInstanceMethod(cls, sel);
    if (!method) return;
    *original = method_setImplementation(method, replacement);
}

__attribute__((constructor))
static void AttrappTurboUIInit(void) {
    const char *enabled = getenv("ATTRAPP_TURBO_UI");
    if (!enabled || strcmp(enabled, "1") != 0) return;
    @autoreleasepool {
        SwizzleMethod(UIView.class, @selector(setAnimationsEnabled:), (IMP)TurboSetAnimationsEnabled,
                      (IMP *)&origSetAnimationsEnabled, YES);
        [UIView setAnimationsEnabled:NO];
        SwizzleMethod(UIWindow.class, @selector(becomeKeyWindow), (IMP)TurboBecomeKeyWindow,
                      (IMP *)&origBecomeKeyWindow, NO);
        const char *stripFx = getenv("ATTRAPP_STRIP_FX");
        if (stripFx && strcmp(stripFx, "1") == 0) {
            SwizzleMethod(UIVisualEffectView.class, @selector(setEffect:), (IMP)TurboSetEffect,
                          (IMP *)&origSetEffect, NO);
            SwizzleMethod(CALayer.class, @selector(setShadowOpacity:), (IMP)TurboSetShadowOpacity,
                          (IMP *)&origSetShadowOpacity, NO);
            SwizzleMethod(CALayer.class, @selector(setShouldRasterize:), (IMP)TurboSetShouldRasterize,
                          (IMP *)&origSetShouldRasterize, NO);
        }
    }
}
