# Building Oscara Beta 10 locally

Run the commands on Linux amd64. The compiler and development headers stay on the host. The local branch extends the public Beta 9I image. It has no publish or upload step. The legacy release workflow and website still describe earlier builds.

## Theme artwork

The five source PNGs live in [wallpapers.zip](config/beta10/wallpapers.zip). The build reads these local files without network access. The archive stays outside the ISO. The installed files use the names in `palettes.py`. If the artwork changes, keep the archive and catalog in sync and run the wallpaper check below. Welcome uses a 704-pixel-wide copy of Crystal Lagoon.

## Inputs and verification

Use an ordinary account on Debian 13 amd64, a native Linux filesystem with executable permissions and at least 7 GiB free. Install build-essential, pkg-config, libgtk-3-dev, gzip, libc-bin (localedef), Bash, coreutils, findutils, grep, sed, curl, CA certificates, APT, dpkg, Python 3, python3-gi, gir1.2-gdkpixbuf-2.0, librsvg2-common, squashfs-tools (tested with 4.6.1) and xorriso (1.5.6). Enable official signed trixie main and non-free-firmware including security updates. Review firmware terms. Refresh indexes using `sudo apt-get update --error-on=any`. Do not disable signature checks.

### Quick path to the full ISO

After installing the build tools, the following commands fetch the verified base and the exact supplemental packages from GitHub and Debian, plus the Droid Sans fonts and notice from AOSP, then build one ISO offline. The helper compares all downloads to the pinned hashes taken from the published 9I digest and signed Debian indexes. Font files have [separate pins](config/beta10/fonts.sha256) from Android 2.3.7_r1. It installs nothing on the host.

```sh
./scripts/recover-beta10-inputs inputs &&
./scripts/remaster-beta10 inputs/*.iso inputs/debs beta10-output &&
(cd beta10-output && sha256sum -c SHA256SUMS)
```

### Alternative using the host APT indexes

From the repository root, use fresh paths. If unpacking a ZIP on Windows, restore executable bits or unpack on Linux with a mode-preserving tool. The build uses executable bits in the overlay.

```sh
set -eu
base=oscara-os-1.0-beta.9I-amd64.iso
curl -fL --proto '=https' --proto-redir '=https' -o "$base" \
  "https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.9I/$base"
echo "0114aa5ae7c47889c87780af864a94421d142c6a5159d961c9a8fdcb205d64ed  $base" | sha256sum -c -
./scripts/fetch-beta10-deps debs
/usr/bin/python3 -B -m unittest discover -s tests -v
./scripts/remaster-beta10 "$base" debs beta10-output
(cd beta10-output && sha256sum -c SHA256SUMS)
```

If reusing the previous Beta 10 package cache, run `./scripts/fetch-beta10-fonts inputs/debs` once before offline use. Keep the fonts directory inside the package directory. Use the exact packages in [the pin file](config/beta10/packages.sha256). If a version has rotated out of Debian, obtain that exact .deb from snapshot.debian.org and verify against the committed hashes. The remaster can run offline with those files. Changes to versions require a new license, dependency and regression review.

The script checks the base hash before using its fixed SquashFS offset, reconstructs root metadata and Linux capabilities, installs the overlay, checks the offline dependency plan, runs dpkg audit, compares modes and ownership against the original and recreates the hybrid GRUB layout. It reuses the base kernel and initramfs. Build times are partly normalized. Bit-for-bit reproducibility across hosts is unverified. Use the published ISO.sha256 for the GitHub download and the generated SHA256SUMS for a local build. Checksums alone do not authenticate a publisher.

## Native and desktop tests

With Xvfb, xauth, gir1.2-gtk-3.0 and dbus-daemon installed, run these as an unprivileged Debian user. The native test uses a disposable profile and signals only its own child processes.

```sh
./scripts/build-task-manager /tmp/oscara-tasks
./tests/native-task
./tests/native-welcome
/usr/bin/python3 -B -m unittest discover -s tests -v
```

## Tests on a local build

Install xfconf and dbus-daemon on the test host and run `./tests/test-session-bus` as a regular user. This test creates a temporary profile and starts a separate session bus to protect the host desktop settings. It requires no live guest. Then inspect the actual ISO.

```sh
iso=beta10-output/oscara-os-1.0-beta.10-amd64.iso
xorriso -indev "$iso" -report_el_torito plain -report_system_area plain
mkdir check
xorriso -osirrox on -indev "$iso" -extract /live/filesystem.squashfs check/root.sq
unsquashfs -d check/tree check/root.sq usr/lib/oscara usr/share/oscara \
  usr/share/backgrounds/oscara etc/xdg/xfce4 etc/lightdm etc/X11/Xsession.d
/usr/bin/python3 -B tests/check-wallpapers.py check/tree
/usr/bin/python3 -B tests/check-guest.py check/tree
for test in tests/ui_regression.py tests/ui_portal.py tests/ui_maintenance.py; do
    NO_AT_BRIDGE=1 xvfb-run -a dbus-run-session -- /usr/bin/python3 -B "$test" check/tree
done
# Optional. Adds six HTTPS reference checks, without installing applications.
/usr/bin/python3 -B tests/check-guest.py check/tree --online
```

