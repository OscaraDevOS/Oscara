#!/usr/bin/python3
"""Read-only recovery diagnostics and guidance for Oscara."""

import argparse
from contextlib import suppress
import os
from pathlib import Path
import signal
import subprocess
import tempfile
import threading

import gi

gi.require_version("Gtk", "3.0")
gi.require_version("Gdk", "3.0")
from gi.repository import GLib, Gdk, Gio, Gtk

from recovery_report import live_session, save_report, support_report

APP_ID = "org.horizonware.Oscara.Recovery"
RECOVERY_OPTION = "oscara.recovery=1"

BACKUP_STEPS = (
    "Connect a separate destination drive with enough space. Use the Details tab "
    "to distinguish the source and destination by their device names and sizes.",
    "Mount the source with a recovery tool that explicitly supports read-only access "
    "for its filesystem. Have the recovery key ready for an encrypted source. Opening "
    "an unmounted source in the file manager can mount it with write access.",
    "Open the file manager once the source is mounted read-only. Copy the files you "
    "need to the separate destination. Open several files on the destination to "
    "check that the copies work.",
    "If the source repeatedly reports I/O errors or disconnects, stop and consider "
    "professional recovery. Access to the original files depends on the condition "
    "of the source and its encryption.",
)

KERNEL_STEPS = (
    "Save your work before restarting. The live session stores its changes in memory.",
    "Start the installed system and open its GRUB menu. Choose Advanced options "
    "for Oscara or Debian if the menu lists it.",
    "Select an earlier kernel version that previously worked. An earlier choice is "
    "available only if the installed system has kept that kernel.",
    "If the installed system still stops, start the Oscara USB and choose Recovery "
    "from its boot menu. You can use this assistant to review startup warnings and "
    "plan a backup.",
)

UPDATE_STEPS = (
    "Back up important files. Plug in power, check free space with df -h / /boot, "
    "and let any running update finish. Leave package lock files in place.",
    "On the affected installation, open Terminal and run dpkg --audit. "
    "You can also read the package audit on the Details tab. If it reports a "
    "storage error, stop and check the drive before continuing.",
    "If configuration was interrupted, run sudo dpkg --configure -a to finish "
    "pending package scripts. Read any prompts carefully.",
    "For unmet dependencies, preview changes with apt-get -s --fix-broken install. "
    "If the proposed changes are safe, run sudo apt-get --fix-broken install "
    "and review the list again before confirming. Downloads may require a connection. "
    "Cancel unexpected removals and keep signature checks enabled.",
    "Run dpkg --audit again and then sudo apt-get check. If errors persist, "
    "save the support summary under Details and ask for help before restarting. "
    "When both checks pass, reopen Update Manager.",
)

STYLE = b"""
.oscara-recovery-window {
    background-color: #edf9ff;
}
.oscara-recovery-header {
    background-color: #b4f3ff;
    background-image: linear-gradient(to bottom, #f5feff, #b4f3ff 42%, #6cc3e9 54%, #88d9f2);
    border: 1px solid #199ddd;
    border-bottom-color: #58aa55;
    border-radius: 12px;
    box-shadow: inset 0 1px #ffffff;
    padding: 16px;
}
.oscara-recovery-header label {
    color: #14394d;
}
.oscara-recovery-title {
    font-size: 1.55em;
    font-weight: bold;
}
.oscara-recovery-panel {
    padding: 10px;
}
.oscara-recovery-task {
    background-color: #f6fcff;
    background-image: linear-gradient(to bottom, #ffffff, #e4f4fb);
    border: 1px solid #a4d3e4;
    border-radius: 9px;
    padding: 10px;
}
.oscara-recovery-task label {
    color: #183c50;
}
.oscara-recovery-window stackswitcher button:checked {
    background-color: #9ce780;
    background-image: linear-gradient(to bottom, #eefde5, #a9ec90 46%, #73d64f);
    border-color: #548d48;
    color: #183b2f;
    text-shadow: none;
}
.oscara-recovery-window stackswitcher button:checked label {
    color: #183b2f;
}
.oscara-recovery-dark {
    background-color: #1c303b;
}
.oscara-recovery-dark .oscara-recovery-header {
    background-color: #20536a;
    background-image: linear-gradient(to bottom, #37778c, #24637f 46%, #16465e 54%, #20536a);
    border-color: #63aac3;
    border-bottom-color: #73d64f;
    box-shadow: inset 0 1px #7fbdcc;
}
.oscara-recovery-dark .oscara-recovery-header label,
.oscara-recovery-dark .oscara-recovery-task label {
    color: #eefbff;
}
.oscara-recovery-dark .oscara-recovery-task {
    background-color: #243e4b;
    background-image: linear-gradient(to bottom, #2b4856, #243e4b);
    border-color: #4f788a;
}
.oscara-recovery-flat .oscara-recovery-header,
.oscara-recovery-flat .oscara-recovery-task,
.oscara-recovery-flat stackswitcher button:checked {
    background-image: none;
    box-shadow: none;
}
"""


