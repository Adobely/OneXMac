// Temporary screen resolution preview for an Intel Mac desktop or graphical Recovery.
// Uses public CoreGraphics session settings only. Never writes display preferences.
#include <dlfcn.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <stdlib.h>
#include <unistd.h>
#include <signal.h>
#include <poll.h>

typedef uint32_t Display;
typedef const void *Mode;
typedef const void *Array;
typedef struct {
    int32_t (*active)(uint32_t, Display *, uint32_t *);
    uint32_t (*builtIn)(Display);
    uint32_t (*mirrored)(Display);
    double (*angle)(Display);
    Mode (*current)(Display);
    Array (*modes)(Display, const void *);
    long (*count)(Array);
    Mode (*at)(Array, long);
    void (*release)(const void *);
    size_t (*width)(Mode);
    size_t (*height)(Mode);
    size_t (*pw)(Mode);
    size_t (*ph)(Mode);
    double (*hz)(Mode);
    _Bool (*desktop)(Mode);
    int32_t (*begin)(void **);
    int32_t (*configure)(void *, Display, Mode, const void *);
    int32_t (*commit)(void *, uint32_t);
    int32_t (*cancel)(void *);
} API;

static int exact(API *a, Mode m, size_t w, size_t h) {
    return m && a->width(m) == w && a->height(m) == h && a->pw(m) == w && a->ph(m) == h;
}

// Do not silently choose a high frame rate or a different pixel size.
static Mode choose(API *a, Array modes, size_t w, size_t h) {
    Mode best = NULL;
    double rate = -1;
    for (long i = 0; i < a->count(modes); ++i) {
        Mode m = a->at(modes, i);
        if (!exact(a, m, w, h) || !a->desktop(m)) continue;
        double hz = a->hz(m);
        if (hz >= 0 && hz <= 60.1 && hz > rate) {
            best = m;
            rate = hz;
        }
    }
    return best;
}

static Display external(API *a, int verbose) {
    Display ids[16], target = 0;
    uint32_t count = 0, found = 0;
    if (a->active(16, ids, &count) || count >= 16) return 0;
    for (uint32_t i = 0; i < count; ++i) {
        Display d = ids[i];
        if (verbose) {
            Mode m = a->current(d);
            printf("%s%s ", a->builtIn(d) ? "Internal" : "External",
                   a->mirrored(d) ? " (mirrored)" : "");
            if (m) {
                printf("%zux%zu pixels, %zux%zu logical, %.2f Hz\n",
                       a->pw(m), a->ph(m), a->width(m), a->height(m), a->hz(m));
                a->release(m);
            } else puts("mode unavailable");
        }
        if (!a->builtIn(d) && !a->mirrored(d) && a->angle(d) == 0) {
            ++found;
            target = d;
        }
    }
    return found == 1 ? target : 0;
}

static int apply(API *a, Display d, Mode m) {
    void *cfg = NULL;
    if (a->begin(&cfg)) return 1;
    if (a->configure(cfg, d, m, NULL)) {
        a->cancel(cfg);
        return 1;
    }
    return a->commit(cfg, 1) != 0; // kCGConfigureForSession
}

static volatile sig_atomic_t stop;
static void interrupted(int sig) { (void)sig; stop = 1; }

static int run(API *a, size_t height) {
    Display d = external(a, 1);
    if (!d) {
        puts("Need exactly one active unmirrored, unrotated external output. No change.");
        return 1;
    }
    Array all = a->modes(d, NULL);
    Mode old = a->current(d);
    int rc = 1;
    if (!all || !old) goto done;
    Mode qhd = choose(a, all, 2560, 1440);
    Mode hd = choose(a, all, 1920, 1080);
    printf("Available 1x: 2560x1440=%s, 1920x1080=%s\n", qhd ? "yes" : "no", hd ? "yes" : "no");
    if (!height) { rc = 0; goto done; }
    size_t width = height == 1440 ? 2560 : 1920;
    Mode wanted = height == 1440 ? qhd : hd;
    if (!wanted || !isatty(STDIN_FILENO)) {
        puts("Requested mode or interactive terminal unavailable. No change.");
        goto done;
    }
    if (exact(a, old, width, height) && a->hz(old) <= 60.1) {
        puts("Already at the requested size. Check the capture preview canvas.");
        rc = 0;
        goto done;
    }
    signal(SIGINT, interrupted);
    signal(SIGTERM, interrupted);
    signal(SIGHUP, interrupted);
    if (stop || external(a, 0) != d || apply(a, d, wanted)) {
        puts("Display change refused.");
        goto done;
    }
    sleep(1);
    Mode now = a->current(d);
    int matched = exact(a, now, width, height);
    if (now) a->release(now);
    if (matched && !stop) {
        puts("Type KEEP and press Return within 15 seconds. Otherwise the old mode is requested.");
        fflush(stdout);
        struct pollfd input = { STDIN_FILENO, POLLIN, 0 };
        char answer[16];
        if (poll(&input, 1, 15000) > 0 && (input.revents & POLLIN) &&
            fgets(answer, sizeof(answer), stdin) && !strcmp(answer, "KEEP\n") && !stop) {
            puts("Kept for this session only.");
            rc = 0;
            goto done;
        }
    }
    if (external(a, 0) != d || apply(a, d, old))
        puts("Could not restore the earlier mode. Reconnect the capture device or restart.");
    else puts("Previous mode requested.");
done:
    if (old) a->release(old);
    if (all) a->release(all);
    return rc;
}

#ifndef TEST_CAPTURE
int main(int argc, char **argv) {
    if (argc != 2 || (strcmp(argv[1], "list") && strcmp(argv[1], "1440") && strcmp(argv[1], "1080"))) {
        puts("Usage: X1Capture list | 1440 | 1080");
        return 2;
    }
    API a = {0};
    void *cg = dlopen("/System/Library/Frameworks/CoreGraphics.framework/CoreGraphics", RTLD_NOW);
    void *cf = dlopen("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation", RTLD_NOW);
    if (!cg || !cf) { puts("Graphics frameworks unavailable. No change."); return 1; }
#define LOAD(lib, name, fn) do { a.name = dlsym(lib, #fn); \
    if (!a.name) { puts("Missing " #fn ". No change."); return 1; } } while(0)
    LOAD(cg, active, CGGetActiveDisplayList);
    LOAD(cg, builtIn, CGDisplayIsBuiltin);
    LOAD(cg, mirrored, CGDisplayIsInMirrorSet);
    LOAD(cg, angle, CGDisplayRotation);
    LOAD(cg, current, CGDisplayCopyDisplayMode);
    LOAD(cg, modes, CGDisplayCopyAllDisplayModes);
    LOAD(cf, count, CFArrayGetCount);
    LOAD(cf, at, CFArrayGetValueAtIndex);
    LOAD(cf, release, CFRelease);
    LOAD(cg, width, CGDisplayModeGetWidth);
    LOAD(cg, height, CGDisplayModeGetHeight);
    LOAD(cg, pw, CGDisplayModeGetPixelWidth);
    LOAD(cg, ph, CGDisplayModeGetPixelHeight);
    LOAD(cg, hz, CGDisplayModeGetRefreshRate);
    LOAD(cg, desktop, CGDisplayModeIsUsableForDesktopGUI);
    LOAD(cg, begin, CGBeginDisplayConfiguration);
    LOAD(cg, configure, CGConfigureDisplayWithDisplayMode);
    LOAD(cg, commit, CGCompleteDisplayConfiguration);
    LOAD(cg, cancel, CGCancelDisplayConfiguration);
    return run(&a, (size_t)atoi(argv[1]));
}
#endif
