# Oscara OS

**A brighter desktop. A familiar experience. A modern Linux foundation.**

![Development status](https://img.shields.io/badge/status-public%20beta-blue) ![Architecture](https://img.shields.io/badge/architecture-amd64-blue) ![License](https://img.shields.io/badge/license-GPLv3-green)

Oscara -- Remember the era when your computer used to feel alive? We're pairing that with modern capabilities.

**Horizonware** · Technology should feel welcoming again.

[Official Oscara website](https://oscaradevos.github.io/Oscara/) · [All releases](https://github.com/OscaraDevOS/Oscara/releases) · [Report an issue](https://github.com/OscaraDevOS/Oscara/issues)

Oscara brings glass window frames, a sunlit Start orb and an aquatic desktop to 64-bit PCs. It uses Debian 13 and Xfce. The builds here are **test releases**. Start with a disposable virtual machine, two CPU cores, 4 GB of memory and no personal drives attached. Choose **Try Oscara OS**. Live changes typically disappear after shutdown. The installer can erase data.

## Beta 10 · x86-64 prerelease

[Download one bootable ISO](https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.10/oscara-os-1.0-beta.10-amd64.iso) · [SHA-256](https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.10/ISO.sha256) · [Source and build instructions](BUILD.md)

Start with **Try Oscara OS** on a spare PC or in a virtual machine. Beta 10 adds a native Task Manager (Ctrl+Shift+Esc), Recovery Center, Driver Manager, APT update controls and per-game settings. Open Theme Manager to preview the five updated wallpapers, including Orbit for DORFIC. Choose Personalize to change only the background.

This is a test build. Save your data and keep your previous media. Physical hardware compatibility and installed-system upgrades have not been verified for this image. The older release highlights below describe earlier builds.

## What is Oscara?

Oscara is an open-source desktop Linux distribution project developed by Horizonware. It combines the visual optimism of Frutiger Aero with the practical foundations of Debian and Xfce. Its goal is to make everyday computing approachable, expressive and familiar without requiring users to abandon modern software.

### What makes Oscara different?

- **Aero-inspired desktop:** aquatic colors, glass-inspired window frames, a sunlit Start orb and coordinated visual presets.
- **Personal choice:** Lite and Complete desktop modes, wallpapers, accents, chimes and configurable motion.
- **Integrated everyday tools:** notes, painting, photos, media, recording and file management.
- **Centralized controls:** networking, sound, personalization, device information and notification settings.
- **Gaming discovery:** Aero Game Center and Bridge provide a place to discover optional gaming software and launch installed games.
- **System maintenance:** resource monitoring, package updates, recovery tools and folder backup.
- **Open development:** source, build instructions, releases and issue reporting are publicly available.

## Technical overview

| Component | Current implementation |
| --- | --- |
| Distribution base | Debian 13 |
| Desktop environment | Xfce |
| Processor architecture | AMD64 (64-bit x86 Intel and AMD) |
| Package management | APT / Synaptic; optional Flatpak |
| Installer | Calamares |
| Browser | Firefox ESR |
| File manager | Thunar |
| Network management | NetworkManager |
| System information | Fastfetch with Oscara branding |
| Release format | Bootable live ISO |
| License | GNU GPL v3 for the project; bundled components retain their respective licenses |

Oscara builds on existing Linux components rather than claiming to implement a new kernel or package ecosystem. See [Debian](https://www.debian.org/), [Xfce](https://www.xfce.org/), [Calamares](https://calamares.io/) and [Flatpak](https://flatpak.org/) for upstream information.

## Hardware and compatibility

| Platform | Status |
| --- | --- |
| Intel / AMD x86-64 PCs | Target architecture; individual hardware compatibility varies |
| Older 64-bit laptops | Potentially compatible; physical testing required |
| 32-bit x86 PCs | Not supported |
| ARM64 PCs, Raspberry Pi and Apple Silicon | No supported Oscara build |
| Legacy BIOS | Developer-reported Beta 9I virtual machine smoke test |
| UEFI | Build support; boot validation remains pending |
| Secure Boot | Unsigned preview images; not supported as shipped |
| Wi-Fi, Bluetooth, graphics and suspend | Device-dependent; no universal compatibility guarantee |

For initial testing, use a disposable VM with two virtual CPU cores, 4 GB RAM and no personal disks attached. These are suggested test settings, not measured minimum requirements. Do not assume that every AMD64 computer is supported.

## Beta 9I · Improvements

[Download the full ISO · 948 MiB](https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.9I/oscara-os-1.0-beta.9I-amd64.iso) · [SHA-256](https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.9I/ISO.sha256) · [Build guide](BUILD.md)

One bootable image for 64-bit PCs. Aero Game Center and Bridge are built in. No ZIP extraction, assembly script or earlier version is required. Choose **Try Oscara OS** to explore the live session. The installer can erase disks.

## Release highlights and verification

Beta 9I integrates Aero Game Center and Bridge in the full ISO, including library search, filters, game launching, supported playtime tracking and optional software discovery. It builds on the Beta 8E desktop and Beta 9 additions.

| Check | Evidence status |
| --- | --- |
| Public ISO and checksum asset | Published on GitHub |
| Release publishing workflow | Successful recorded run |
| ISO checksum comparison | Developer-reported pass |
| BIOS live boot, Welcome and Game Center | Developer-reported QEMU smoke test with 2 vCPUs and 2 GiB RAM |
| Physical hardware, installation and UEFI boot | Pending validation |
| Gaming compatibility and sustained stability | Pending validation |

See the [Beta 9I release notes](https://github.com/OscaraDevOS/Oscara/releases/tag/oscara-1.0-beta.9I) and [publishing workflow](https://github.com/OscaraDevOS/Oscara/actions/runs/51367875109). Publication success does not establish hardware compatibility or comprehensive testing.

## How Oscara releases are named

Oscara uses a stage, milestone number and optional alphabetic suffix, for example **Beta 9I**.

| Part | Meaning |
| --- | --- |
| Alpha / Beta | Development stage; beta builds are test releases. |
| Number | Main milestone, such as 8 or 9. |
| A | Alpha |
| B | Bugfix |
| C | Compatibility |
| D | Development |
| E | Enhanced |
| F | Feature |
| H | Hotfix |
| I | Improvements |
| O | Optimization |
| R | Revision |
| S | Security |
| X | Experimental |

Suffixes can be combined: **Beta 8ECO** means Enhanced, Compatibility and Optimization. This is the previously proposed naming scheme, with I added from the published Beta 9I release. Unlisted letters are not yet defined. Suffixes do not imply stable status. Historical Beta 8E filenames may use `8.1`.

**Codenames** are separate from version identifiers. Oscara also uses sweets and dessert names for its creative release identity.

| Release | Codename / public release name |
| --- | --- |
| Beta 7 | Renaissance |
| Beta 8 | Aquamarine |
| Beta 8E | Blueberry Shortcake (Aquamarine family) |
| Beta 9 | Gummy Bear |
| Beta 9E | Gummy Worm |
| Beta 9I | Improvements (published release name) |

See the [release archive](https://github.com/OscaraDevOS/Oscara/releases) for published builds and their exact tags.

## App guide

This guide covers the Beta 8E desktop and the additions in Beta 9I. Beta 7 introduced the Renaissance tools, Beta 8 added the Aquamarine apps and Beta 8E added device and notification controls. Names can vary by build. Press **Super** or **Alt+F1** to find apps. If Game Center, Bridge or Boost is hidden, switch from Lite to Complete in Personalize.

### Everyday apps

| App | What it does |
| --- | --- |
| Welcome to Oscara | Guides first login and opens setup, network and installation options. |
| Start | Finds apps, opens personal folders and shows session and power controls. |
| Application Finder | Searches installed desktop launchers and runs commands. |
| Libraries / Files | Groups Documents, Music, Pictures and Videos with shortcuts to storage and Trash. |
| File Manager (Thunar) | Copies, moves, renames and deletes files and browses devices. |
| Web Browser (Firefox ESR) | Opens websites and downloads files. |
| Calculator (Galculator) | Handles everyday arithmetic and scientific calculations. |
| Oscara Notes | Opens and saves small UTF-8 text notes. |
| Mousepad | Edits plain text and configuration files in tabs. |
| Oscara Paint | Draws with adjustable brushes, undoes strokes and exports PNG images. |
| Oscara Photos | Browses selected pictures and plays slideshows. |
| Ristretto | Opens individual image files and zooms or rotates the view. |
| Oscara Media | Queues local music and video files for playback in Parole. |
| Parole | Plays supported audio and video files. |
| Oscara Recorder | Records microphone audio as WAV files in Music/Recordings. |
| Oscara Connect | Opens mounted volumes and Computer for removable storage. Phone pairing is unavailable. |

### Desktop and connections

| App | What it does |
| --- | --- |
| System Settings / Oscara Control Center | Finds common settings and opens the appropriate configuration panel. |
| Xfce Settings Manager | Configures displays, sessions, keyboard shortcuts, mouse, accessibility, default apps and window behavior. |
| Oscara Personalize | Selects Lite or Complete, wallpapers, accents, chimes, motion and the optional desktop meter. |
| Oscara Appearance | Applies visual presets including light, dark and reduced effects. |
| Oscara Sound | Adjusts volume, mutes output and checks the audio device. |
| Network | Scans for Wi-Fi, connects, reconnects and shows troubleshooting details. |
| Network Connections | Edits saved NetworkManager profiles and wired or wireless settings. |
| Devices and Drivers | Lists PCI and USB devices and bound kernel drivers. It does not install drivers. |
| Notification Center | Opens Do Not Disturb and notification settings from the taskbar bell. History depends on recording settings. |
| Power Manager | Configures display sleep, power actions and battery behavior where supported. |
| Panel and Show Desktop | Manages shortcuts, open windows, status icons and the clock, and reveals the desktop. |

### Software, games and maintenance

| App | What it does |
| --- | --- |
| Oscara Store | Searches a curated Debian catalog and offers package installation and removal. |
| Synaptic / Software & Updates | Browses the wider package catalog and reviews dependency changes. |
| Oscara Update Manager | Shows system versions and APT history, checks for package updates and offers package repair. It does not upgrade between Oscara betas. |
| Oscara Game Center | Finds installed games, launches them and tracks playtime when supported. |
| Oscara Bridge | Checks compatibility and manages the optional experimental Sober Flatpak. Roblox is not included. |
| Oscara Boost | Monitors CPU, memory, disk, available GPU counters and thermal sensors. |
| Desktop Meter | Displays a small optional resource monitor. |
| Oscara Care | Summarizes system health and links to recovery, networking and updates. |
| Xfce Task Manager | Lists running processes and resource usage and can stop a selected process. |
| Oscara System Information (Fastfetch) | Prints system and hardware information with the Oscara logo. |
| About Oscara | Shows release information and project identity. |
| Terminal (Xfce Terminal) | Runs shell commands and shows package operations. |
| Oscara Folder Backup | Saves a folder as an unencrypted tar.gz archive. Keep it on separate storage. |
| Oscara Recovery | Checks system and repository health and provides troubleshooting tools. |
| Install Oscara OS (Calamares) | Guides disk selection, account creation and installation from the live desktop. |

### Optional downloads

The Store offers **AisleRiot** for solitaire, **Mines** for logic puzzles, **SuperTux** for platform gaming, **GIMP** for photo editing, **Inkscape** for vector drawing, **LibreOffice Writer** for documents, **VLC** for media, **Archive Manager** for compressed files and **Flatpak** for sandboxed apps.

Beta 9I integrates Aero Game Center and Bridge. They add **Steam** for PC game libraries, **Prism Launcher** for Minecraft Java with a licensed account, and **Sober** for experimental Roblox compatibility. Bridge can also manage personal Flatpaks including **LibreOffice** for office work, **GIMP** and **VLC**. These Portal changes are outside the Beta 8E ISO. Third-party services and games need their own accounts and may change compatibility.

## Performance and transparency

Oscara aims to remain responsive on modest 64-bit computers. No independently verified minimum RAM, idle memory, boot time or gaming FPS figures are currently published here. The ISO download size is not its installed size or runtime memory consumption.

For comparable community benchmarks, record the exact release, hardware, RAM, storage type, desktop mode, boot method and time since login. Measure idle memory with `free -m` (include available memory), CPU utilization, boot time and application responsiveness. Distinguish cold boots from warm boots and virtual machines from physical hardware. See [free(1)](https://man7.org/linux/man-pages/man1/free.1.html).

## Known limitations

- Oscara is a public beta, not a production-ready operating system.
- Installation and hardware support require more validation.
- Secure Boot signing and automatic upgrades between Oscara beta releases are unavailable.
- Device information is not an automatic driver installer; Connect is not a phone-pairing service.
- Folder Backup produces unencrypted archives.
- Third-party games and services may change compatibility; Roblox via Sober is experimental and is not bundled.
- Live session changes normally disappear after shutdown.

## Development direction

The following are priorities, not shipped features or guaranteed release dates:

1. Improve AMD64 stability, installation reliability and hardware coverage.
2. Refine the Aero desktop, accessibility and responsiveness.
3. Validate gaming and application compatibility.
4. Publish reproducible benchmark results and documented release checks.
5. Move beyond beta only after critical defects are resolved and release candidates pass documented tests.

Native ARM64 and 32-bit editions are not currently supported or committed. Architecture expansion should depend on available maintainers, test hardware and demonstrated demand.

## Test safely

Compare the ISO SHA-256 with the value in its release notes. On Windows run `Get-FileHash .\filename.iso -Algorithm SHA256`. On Linux run `sha256sum filename.iso`. Substitute your actual filename. Stop if the values differ.

Use an existing Ventoy data partition or write the ISO to a dedicated USB with Rufus. Imaging erases that USB. These preview images lack Secure Boot signing. Back up important data and have any disk encryption recovery keys available before changing firmware settings. Hardware support varies, especially wireless adapters and graphics.

When reporting a problem, include the release, hardware model, boot method, reproduction steps and any error text. Remove usernames, network names and private information first.

## Aero Game Center • Beta 9 add-on

![Game Center with library filters and three Flathub downloads](docs/game-center.png)

**Beta 9I already includes these apps.** The add-on below is for the earlier Beta 9 build.

[Download Game Center and Bridge](https://oscaradevos.github.io/Oscara/Oscara-Aero-Game-Center.zip). On an installed Beta 9 desktop, extract the ZIP, enter the Oscara-Portal folder and run `python3 install.py` as your desktop user. Find **Oscara Game Center (Portal)** in Applications. Use `python3 install.py --remove` to remove the add-on.

Search the library or select Installed or Discover. Downloads require network access and disk space. Sober is experimental, Steam uses its community Flatpak and Minecraft Java uses Prism Launcher. Gameplay remains unverified. The add-on is separate from the historical releases.


## Building and contributing

Start with the [build guide](BUILD.md). The current remaster process uses a checksum-verified historical base image; identical output hashes are not guaranteed between rebuilds. Inspect scripts before running them and build in a disposable environment.

Contributions are welcome through [GitHub issues](https://github.com/OscaraDevOS/Oscara/issues) and [pull requests](https://github.com/OscaraDevOS/Oscara/pulls). Useful contributions include reproducible bug reports, hardware test results, accessibility improvements, documentation, translations and code fixes. Explain the problem, proposed change and testing performed.

## Frequently asked questions

**Is Oscara free and open source?** The project is published under GNU GPL v3. Individual bundled applications and third-party services have their own licenses and terms.

**Can I use it as my daily operating system?** It is currently a test release. Use a VM first and avoid relying on it for irreplaceable data or critical work.

**Can I run Windows applications?** No universal Windows application compatibility is promised. Individual compatibility tools and applications need separate testing.

**Does Oscara include Steam, Minecraft or Roblox?** Game Center offers optional downloads or compatibility tools. Games, accounts and licenses are separate; gameplay is not guaranteed.

**Can I install it on an ARM laptop?** No supported ARM64 build currently exists.

## Project links

- [Official website](https://oscaradevos.github.io/Oscara/)
- [Horizonware on YouTube](https://youtube.com/@Horizonware-Oscara)
- [Release archive](https://github.com/OscaraDevOS/Oscara/releases)
- [Issue tracker](https://github.com/OscaraDevOS/Oscara/issues)
- [GNU GPL v3 license](LICENSE)

---

**Oscara OS · Horizonware — Technology should feel welcoming again.**