def run_command(arguments, timeout=10, environment=None):
    """Collect a command's output, stopping its subprocesses on timeout."""
    try:
        with subprocess.Popen(
            arguments,
            env=environment,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            errors="replace",
            start_new_session=True,
        ) as process:
            try:
                output, _ = process.communicate(timeout=timeout)
            except subprocess.TimeoutExpired:
                with suppress(ProcessLookupError):
                    os.killpg(process.pid, signal.SIGKILL)
                output, _ = process.communicate()
                return 124, f"Timed out after {timeout} seconds.\n{output}"
            return process.returncode, output.strip()
    except OSError as error:
        return 127, str(error)


def check_updates():
    """Use Debian APT to check signed repositories with disposable index state."""
    with tempfile.TemporaryDirectory(prefix="oscara-apt-check-") as directory:
        workspace = Path(directory)
        lists = workspace / "lists"
        (lists / "partial").mkdir(parents=True)
        cache = workspace / "cache"
        cache.mkdir()

        # Use Debian's ordinary sources and signing keys. Skip site-specific APT
        # hooks and package index format overrides for this read-only probe.
        apt_parts = workspace / "apt.conf.d"
        apt_parts.mkdir()
        apt_main = workspace / "apt-main.conf"
        apt_main.touch()
        config = workspace / "apt.conf"
        config.write_text(
            f'Dir::Etc::Parts "{apt_parts}";\nDir::Etc::Main "{apt_main}";\n',
            encoding="utf-8",
        )
        environment = {**os.environ, "APT_CONFIG": str(config), "LC_ALL": "C"}
        result, details = run_command(
            [
                "apt-get",
                "-o", f"Dir::State::lists={lists}",
                "-o", f"Dir::State::extended_states={workspace / 'extended_states'}",
                "-o", f"Dir::Cache={cache}",
                "-o", "Debug::NoLocking=true",
                "-o", "APT::Update::Error-Mode=any",
                "-o", "Acquire::Languages=none",
                "-o", "Acquire::Retries=0",
                "-o", "Acquire::http::Timeout=6",
                "-o", "Acquire::https::Timeout=6",
                "update",
            ],
            timeout=45,
            environment=environment,
        )

    if result == 0:
        heading = "APT refreshed signed repository metadata in temporary storage."
    else:
        heading = (
            "The repository check could not finish. Check the network connection "
            "and try again. If APT reports an untrusted or expired signature, keep "
            "signature checks enabled and verify the system time and repository."
        )
    return result, f"{heading}\n\n{details}"


def diagnostics():
    sections = [
        ("Current system", f"Kernel {os.uname().release}\nArchitecture {os.uname().machine}"),
    ]
    for title, command in (
        ("Package audit", ["dpkg", "--audit"]),
        ("Failed services", ["systemctl", "--failed", "--plain", "--no-pager"]),
        ("Disks and mount points", ["lsblk", "-o", "NAME,SIZE,TYPE,FSTYPE,RO,MOUNTPOINTS"]),
        (
            "Warnings from this boot",
            ["journalctl", "-b", "-p", "warning", "-n", "120", "--no-pager", "-o", "short-monotonic"],
        ),
    ):
        result, output = run_command(command)
        sections.append((title, output or ("No entries" if result == 0 else "Details unavailable")))
    return "\n\n".join(f"{title}\n{output}" for title, output in sections)


