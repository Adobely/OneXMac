#include <efi.h>
#include <efilib.h>

// Observe the active console separately from the firmware's per-handle views.
// Never set a mode, access framebuffer memory or alter the GOP structures.
typedef EFI_GRAPHICS_OUTPUT_PROTOCOL Gop;
typedef EFI_GRAPHICS_OUTPUT_MODE_INFORMATION Info;

static BOOLEAN valid(const Gop *g)
{
    return g && g->Mode && g->Mode->Info && g->Mode->SizeOfInfo >= sizeof(Info) &&
           g->Mode->Mode < g->Mode->MaxMode;
}

static const CHAR16 *format(EFI_GRAPHICS_PIXEL_FORMAT fmt)
{
    switch (fmt) {
    case PixelRedGreenBlueReserved8BitPerColor: return L"RGBX";
    case PixelBlueGreenRedReserved8BitPerColor: return L"BGRX";
    case PixelBitMask: return L"MASK";
    case PixelBltOnly: return L"BLT";
    default: return L"?";
    }
}

static void describe(UINT32 id, const Info *i)
{
    Print(L"#%d: %dx%d  stride %d  %s", id, i->HorizontalResolution,
          i->VerticalResolution, i->PixelsPerScanLine, format(i->PixelFormat));
    if (i->PixelFormat < PixelBltOnly && i->HorizontalResolution > i->PixelsPerScanLine)
        Print(L"  WIDTH > STRIDE");
    Print(L"\n");
}

static void live(const Gop *g)
{
    const Info *i = g->Mode->Info;
    describe(g->Mode->Mode, i);
    Print(L"FB bytes: %ld", (UINT64)g->Mode->FrameBufferSize);
    if (!g->Mode->FrameBufferBase)
        Print(L"  no linear base");
    else if (i->PixelsPerScanLine && (i->PixelFormat == PixelRedGreenBlueReserved8BitPerColor ||
                                      i->PixelFormat == PixelBlueGreenRedReserved8BitPerColor)) {
        UINT64 rows = g->Mode->FrameBufferSize / 4 / i->PixelsPerScanLine;
        Print(L"  full rows at 32 bpp: %ld", rows);
        if (rows < i->VerticalResolution)
            Print(L"  SHORT");
    }
    Print(L"\n");
}

static void other_views(EFI_HANDLE app, const Gop *console)
{
    EFI_HANDLE *handles = NULL;
    UINTN n = 0;
    if (EFI_ERROR(BS->LocateHandleBuffer(ByProtocol, &GraphicsOutputProtocol, NULL,
                                         &n, &handles)))
        return;
    UINTN shown = 0;
    for (UINTN i = 0; i < n && shown < 3; ++i) {
        Gop *g = NULL;
        // OpenCore can route HandleProtocol to the console. GET_PROTOCOL
        // also lets us see if an underlying device reports different axes.
        EFI_STATUS s = BS->OpenProtocol(handles[i], &GraphicsOutputProtocol, (VOID **)&g,
                                       app, NULL, EFI_OPEN_PROTOCOL_GET_PROTOCOL);
        if (EFI_ERROR(s) || !valid(g) || g == console)
            continue;
        Print(L"Other GOP %d ", (UINT32)++shown);
        live(g);
    }
    BS->FreePool(handles);
}

EFI_STATUS efi_main(EFI_HANDLE app, EFI_SYSTEM_TABLE *system)
{
    InitializeLib(app, system);
    if (!ST->ConIn || !ST->ConOut)
        return EFI_UNSUPPORTED;
    Gop *console = NULL;
    EFI_STATUS s = BS->HandleProtocol(ST->ConsoleOutHandle, &GraphicsOutputProtocol,
                                      (VOID **)&console);
    if (EFI_ERROR(s) || !valid(console))
        console = NULL;
    UINT32 last = console ? (console->Mode->MaxMode - 1) / 8 : 0;
    UINT32 page = 0;
    for (;;) {
        ST->ConOut->ClearScreen(ST->ConOut);
        Print(L"OneXMac | X1 Panel Check | read only\n");
        if (console) {
            Print(L"Console GOP ");
            live(console);
        } else {
            Print(L"Console GOP unavailable\n");
        }
        other_views(app, console);
        if (console && console->QueryMode) {
            Print(L"QueryMode page %d/%d (firmware list, not the live mode)\n", page + 1, last + 1);
            for (UINT32 slot = 0; slot < 8; ++slot) {
                UINT32 id = page * 8 + slot;
                if (id >= console->Mode->MaxMode)
                    break;
                Info *info = NULL;
                UINTN size = 0;
                s = console->QueryMode(console, id, &size, &info);
                if (EFI_ERROR(s) || !info || size < sizeof(Info))
                    Print(L"#%d: query unavailable\n", id);
                else
                    describe(id, info);
                if (!EFI_ERROR(s) && info)
                    BS->FreePool(info);
            }
        }
        Print(L"N next   P previous   Esc return to OpenCore\n");
        UINTN index;
        EFI_INPUT_KEY key;
        if (EFI_ERROR(BS->WaitForEvent(1, &ST->ConIn->WaitForKey, &index)))
            break;
        s = ST->ConIn->ReadKeyStroke(ST->ConIn, &key);
        if (s == EFI_NOT_READY)
            continue;
        if (EFI_ERROR(s) || key.ScanCode == SCAN_ESC || key.UnicodeChar == 27)
            break;
        CHAR16 c = key.UnicodeChar;
        if ((c == L'n' || c == L'N') && page < last)
            ++page;
        if ((c == L'p' || c == L'P') && page)
            --page;
    }
    return EFI_SUCCESS;
}
