# Oscara
Oscara -- Remember the era when your computer used to feel alive? We're pairing that with modern capabilities.

**Horizonware** · Technology should feel welcoming again.

[Official Oscara website](https://oscaradevos.github.io/Oscara/) · [All releases](https://github.com/OscaraDevOS/Oscara/releases) · [Report an issue](https://github.com/OscaraDevOS/Oscara/issues)

Oscara brings glass window frames, a sunlit Start orb and an aquatic desktop to 64-bit PCs. It uses Debian 13 and Xfce. The builds here are **test releases**. Start with a disposable virtual machine, two CPU cores, 4 GB of memory and no personal drives attached. Choose **Try Oscara OS**. Live changes typically disappear after shutdown. The installer can erase data.

## Beta 9I · Improvements

[Download the full ISO · 948 MiB](https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.9I/oscara-os-1.0-beta.9I-amd64.iso) · [SHA-256](https://github.com/OscaraDevOS/Oscara/releases/download/oscara-1.0-beta.9I/ISO.sha256) · [Build guide](BUILD.md)

One bootable image for 64-bit PCs. Aero Game Center and Bridge are built in. No ZIP extraction, assembly script or earlier version is required. Choose **Try Oscara OS** to explore the live session. The installer can erase disks.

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

## Test safely

Compare the ISO SHA-256 with the value in its release notes. On Windows run `Get-FileHash .\filename.iso -Algorithm SHA256`. On Linux run `sha256sum filename.iso`. Substitute your actual filename. Stop if the values differ.

Use an existing Ventoy data partition or write the ISO to a dedicated USB with Rufus. Imaging erases that USB. These preview images lack Secure Boot signing. Back up important data and have any disk encryption recovery keys available before changing firmware settings. Hardware support varies, especially wireless adapters and graphics.

When reporting a problem, include the release, hardware model, boot method, reproduction steps and any error text. Remove usernames, network names and private information first.

## Aero Game Center • Beta 9 add-on

![Game Center with library filters and three Flathub downloads](docs/game-center.png)

**Beta 9I already includes these apps.** The add-on below is for the earlier Beta 9 build.

[Download Game Center and Bridge](https://oscaradevos.github.io/Oscara/Oscara-Aero-Game-Center.zip). On an installed Beta 9 desktop, extract the ZIP, enter the Oscara-Portal folder and run `python3 install.py` as your desktop user. Find **Oscara Game Center (Portal)** in Applications. Use `python3 install.py --remove` to remove the add-on.

Search the library or select Installed or Discover. Downloads require network access and disk space. Sober is experimental, Steam uses its community Flatpak and Minecraft Java uses Prism Launcher. Gameplay remains unverified. The add-on is separate from the historical releases.