For an idle sample in an isolated QEMU VM, use an empty working folder for test outputs and run the following from the project root. The utilities comparison uses tests/idle.sh. For the older 2 GiB test, use tests/session.sh and 2048 MiB instead. The probe file is a small read-only virtual disk. Do not execute it on a physical computer.

```sh
cp tests/idle.sh check/probe.raw
truncate -s 16384 check/probe.raw
qemu-system-x86_64 -accel tcg -cpu max -smp 2 -m 4096 -vga std -nic none \
  -boot d -cdrom "$iso" -audiodev none,id=audio -device intel-hda \
  -device hda-output,audiodev=audio -serial file:check/serial.log \
  -drive file=check/probe.raw,if=virtio,format=raw,readonly=on -no-reboot
```

Only inside that VM, confirm the read-only 16 KiB probe is the sole virtio disk with `lsblk`. Open a terminal and run `sudo sh /dev/vda`. The probe assumes the live oscara user, UID 1000, X11 display :0 and serial ttyS0. It waits 30 seconds and samples for 30 seconds. The longer session.sh additionally cycles the five themes. Wait for PROBE-END in the serial log. Use a separate VM without the probe for installation. Keep backups and use an empty virtual disk for installation tests.

### Checking for memory or CPU regressions

Use the same ISO digest for at least three separate cold boots. Run only one VM at a time. Leave the default resolution, Welcome, taskbar, services and one terminal open. Do not close Welcome, drop caches or change the memory calculation. Save each serial log separately. Keep the first-boot result even when it is slow. Compare the readings with the same machine and workload. A 30-second CPU percentage can vary by several ticks.

```sh
/usr/bin/python3 tests/compare-idle.py run1.log run2.log run3.log
```

For a separate five-minute diagnostic, substitute `tests/sustained-idle.sh` for `tests/idle.sh` before creating the probe. This reports ten consecutive windows and an aggregate. Reading process counters adds overhead. Processes that exit between snapshots may be absent from the breakdown. Their CPU time is still included in system totals. For the lighter version substitute `tests/quiet-idle.sh`. To reproduce the sequence on one boot, concatenate the two scripts in that order before padding. The original second probe was read from the same read-only device after refreshing its backing file from the host. Wait for QUIET-END for the second result.

For diagnosis, concatenate `tests/idle.sh` and `tests/live-memory.sh` into the probe before padding it to 16 KiB. The second script runs after the sample. It reads system logs, the graphics initialization path and process memory. Treat serial logs as private. RSS includes all shared mappings, PSS divides shared pages among processes, and neither replaces total RAM minus available RAM. For a live boot without the new allocation policy, edit the GRUB line for that boot and remove `transparent_hugepage=madvise`. Keep the unmodified 9I ISO for a complete rollback.

# Building Oscara Beta 9I

The build reuses the SHA-256 verified Beta 8E live image. Use an ordinary account on Debian 13 with Bash, Python 3, python3-gi, gir1.2-gdkpixbuf-2.0, librsvg2-common, squashfs-tools, dpkg and xorriso. Allow at least 6 GB of working space on a Linux filesystem. The output directory must be new.

```sh
./scripts/remaster-beta9i /path/to/oscara-os-1.0-beta.8.1-amd64.iso output
cd output
sha256sum -c SHA256SUMS
```

The script checks the input before extracting it, applies the desktop overlay, checks ownership and modes, and rebuilds the BIOS and UEFI boot records. Build timestamps and identifiers can change the final digest. Use the published checksum only for the distributed ISO.

For the published build, temporary storage was limited. After reading the filesystem and boot files, the build kept the first 32 KiB of its temporary input copy for GRUB MBR extraction. The regular script reads those same sectors directly from the intact input image.

## Automated live boot check

Use a verified local image with the English live desktop. Run as an ordinary Linux user with QEMU x86, SeaBIOS, OVMF, Python 3.11+, Pillow, Tesseract and its English data. Use a new output directory for each run and simple paths without commas. On Debian 13, install qemu-system-x86, seabios, ovmf, python3-pil, tesseract-ocr and tesseract-ocr-eng. If using Debian's Python packages, invoke /usr/bin/python3 explicitly.

```sh
iso=beta10-output/oscara-os-1.0-beta.10-amd64.iso
hash=$(awk '/\.iso$/ {print $1}' beta10-output/SHA256SUMS)
./tests/boot-beta10 "$iso" "$hash" check-bios
./tests/boot-beta10 "$iso" "$hash" check-usb --uefi-usb --ram 2048
```

The helper checks the digest, starts a local QEMU process without a NIC or target disk, and uses OCR to find Welcome and a terminal. It attaches the live image and unmodified `tests/idle.sh` probe read-only, collects a screenshot and serial output, then requests power-off. UEFI uses a private copy of the variable store and a virtual USB stick. The firmware, input devices and RAM differ between these examples. Compare results within each configuration only. Keep runs sequential for benchmark work. OCR timeouts may require manual investigation. Review the serial output, errors and shutdown time independently of the command exit status. This test does not run an installer or certify hardware.
