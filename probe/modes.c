#include <efi.h>
#include <efilib.h>

// Use the same console GOP that OpenCore hands off, without guessing a connector.
static BOOLEAN usable(EFI_GRAPHICS_OUTPUT_PROTOCOL *gop)
{
    return gop && gop->Mode && gop->Mode->Info && gop->QueryMode && gop->SetMode &&
           gop->Mode->Mode < gop->Mode->MaxMode;
}

static EFI_INPUT_KEY read_key(UINTN seconds)
{
    EFI_SIMPLE_TEXT_IN_PROTOCOL *input = ST->ConIn;
    EFI_INPUT_KEY key = {0};
    EFI_EVENT events[2] = {NULL, input->WaitForKey};
    UINTN which;
    if (seconds) {
        if (EFI_ERROR(BS->CreateEvent(EVT_TIMER, TPL_CALLBACK, NULL, NULL, &events[0])))
            return key;
        if (EFI_ERROR(BS->SetTimer(events[0], TimerRelative, seconds * 10000000ULL))) {
            BS->CloseEvent(events[0]);
            return key;
        }
    }
    EFI_EVENT *active = seconds ? events : &events[1];
    while (!EFI_ERROR(BS->WaitForEvent(seconds ? 2 : 1, active, &which)) && (!seconds || which == 1)) {
        EFI_STATUS status = input->ReadKeyStroke(input, &key);
        if (status != EFI_NOT_READY)
            break;
    }
    if (seconds)
        BS->CloseEvent(events[0]);
    return key;
}

static BOOLEAN query(EFI_GRAPHICS_OUTPUT_PROTOCOL *gop, UINT32 id,
                     EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *mode)
{
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *info = NULL;
    UINTN size = 0;
    EFI_STATUS status = gop->QueryMode(gop, id, &size, &info);
    if (EFI_ERROR(status) || !info)
        return FALSE;
    BOOLEAN valid = size >= sizeof(*info);
    if (valid)
        *mode = *info;
    BS->FreePool(info);
    return valid;
}

static void current(EFI_GRAPHICS_OUTPUT_PROTOCOL *gop)
{
    EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *info = gop->Mode->Info;
    Print(L"Console GOP #%d: %dx%d, stride %d pixels\n", gop->Mode->Mode,
          info->HorizontalResolution, info->VerticalResolution, info->PixelsPerScanLine);
}

// OpenCore restores the original mode after an EFI tool returns. Use this
// only to discover a visible mode, then request that mode in config.plist.
static BOOLEAN preview(EFI_GRAPHICS_OUTPUT_PROTOCOL *gop, UINT32 next)
{
    UINT32 original = gop->Mode->Mode;
    if (next == original)
        return TRUE;

    EFI_STATUS status = gop->SetMode(gop, next);
    if (!EFI_ERROR(status) && usable(gop) && gop->Mode->Mode == next) {
        current(gop);
        Print(L"Preview only. Restoring in 10 seconds or on any key.\n");
        read_key(10);
    }
    EFI_STATUS restored = gop->SetMode(gop, original);
    if (EFI_ERROR(restored) || !usable(gop))
        return FALSE;
    if (EFI_ERROR(status)) {
        Print(L"Could not select this mode: %r. Press any key.\n", status);
        read_key(10);
    }
    return TRUE;
}

EFI_STATUS efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *system)
{
    InitializeLib(image, system);
    if (!ST->ConIn || !ST->ConIn->WaitForKey || !ST->ConOut)
        return EFI_UNSUPPORTED;

    EFI_GRAPHICS_OUTPUT_PROTOCOL *gop = NULL;
    EFI_STATUS status = BS->HandleProtocol(ST->ConsoleOutHandle, &GraphicsOutputProtocol, (VOID **)&gop);
    if (EFI_ERROR(status) || !usable(gop)) {
        Print(L"Console GOP unavailable. Mode unchanged. Press any key to return.\n");
        read_key(20);
        return EFI_SUCCESS;
    }

    UINT32 page = gop->Mode->Mode / 8;
    for (;;) {
        ST->ConOut->ClearScreen(ST->ConOut);
        Print(L"OneXMac | Display modes before macOS\n");
        current(gop);
        Print(L"Page %d/%d    N next   P previous   Esc return\n\n",
              page + 1, (gop->Mode->MaxMode - 1) / 8 + 1);
        UINT32 entries[8];
        UINTN count = 0;
        for (UINT32 slot = 0; slot < 8; ++slot) {
            UINT32 id = page * 8 + slot;
            if (id >= gop->Mode->MaxMode)
                break;
            EFI_GRAPHICS_OUTPUT_MODE_INFORMATION info;
            if (!query(gop, id, &info) || info.PixelFormat >= PixelBltOnly ||
                info.PixelsPerScanLine < info.HorizontalResolution ||
                !info.HorizontalResolution || !info.VerticalResolution)
                continue;
            entries[count++] = id;
            Print(L"%d  %dx%d   stride %d   GOP #%d %s\n", (UINT32)count,
                  info.HorizontalResolution, info.VerticalResolution, info.PixelsPerScanLine,
                  id, id == gop->Mode->Mode ? L"(current)" : L"");
        }
        Print(L"\nNumber: 10-second preview only. Esc: return to OpenCore.\n");
        EFI_INPUT_KEY key = read_key(0);
        CHAR16 c = key.UnicodeChar;
        if (key.ScanCode == SCAN_ESC || (!c && !key.ScanCode))
            break;
        if ((c == L'n' || c == L'N') && page < (gop->Mode->MaxMode - 1) / 8)
            ++page;
        if ((c == L'p' || c == L'P') && page)
            --page;
        if (c >= L'1' && c <= L'8' && (UINTN)(c - L'1') < count &&
            !preview(gop, entries[c - L'1']))
            break;
    }
    return EFI_SUCCESS;
}