def text_label(message):
    label = Gtk.Label(label=message, xalign=0)
    label.set_line_wrap(True)
    label.set_max_width_chars(80)
    return label


class RecoveryWindow(Gtk.ApplicationWindow):
    def __init__(self, application, recovery_boot):
        super().__init__(application=application, title="Oscara Recovery")
        self.application = application
        self.set_default_size(728, 560)
        self.set_icon_name("oscara")
        self.set_position(Gtk.WindowPosition.CENTER)
        self.closed = False
        self.loaded = False
        self.connect("destroy", self.on_destroy)

        context = self.get_style_context()
        context.add_class("oscara-recovery-window")
        settings = Gtk.Settings.get_default()

        def update_style(settings, _property=None):
            theme = settings.get_property("gtk-theme-name")
            for style, preset in (("oscara-recovery-dark", "Oscara-Dark"),
                                  ("oscara-recovery-flat", "Oscara-Low")):
                if theme == preset:
                    context.add_class(style)
                else:
                    context.remove_class(style)

        update_style(settings)
        style_handler = settings.connect("notify::gtk-theme-name", update_style)
        self.connect("destroy", lambda _window: settings.disconnect(style_handler))

        root = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        root.set_border_width(16)
        self.add(root)

        banner = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        banner.get_style_context().add_class("oscara-recovery-header")
        heading = text_label("Oscara needs a little help" if recovery_boot else "Oscara Recovery")
        heading.get_style_context().add_class("oscara-recovery-title")
        banner.pack_start(heading, False, False, 0)
        banner.pack_start(
            text_label("Review startup problems, plan a backup, or check this session."),
            False,
            False,
            0,
        )
        root.pack_start(banner, False, False, 0)

        self.stack = Gtk.Stack()
        switcher = Gtk.StackSwitcher(stack=self.stack, halign=Gtk.Align.CENTER)
        root.pack_start(switcher, False, False, 0)
        root.pack_start(self.stack, True, True, 0)

        overview = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        overview.get_style_context().add_class("oscara-recovery-panel")
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(overview)
        self.stack.add_titled(scroll, "overview", "Recovery")
        for description, caption, page in (
            ("Keep a copy of important files before making changes to a drive.",
             "Plan a Backup", "backup"),
            ("If startup broke after a kernel update, try an earlier version in GRUB.",
             "Show Boot Steps", "kernel"),
            ("Resume an interrupted package update on your installed system.",
             "Update Guide", "updates"),
            ("Check startup warnings and save a redacted support summary.",
             "View Details", "technical"),
        ):
            box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=12)
            box.get_style_context().add_class("oscara-recovery-task")
            overview.pack_start(box, False, False, 0)
            box.pack_start(text_label(description), True, True, 0)
            button = Gtk.Button(label=caption)
            button.connect("clicked", lambda _button, name=page: self.stack.set_visible_child_name(name))
            box.pack_end(button, False, False, 0)

        self.add_guide("backup", "Backup guide", BACKUP_STEPS, file_button=True)
        self.add_guide("kernel", "Earlier kernel", KERNEL_STEPS)
        steps = UPDATE_STEPS
        if live_session():
            steps = (
                "This is a live session. Package commands here affect only the live "
                "environment. Save your files and boot the installed system first. "
                "If it cannot start, see Earlier kernel or Backup guide.",
            ) + steps
        self.add_guide("updates", "Updates", steps)
        self.add_technical()
        self.stack.connect("notify::visible-child-name", self.on_page)

        footer = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        root.pack_end(footer, False, False, 0)
        for label, action in (("Shut Down", "poweroff"), ("Restart", "reboot")):
            button = Gtk.Button(label=label)
            button.connect("clicked", self.power, action)
            footer.pack_end(button, False, False, 0)

        provider = Gtk.CssProvider()
        provider.load_from_data(STYLE)
        Gtk.StyleContext.add_provider_for_screen(
            Gdk.Screen.get_default(), provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION
        )

    def on_destroy(self, _window):
        self.closed = True

    def add_guide(self, name, title, steps, file_button=False):
        guide = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        guide.get_style_context().add_class("oscara-recovery-panel")
        for number, step in enumerate(steps, start=1):
            guide.pack_start(text_label(f"{number}. {step}"), False, False, 0)
        if file_button:
            button = Gtk.Button(label="Open Files", halign=Gtk.Align.START)
            button.connect("clicked", self.open_files)
            guide.pack_start(button, False, False, 0)
            if Path("/usr/lib/oscara/renaissance").is_file():
                archive = Gtk.Button(label="Back up a folder…", halign=Gtk.Align.START)
                archive.connect("clicked", lambda _: subprocess.Popen(["/usr/lib/oscara/renaissance", "backup"]))
                guide.pack_start(archive, False, False, 0)
        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.NEVER, Gtk.PolicyType.AUTOMATIC)
        scroll.add(guide)
        self.stack.add_titled(scroll, name, title)

    def add_technical(self):
        view = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        view.get_style_context().add_class("oscara-recovery-panel")
        self.stack.add_titled(view, "technical", "Details")
        self.status = text_label("Review any personal details before sharing diagnostic text.")
        view.pack_start(self.status, False, False, 0)

        scroll = Gtk.ScrolledWindow()
        scroll.set_policy(Gtk.PolicyType.AUTOMATIC, Gtk.PolicyType.AUTOMATIC)
        scroll.set_shadow_type(Gtk.ShadowType.IN)
        view.pack_start(scroll, True, True, 0)
        display = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.WORD_CHAR)
        display.set_left_margin(8)
        display.set_right_margin(8)
        display.set_top_margin(8)
        self.output = display.get_buffer()
        scroll.add(display)

        actions = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        view.pack_end(actions, False, False, 0)
        self.refresh_button = Gtk.Button(label="Local details")
        self.refresh_button.connect("clicked", self.refresh)
        actions.pack_start(self.refresh_button, False, False, 0)
        self.update_button = Gtk.Button(label="Check repositories")
        self.update_button.set_tooltip_text("Refresh signed APT metadata in temporary storage.")
        self.update_button.connect("clicked", self.check_repositories)
        actions.pack_start(self.update_button, False, False, 0)
        self.summary_button = Gtk.Button(label="Preview summary")
        self.summary_button.connect("clicked", self.preview_summary)
        actions.pack_start(self.summary_button, False, False, 0)
        self.save_button = Gtk.Button(label="Save…")
        self.save_button.connect("clicked", self.save_summary)
        actions.pack_end(self.save_button, False, False, 0)
        self.copy_button = Gtk.Button(label="Copy")
        self.copy_button.connect("clicked", self.copy_details)
        actions.pack_end(self.copy_button, False, False, 0)
        for button in (self.save_button, self.copy_button):
            button.set_sensitive(False)
            button.set_tooltip_text("Preview the redacted summary first.")

    def on_page(self, _stack, _property):
        if self.stack.get_visible_child_name() == "technical" and not self.loaded:
            self.loaded = True
            self.refresh()

    def run_task(self, message, operation, completed, *, summary=False):
        self.status.set_text(message)
        controls = (self.refresh_button, self.update_button, self.summary_button)
        self.summary = None
        for button in (*controls, self.save_button, self.copy_button):
            button.set_sensitive(False)
        self.application.hold()

        def finish(output, success):
            if not self.closed:
                self.output.set_text(output)
                self.status.set_text(completed if success else "Could not finish this check.")
                for button in controls:
                    button.set_sensitive(True)
                if summary and success:
                    self.summary = output
                    self.save_button.set_sensitive(True)
                    self.copy_button.set_sensitive(True)
                    self.save_button.set_tooltip_text("Save the displayed summary to a new file.")
                    self.copy_button.set_tooltip_text("Copy the displayed summary.")
            self.application.release()
            return GLib.SOURCE_REMOVE

        def worker():
            try:
                output = operation()
            except (OSError, subprocess.SubprocessError, ValueError) as error:
                GLib.idle_add(finish, str(error), False)
            else:
                GLib.idle_add(finish, output, True)

        threading.Thread(target=worker, daemon=True).start()

    def refresh(self, _button=None):
        self.run_task("Reading system details…", diagnostics,
                      "Local logs may contain personal details. Choose Preview summary before sharing.")

    def check_repositories(self, _button):
        self.run_task(
            "Checking signed repository metadata…",
            lambda: check_updates()[1],
            "Repository access result",
        )

    def preview_summary(self, _button):
        self.run_task(
            "Preparing support summary…",
            lambda: support_report(run_command),
            "Review this redacted summary. Only the text below will be copied or saved.",
            summary=True,
        )

    def save_summary(self, _button):
        if not self.summary:
            return
        dialog = Gtk.FileChooserDialog(
            title="Save support summary as a new file", transient_for=self,
            modal=True, action=Gtk.FileChooserAction.SAVE,
        )
        dialog.add_buttons("Cancel", Gtk.ResponseType.CANCEL, "Save", Gtk.ResponseType.ACCEPT)
        dialog.set_local_only(True)
        dialog.set_current_name("Oscara-support.txt")
        filename = dialog.get_filename() if dialog.run() == Gtk.ResponseType.ACCEPT else None
        dialog.destroy()
        if filename:
            try:
                save_report(Path(filename), self.summary)
            except FileExistsError:
                self.show_error("File already exists", "Choose a new name to keep both copies.")
            except OSError as error:
                self.show_error("Could not save the summary", str(error))
            else:
                self.status.set_text("Saved the summary locally. You choose who receives it.")

    def copy_details(self, _button):
        if self.summary:
            Gtk.Clipboard.get(Gdk.SELECTION_CLIPBOARD).set_text(self.summary, -1)
            self.status.set_text("Support summary copied to the clipboard.")

    def open_files(self, _button):
        try:
            subprocess.Popen(["thunar"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except OSError as error:
            self.show_error("Could not open Files", str(error))

    def show_error(self, title, details):
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.ERROR,
            buttons=Gtk.ButtonsType.CLOSE, text=title,
        )
        dialog.format_secondary_text(details)
        dialog.run()
        dialog.destroy()

    def power(self, button, action):
        label = button.get_label()
        dialog = Gtk.MessageDialog(
            transient_for=self, modal=True, message_type=Gtk.MessageType.QUESTION,
            buttons=Gtk.ButtonsType.NONE, text=f"{label} Oscara?",
        )
        dialog.format_secondary_text("Save open documents first. Live session changes are temporary.")
        dialog.add_button("Cancel", Gtk.ResponseType.CANCEL)
        dialog.add_button(label, Gtk.ResponseType.OK)
        dialog.set_default_response(Gtk.ResponseType.CANCEL)
        confirmed = dialog.run() == Gtk.ResponseType.OK
        dialog.destroy()
        if confirmed:
            result, details = run_command(["systemctl", action])
            if result != 0:
                self.show_error(f"Unable to {label.lower()}", details)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    options = parser.add_mutually_exclusive_group()
    options.add_argument("--recovery-boot", action="store_true", help="open only for a recovery boot")
    options.add_argument("--check-updates", action="store_true", help="check signed repository access")
    options.add_argument("--updates", action="store_true", help="show the interrupted update guide")
    args = parser.parse_args()
    if args.check_updates:
        code, result = check_updates()
        print(result)
        return code
    recovery_boot = RECOVERY_OPTION in Path("/proc/cmdline").read_text().split()
    if args.recovery_boot and not recovery_boot:
        return 0

    app = Gtk.Application(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
    app.connect("command-line", activate, recovery_boot)
    return app.run(["oscara-recovery", "updates" if args.updates else "overview"])


def activate(application, command, recovery_boot):
    window = application.get_active_window() or RecoveryWindow(application, recovery_boot)
    window.show_all()
    if "updates" in command.get_arguments() and isinstance(window, RecoveryWindow):
        window.stack.set_visible_child_name("updates")
    window.present()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
