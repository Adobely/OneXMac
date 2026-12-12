// X1 Air, x86_64 macOS. No mode switching, no main-display fallback.
// Local build on macOS: xcrun clang -Wall -Wextra -O2 X1Panel.c -o X1Panel
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <dlfcn.h>
#include <unistd.h>

typedef uint32_t Display;
typedef struct {
    int32_t (*list)(uint32_t, Display *, uint32_t *);
    uint32_t (*active)(Display);
    uint32_t (*builtin)(Display);
    uint32_t (*mirror)(Display);
    uint32_t (*vendor)(Display);
    uint32_t (*model)(Display);
    double (*rotation)(Display);
    size_t (*width)(Display);
    size_t (*height)(Display);
    void *(*copyMode)(Display);
    size_t (*pixelWidth)(void *);
    size_t (*pixelHeight)(void *);
    void (*releaseMode)(void *);
    int32_t (*rotate)(Display, int32_t);
} API;

typedef struct {
    Display id;
    char key[40];
    int deg;
    size_t width, height;
} Panel;

static int panel(API *a, Panel *p) {
    Display ds[32] = {0}, d = 0;
    uint32_t n = 0;
    if (a->list(32, ds, &n) || n >= 32) {
        fprintf(stderr, "Cannot enumerate displays.\n");
        return 1;
    }
    for (uint32_t i = 0; i < n; i++) {
        if (!a->builtin(ds[i])) continue;
        if (!ds[i] || d) {
            fprintf(stderr, "Ambiguous built-in displays.\n");
            return 1;
        }
        d = ds[i];
    }
    if (!d || !a->active(d) || a->mirror(d)) {
        fprintf(stderr, "Need one active built-in display with mirroring off.\n");
        return 1;
    }
    double angle = a->rotation(d);
    if (angle != 0 && angle != 90 && angle != 180 && angle != 270) {
        fprintf(stderr, "Unrecognised original orientation.\n");
        return 1;
    }
    p->width = a->width(d);
    p->height = a->height(d);
    if (!p->width || !p->height) return 1;
    p->id = d;
    p->deg = (int)angle;
    snprintf(p->key, sizeof p->key, "%08x-%08x-%08x", a->vendor(d), a->model(d), d);
    return 0;
}

static int run(API *a, int argc, char **argv) {
    Panel p;
    if (panel(a, &p)) return 1;
    if (argc == 2 && !strcmp(argv[1], "inspect")) {
        void *mode = a->copyMode(p.id);
        if (!mode) return 1;
        printf("%s %d %zu %zu %zu %zu\n", p.key, p.deg, p.width, p.height,
               a->pixelWidth(mode), a->pixelHeight(mode));
        a->releaseMode(mode);
        return 0;
    }
    if (argc != 4 || strcmp(argv[1], "set") || strcmp(argv[2], p.key) ||
        (strcmp(argv[3], "0") && strcmp(argv[3], "90") &&
         strcmp(argv[3], "180") && strcmp(argv[3], "270"))) {
        fprintf(stderr, "Display identity changed or invalid arguments.\n");
        return 2;
    }
    int angle = atoi(argv[3]);
    if (p.deg == angle) return 0;
    if (!a->rotate) {
        fprintf(stderr, "SkyLight rotation unavailable. Try System Settings > Displays.\n");
        return 1;
    }
    int32_t err = a->rotate(p.id, angle);
    if (err) fprintf(stderr, "SLSSetDisplayRotation returned %d.\n", err);
    return err != 0;
}

#ifndef TEST_PANEL
int main(int argc, char **argv) {
    if (!geteuid()) { fprintf(stderr, "Run in the desktop session without sudo.\n"); return 1; }
    void *cg = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_NOW);
    if (!cg) { fprintf(stderr, "CoreGraphics unavailable.\n"); return 1; }
    API a = {0};
#define LOAD(field, symbol) do { \
    a.field = dlsym(cg, symbol); \
    if (!a.field) { fprintf(stderr, "Missing %s\n", symbol); return 1; } \
} while (0)
    LOAD(list, "CGGetOnlineDisplayList");
    LOAD(active, "CGDisplayIsActive");
    LOAD(builtin, "CGDisplayIsBuiltin");
    LOAD(mirror, "CGDisplayIsInMirrorSet");
    LOAD(vendor, "CGDisplayVendorNumber");
    LOAD(model, "CGDisplayModelNumber");
    LOAD(rotation, "CGDisplayRotation");
    LOAD(width, "CGDisplayPixelsWide");
    LOAD(height, "CGDisplayPixelsHigh");
    LOAD(copyMode, "CGDisplayCopyDisplayMode");
    LOAD(pixelWidth, "CGDisplayModeGetPixelWidth");
    LOAD(pixelHeight, "CGDisplayModeGetPixelHeight");
    LOAD(releaseMode, "CGDisplayModeRelease");
    if (argc == 4) {
        void *sl = dlopen("/System/Library/PrivateFrameworks/SkyLight.framework/SkyLight", RTLD_LAZY);
        if (sl) a.rotate = dlsym(sl, "SLSSetDisplayRotation");
    }
    return run(&a, argc, argv);
}
#endif
