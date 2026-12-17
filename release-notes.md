# Oscara OS 1.0 Beta 7 — Renaissance

**Horizonware · Private beta · AMD64**

Technology should feel welcoming again.

Use the live desktop first. This is a test release. Keep your working Beta 6 USB and a verified backup of personal files. No installation or partitioning runs automatically.

## Download and boot

1. Keep the ISO and SHA256SUMS together. On Linux run `sha256sum -c SHA256SUMS`. In Windows PowerShell use `Get-FileHash .\oscara-os-1.0-beta.7-amd64.iso -Algorithm SHA256` and compare every digit with the checksum. This release has no detached signature. A checksum detects damage. It does not independently authenticate the publisher.
2. If the single download fails, use all twelve numbered parts and the supplied Command Prompt reconstruction instructions. Verify the assembled ISO. Do not boot individual parts.
3. On an existing Ventoy drive, copy the ISO to the data partition and leave Beta 6 in place. To prepare a dedicated USB, use Rufus with the ISO and DD mode if offered. Verify the device by capacity and model before writing. Imaging erases that device. There is no requirement to rewrite a working Ventoy USB.
4. On a Latitude E5430 use F12 and select the USB drive. Use legacy BIOS or x86-64 UEFI with Secure Boot off. The bootloader has no Oscara Secure Boot signature. Changing firmware settings on a device with drive encryption may require a recovery key. Check before making changes.
5. Choose **Try Oscara OS**. For display trouble use **basic graphics** for nomodeset, text startup and Potato Mode. Use **recovery tools** for diagnostics. Press Esc during the splash for details. Keep the USB inserted until the computer powers off.
6. In Welcome, open **Network Connections**, test the keyboard, audio, display, shutdown and restart. A normal live session forgets changes at reboot. Save work to separate storage. No Wi-Fi, login or cloud connection is required to reach the desktop.

## Installation and profiles

Try installation first in a disposable VM with 4 GB of RAM, two cores and a blank virtual drive. Physical installation and the new profile transfer still require validation. Avoid the installer on a computer containing important data until these paths have been checked.

Open **Personalize** from Welcome. Choose **Lite** or **Complete**, wait for the selection to apply, then open **Install Oscara OS**. Calamares transfers only the profile name to the target. It defaults to Complete. Follow language, keyboard, disk and account setup. Check the final partition summary carefully and cancel if anything points at the wrong device. Confirm only when ready to write to that drive. Remove installation media at shutdown and start the installed system.

Both profiles use one compressed system and share the same packages. Lite switches to the reduced theme and Potato Mode, disables chimes and the meter, and hides Boost, Game Center and Bridge in the user's application menu. The full set of files remains on disk. Complete restores those launchers, the light theme, sounds and Full Aero with a graphics fallback. Choose the profile again in Personalize after installation to switch. Some menu changes need a new login. The meter stays opt-in. Desktop theme, sound and motion can be changed individually afterwards.

A live boot without a selection uses Balanced by default. The installed profile selection applies on the first ordinary login. Profiles are desktop preferences and do not change service security policy.

## Changes from Beta 6

- **Control Center** keeps searchable Xfce display, power, keyboard, pointer and accessibility panels. New shortcuts open Personalize, package updates and a WirePlumber volume and mute panel with output diagnostics.
- **Network** disables overlapping scans during a connection prompt, parses color-free nmcli output, detects global networking-off state, provides an explicit wireless off switch and asks NetworkManager to reconnect using an available saved profile. Details adds network service states and driver clues. Access points come directly from the hardware scan. Credentials go to NetworkManager through its local prompt.
- **Store** searches a curated set of Debian packages, reports installed state, hands approved operations to APT in a visible terminal and opens Synaptic for the full catalog. **Update Manager** shows OS and kernel versions, checks signed Debian repositories, offers package upgrades and reads APT transaction history. Close the terminal after reviewing the result to refresh. Package downloads need internet access and administrator authorization. Decline an unexpected removal plan. These tools do not upgrade the Oscara release itself.
- **Recovery** retains diagnostic and repository checks. Folder Backup writes a new private tar.gz of a selected folder without following symbolic links. Select a destination outside the source on a separate mounted drive. Backups are unencrypted. Check `tar -tzf path/to/archive.tar.gz` and restore a trusted backup into a new empty folder as an ordinary user. This is a file backup, not a disk snapshot. For interrupted package operations, use Update Manager → Repair packages and read the proposed changes. A failed partition operation may need independent data recovery.
- **Boost** samples CPU, memory, root volume, exposed DRM device utilization and thermal sensors every two seconds while visible. Missing counters display as unavailable. Use Task Manager or a less demanding motion preset. No overclock, thermal override or automatic task termination is applied.
- **Game Center** discovers visible desktop entries with the Game category, starts games, links to performance diagnostics and records elapsed time for tracked launches. D-Bus, terminal and complex launchers use their desktop entry untracked. Detached processes can undercount time. No games, Flatpak runtime or proprietary client are bundled.
- **Bridge** checks graphics access, CPU flags, Flatpak state and per-user Sober installation. Installation, update, repair and removal are explicit. It records the most recent tracked nonzero exit locally. See the [dependency and compatibility notes](dependencies.md) before considering Sober.
- **Personalize** adds profile switching, three wallpaper shortcuts including the new scalable Tide artwork, GTK 3 accent presets, optional session chimes and a small local desktop meter. Original Lagoon and Estuary wallpapers, the sun orb, dark theme and reduced-motion support remain. New SVG icons and glass highlights use Sky Blue, Lime Green and Aqua. Full Aero applies a 150 ms entrance and a 120 ms exit with scaling. Balanced retains short XRender fades. Potato disables compositing and GTK animations. A session sound needs a functioning PipeWire sink.
- **Start** now supports a short press of either Super key. Holding Super with another key retains modifier behavior. A small native X11 helper waits for release and invokes Whisker directly. No synthetic key sequence or extra shortcut is installed. Alt+F1 remains available. Welcome adds direct links for setup and a clear live-session reminder.
- **Startup and shutdown** retain the Plymouth spinner, approved orb and diagnostic escapes. The gradient and progress colors have been refreshed. The revised normal live entry restricts systemd messages to errors. A delayed boot hides the splash after the existing 45-second watchdog instead of stopping the daemon mid-transition. Emergency and rescue paths stay visible. The existing installed GRUB policy still uses automatic status reporting. Some firmware and console transitions may be visible.
- **Build** reuses the verified Beta 6 kernel, modules, firmware, desktop and installer. The Debian package inventory matches Beta 6. The field image has an EFI system partition and a GRUB BIOS boot record. The old Apple hybrid map was omitted after the ISO authoring tool rejected overlapping partition records. Apple-specific boot is outside this test.

## Getting help and rolling back

For a live issue, capture `journalctl -b -p warning` before shutting down. Review logs for names, paths, addresses or wireless network identifiers before sharing them. On an installed machine with retained logs, use `journalctl -b -1` for the previous boot. The live rollback is to boot the original Beta 6 ISO. This does not revert partitions or restore personal files after an installation.

See [Testing, limits and next steps](testing.md), [wireless hardware](wireless.md) and [dependencies and licensing](dependencies.md).
