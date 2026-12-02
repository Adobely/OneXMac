# GNU-EFI 3.x on x86-64 Debian/Ubuntu.
EFI_INCDIR ?= /usr/include/efi
EFI_LIBDIR ?= /usr/lib
OBJCOPY ?= objcopy
export SOURCE_DATE_EPOCH ?= 0

build/X1Probe.efi: build/X1Probe.so
	$(OBJCOPY) -j .text -j .rodata -j .sdata -j .data -j .dynamic -j .dynsym \
		-j .rel -j .rela -j .reloc --target=efi-app-x86_64 $< $@

build/X1Probe.so: build/main.o
	$(LD) -nostdlib -z nocombreloc -T $(EFI_LIBDIR)/elf_x86_64_efi.lds \
		-shared -Bsymbolic --no-undefined $(EFI_LIBDIR)/crt0-efi-x86_64.o \
		$< -L$(EFI_LIBDIR) -lefi -lgnuefi -o $@

build/main.o: main.c Makefile
	mkdir -p build
	$(CC) -I$(EFI_INCDIR) -I$(EFI_INCDIR)/x86_64 -DGNU_EFI_USE_MS_ABI \
		-std=gnu11 -Wall -Wextra -Werror -O2 -fpic -ffreestanding -fshort-wchar \
		-fno-stack-protector -mno-red-zone -maccumulate-outgoing-args -c $< -o $@
