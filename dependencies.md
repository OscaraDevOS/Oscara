# Dependencies, security and licensing

## Release inputs

The Beta 7 field build starts with Horizonware's verified Beta 6 image. Its SHA-256 is `c9aa5a18df854c1a230f022ad7f3d5b61c921807def7c5282a1d8d40abb44302`. The Beta 6 Git reference is `f6f0e3f2089ed68a2cce3d390d3f89d87a59c34d`. The 807-entry package inventory is byte-for-byte identical to the Beta 6 manifest. The normal Docker build uses the same layers and signed Debian repositories. Its results can differ as repositories advance.

The remaster retained the Debian Stable package versions already on this image. It did not perform a blanket upgrade. Check Debian security updates before using it on a network. This private ISO has no independent security audit or Secure Boot signing chain.

| Function | Components in the image | License information |
| --- | --- | --- |
| Foundation and installer | Debian 13, Linux 6.12.118, systemd, live-boot, GRUB and Calamares 3.3.14 | Linux GPL-2.0 with syscall exception, GRUB GPL-3.0-or-later, Calamares and other components per package |
| Desktop | Xfce 4.20, Whisker Menu, Picom 12.5, Plymouth 24.004.60 | Xfce GPL/LGPL by component, Picom and Plymouth contain multiple license notices |
| Native apps | Python 3.13, PyGObject 3.50, GTK 3.24, GLib/GIO, Xfconf | PSF license for Python, LGPL family for the GTK stack, package notices govern |
| Input | Native Oscara helper, X11, XInput 2.1, Whisker Menu | X11 client libraries under their package notices. See /usr/share/doc/libxi6 and libx11-6 |
| Connectivity and audio | NetworkManager 1.52, wpa_supplicant 2.10, PipeWire, WirePlumber, firmware and regulatory database | NetworkManager GPL family, supplicant BSD licensing, audio libraries and firmware per package |
| Software management | APT, sudo, Synaptic 0.91.7, polkit | APT and Synaptic GPL family, sudo and polkit per package |
| Calculator | Modified Galculator 2.1.4-2+0oscara1 | Original GPL terms and notices retained. See config/calculator and the corresponding source archive |

The exact version inventory is on the ISO at `/live/filesystem.packages.tsv` and in the running desktop at `/usr/share/oscara/packages.tsv`. Each package's copyright and license terms are in `/usr/share/doc/<package>/copyright`, with standard texts in `/usr/share/common-licenses`. A firmware package can have different terms per blob. The five Debian non-free-firmware packages were retained from Beta 6 with their copyright files. No separately sourced Broadcom wl driver or b43 firmware extraction is included. Consult [Debian Sources](https://sources.debian.org/) and [Debian Snapshot](https://snapshot.debian.org/) for upstream Debian sources. Before redistributing, preserve notices and meet the corresponding-source and firmware redistribution requirements for each component. This package list is not a legal clearance for publication.

The desktop artwork includes Horizonware's approved sun orb, the prior Oscara artwork, original SVG additions and generated three-note chimes. No new license for Horizonware's code or brand assets has been assumed. See branding/README.md for provenance. The source archive contains the project files and the modified calculator source. Debian's complete upstream source archive is separate.

## Oscara Bridge

[Roblox's system requirements](https://en.help.roblox.com/hc/en-us/articles/203312800-Computer-Hardware-Operating-System-Requirements) list Linux as unsupported. The [Flathub listing for Sober](https://flathub.org/apps/org.vinegarhq.Sober) describes an unofficial, closed-source community project. No vendor endorsement or permission for a particular account or configuration has been established. Sober is experimental. Direct provider documentation was unavailable during this audit. Check the current [provider notice](https://sober.vinegarhq.org/) and applicable Roblox terms before installing. Use a supported platform if in doubt. There is no Roblox client, custom runtime, client patch, anti-cheat workaround or compatibility guarantee in the image.

1. Nothing downloads at boot or when opening Bridge. The user can choose to install Debian Flatpak using APT. Review the packages and disk space before accepting. An installed system is strongly recommended.
2. A separate request fetches the Flathub stable reference over HTTPS. The SHA-256 pin is `d16c4f1ae3e87a9278bd87d5e531579fb5f81c668256cc755d9c98694b145395`. Bridge rejects a changed reference. Flatpak handles the per-user install, repository signatures, dependency review and updates. Neither the pin nor a signature certifies safety or platform permission. Inspect the displayed permissions.
3. Bridge and Game Center use per-launch Flatpak options to reset inherited host filesystem grants and restrict the system bus, SSH agent, network, PulseAudio and DRI according to controls. Software rendering is requested with acceleration off. Flatpak's sandbox, application manifest, display server and portals still matter. An X11 session is not a strong isolation boundary. Launching from another shortcut can bypass these additional per-launch limits.
4. The foreground process is waited for. No Oscara runtime daemon is kept. Flatpak-managed portals, detached processes, runtime files and app data can remain. Repair checks the entire per-user Flatpak installation. Uninstalling the app does not guarantee removal of its saved data or shared dependencies.
5. Permissions live under `~/.config/oscara`. Tracked seconds and up to the last 4 KiB of stderr from a failed tracked game are kept locally under `~/.local/state/oscara`. Delete those files to clear this history. Review logs for private information before sharing. No launch history is sent by Oscara. Third-party apps and repositories have their own network and privacy policies.

## Build and integrity

The remaster used signed Debian trixie InRelease metadata verified with sqv and the Debian archive keyring, the referenced SHA-256 of Packages.xz and package digests. Rootless build tools include Bash, dpkg, Python 3, xorriso, squashfs-tools, zstd, a C compiler, libx11-dev and libxi-dev. The Start helper uses existing guest libraries. It watches for a tap, discards the pending tap on a chord or mouse press and writes no input history. Build utilities were kept outside the guest. The source contains two build routes.

- `./scripts/build-iso` is the normal Docker/BuildKit route. This route needs storage and access to signed Debian repositories. It was syntax-checked here.
- `./scripts/remaster-beta7 /path/to/beta6.iso /path/to/new-output` captures the incremental process for Debian 13. Run as an ordinary user with at least 6 GiB working space on a Unix filesystem. The script checks the Beta 6 hash, preserves IDs and capabilities and verifies original paths and modes. It was consolidated from the actual staging steps. The metadata restoration step was tested against an extraction of the verified Beta 6 image. It has not been run end-to-end as a standalone command. Local build timestamps can change checksums. Use the published checksum to verify the supplied ISO.

## Restoring the tested image

The downloadable release source archive also contains an `offline-restore` directory. It holds the changed files, filesystem metadata, original ISO layout data, checksums and a restore script. The rollback ISO itself is separate. A separate reconstruction using the verified Beta 6 ISO and these files produced the same SHA-256 as the tested image.

On Debian 13 amd64, use Bash, Python 3.12 or newer and Debian squashfs-tools 4.6.1-1 with zstd support. Use a normal user and a local Linux filesystem with at least 6 GiB free. From the extracted archive's top directory run

```sh
bash offline-restore/restore.sh /path/to/oscara-os-1.0-beta.6-amd64.iso ./oscara-os-1.0-beta.7-amd64.iso
sha256sum -c offline-restore/SHA256SUMS
```

Keep the extraction folder private. Use a new output filename. The helper verifies the pinned Beta 6 digest, the changed files and the final image before moving the ISO to the requested path. The compression tool and its version matter for exact reconstruction. A different compressor can generate different bytes. The source package is not needed for ordinary USB boot.
