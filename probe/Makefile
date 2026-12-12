# GNU-EFI 3.x on x86-64 Debian/Ubuntu. `make usb` also uses Info-ZIP.
EFI_INCDIR ?= /usr/include/efi
EFI_LIBDIR ?= /usr/lib
OBJCOPY ?= objcopy
export SOURCE_DATE_EPOCH ?= 0

.DEFAULT_GOAL := build/X1Probe.efi
.PHONY: usb
usb: prebuilt/X1-USB-Preflight-x64.zip

build/X1Probe.efi build/X1ProbeUSB.efi build/X1Modes.efi build/X1Layout.efi: build/%.efi: build/%.so
	$(OBJCOPY) -j .text -j .rodata -j .sdata -j .data -j .dynamic -j .dynsym \
		-j .rel -j .rela -j .reloc --target=efi-app-x86_64 $< $@

build/X1Probe.so build/X1ProbeUSB.so build/X1Modes.so build/X1Layout.so: build/%.so: build/%.o
	$(LD) -nostdlib -z nocombreloc -T $(EFI_LIBDIR)/elf_x86_64_efi.lds \
		-shared -Bsymbolic --no-undefined $(EFI_LIBDIR)/crt0-efi-x86_64.o \
		$< -L$(EFI_LIBDIR) -lefi -lgnuefi -o $@

build/X1ProbeUSB.o: PROBE_VARIANT := -DX1_REMOVABLE_BOOT
build/X1Probe.o build/X1ProbeUSB.o: main.c
build/X1Modes.o: modes.c
build/X1Layout.o: layout.c
build/X1Probe.o build/X1ProbeUSB.o build/X1Modes.o build/X1Layout.o: Makefile
	mkdir -p build
	$(CC) -I$(EFI_INCDIR) -I$(EFI_INCDIR)/x86_64 -DGNU_EFI_USE_MS_ABI $(PROBE_VARIANT) \
		-std=gnu11 -Wall -Wextra -Werror -O2 -fpic -ffreestanding -fshort-wchar \
		-fno-stack-protector -mno-red-zone -maccumulate-outgoing-args -c $(filter %.c,$^) -o $@

prebuilt/X1-USB-Preflight-x64.zip: build/X1ProbeUSB.efi GNU-EFI-NOTICES.txt USB-README.txt
	mkdir -p build/usb/EFI/BOOT prebuilt
	install -m 644 $< build/usb/EFI/BOOT/BOOTX64.EFI
	install -m 644 GNU-EFI-NOTICES.txt USB-README.txt build/usb/
	cd build/usb && touch -d '1980-01-01 00:00:00 UTC' EFI/BOOT/BOOTX64.EFI GNU-EFI-NOTICES.txt USB-README.txt
	cd build/usb && TZ=UTC zip -X -q - EFI/BOOT/BOOTX64.EFI GNU-EFI-NOTICES.txt USB-README.txt > ../usb.zip.tmp
	mv build/usb.zip.tmp $@
