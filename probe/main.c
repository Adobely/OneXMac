#include <efi.h>
#include <efilib.h>
#include <cpuid.h>

static void print_cpu(void)
{
    union {
        unsigned int words[12];
        char ascii[49];
    } brand = {0};
    unsigned int eax, ebx, ecx, edx;
    unsigned int base_family, family, model, stepping;

    if (__get_cpuid_max(0x80000000, NULL) >= 0x80000004) {
        for (unsigned int i = 0; i < 3; ++i) {
            unsigned int *part = &brand.words[i * 4];
            __cpuid(0x80000002 + i, part[0], part[1], part[2], part[3]);
        }
        Print(L"CPU brand: %a\n", brand.ascii);
    } else {
        Print(L"CPU brand: CPUID brand leaves unavailable\n");
    }

    if (!__get_cpuid(1, &eax, &ebx, &ecx, &edx)) {
        Print(L"CPU signature: CPUID leaf 1 unavailable\n");
        return;
    }

    base_family = (eax >> 8) & 0xf;
    family = base_family;
    model = (eax >> 4) & 0xf;
    stepping = eax & 0xf;
    if (base_family == 0xf)
        family += (eax >> 20) & 0xff;
    if (base_family == 6 || base_family == 0xf)
        model |= (eax >> 12) & 0xf0;
    Print(L"CPUID.1:EAX: %08x  family %d  model %d  stepping %d\n",
          eax, family, model, stepping);
}

static const CHAR16 *pixel_format_name(EFI_GRAPHICS_PIXEL_FORMAT format)
{
    switch (format) {
    case PixelRedGreenBlueReserved8BitPerColor: return L"RGBX8";
    case PixelBlueGreenRedReserved8BitPerColor: return L"BGRX8";
    case PixelBitMask: return L"bit mask";
    case PixelBltOnly: return L"BLT only";
    default: return L"unknown";
    }
}

static const EFI_GRAPHICS_OUTPUT_PROTOCOL_MODE *current_gop_mode(EFI_HANDLE handle)
{
    EFI_GRAPHICS_OUTPUT_PROTOCOL *gop;
    EFI_STATUS status = BS->HandleProtocol(handle, &GraphicsOutputProtocol, (VOID **)&gop);
    if (EFI_ERROR(status) || !gop || !gop->Mode)
        return NULL;

    const EFI_GRAPHICS_OUTPUT_PROTOCOL_MODE *mode = gop->Mode;
    if (!mode->Info || mode->SizeOfInfo < sizeof(*mode->Info) || mode->Mode >= mode->MaxMode ||
        !mode->Info->HorizontalResolution || !mode->Info->VerticalResolution)
        return NULL;
    return mode;
}

static void print_current_mode(const EFI_GRAPHICS_OUTPUT_PROTOCOL_MODE *mode)
{
    const EFI_GRAPHICS_OUTPUT_MODE_INFORMATION *info = mode->Info;
    Print(L"%dx%d  %s  pixels/line %d  mode %d\n",
          info->HorizontalResolution, info->VerticalResolution,
          pixel_format_name(info->PixelFormat), info->PixelsPerScanLine, mode->Mode);
}

static void print_gop(EFI_HANDLE console)
{
    const EFI_GRAPHICS_OUTPUT_PROTOCOL_MODE *mode = current_gop_mode(console);
    if (mode) {
        Print(L"Console GOP: ");
        print_current_mode(mode);
        return;
    }

    Print(L"Console GOP: unavailable on console output handle\n");
    EFI_HANDLE *handles;
    UINTN count;
    EFI_STATUS status = BS->LocateHandleBuffer(ByProtocol, &GraphicsOutputProtocol, NULL,
                                               &count, &handles);
    if (status == EFI_NOT_FOUND) {
        Print(L"GOP inventory: no protocol handles found\n");
        return;
    }
    if (EFI_ERROR(status)) {
        Print(L"GOP inventory unavailable: %r\n", status);
        return;
    }
    for (UINTN i = 0; i < count; ++i) {
        mode = current_gop_mode(handles[i]);
        Print(L"GOP handle #%d: ", (UINT32)(i + 1));
        if (mode)
            print_current_mode(mode);
        else
            Print(L"current mode unavailable\n");
    }
    BS->FreePool(handles);
}

static void print_display_devices(void)
{
    EFI_HANDLE *handles;
    UINTN count, matches = 0, unreadable = 0;
    EFI_STATUS status = BS->LocateHandleBuffer(ByProtocol, &PciIoProtocol, NULL, &count, &handles);
    if (EFI_ERROR(status)) {
        Print(L"PCI inventory unavailable: %r\n", status);
        return;
    }

    for (UINTN i = 0; i < count; ++i) {
        EFI_PCI_IO_PROTOCOL *pci;
        UINT8 header[12]; // Vendor/device IDs, revision and PCI class codes.
        status = BS->HandleProtocol(handles[i], &PciIoProtocol, (VOID **)&pci);
        if (EFI_ERROR(status) || EFI_ERROR(pci->Pci.Read(pci, EfiPciIoWidthUint8,
                                                         0, sizeof(header), header))) {
            ++unreadable;
            continue;
        }
        if (header[11] != 0x03)
            continue;

        ++matches;
        UINTN segment, bus, device, function;
        status = pci->GetLocation(pci, &segment, &bus, &device, &function);
        if (EFI_ERROR(status))
            Print(L"PCI display (location unavailable): ");
        else
            Print(L"PCI display %04x:%02x:%02x.%x: ", (UINT32)segment, (UINT32)bus,
                  (UINT32)device, (UINT32)function);
        Print(L"%02x%02x:%02x%02x rev %02x class %02x%02x%02x\n",
              header[1], header[0], header[3], header[2], header[8],
              header[11], header[10], header[9]);
    }
    if (!matches)
        Print(L"No display-class PCI devices found among readable UEFI handles.\n");
    if (unreadable)
        Print(L"Unreadable PCI handles: %d\n", (UINT32)unreadable);
    BS->FreePool(handles);
}

#ifdef X1_REMOVABLE_BOOT
static void wait_for_key(EFI_SIMPLE_TEXT_IN_PROTOCOL *input)
{
    EFI_INPUT_KEY key;
    EFI_STATUS status;
    UINTN index;

    if (!input || !input->WaitForKey) {
        Print(L"No console input. Returning.\n");
        return;
    }
    // Discard a buffered boot-menu selection before asking for a fresh key.
    while (input->ReadKeyStroke(input, &key) == EFI_SUCCESS) {
    }
    Print(L"Take a photo of the results. Press any key to continue.\n");
    do {
        status = BS->WaitForEvent(1, &input->WaitForKey, &index);
        if (!EFI_ERROR(status))
            status = input->ReadKeyStroke(input, &key);
    } while (status == EFI_NOT_READY);
    if (EFI_ERROR(status))
        Print(L"Console input error: %r\n", status);
    else
        Print(L"Key received. Returning.\n");
}
#endif

EFI_STATUS efi_main(EFI_HANDLE image, EFI_SYSTEM_TABLE *system)
{
    InitializeLib(image, system);
    Print(L"X1 Air UEFI preflight (x86-64)\n");
    print_cpu();
    print_gop(system->ConsoleOutHandle);
    print_display_devices();
    Print(L"End of preflight.\n");
#ifdef X1_REMOVABLE_BOOT
    wait_for_key(system->ConIn);
#endif
    return EFI_SUCCESS;
}
