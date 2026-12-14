# Uninstallation

Remove the Debian package while keeping local conversations and settings:

```bash
sudo apt remove hardwareai
```

This intentionally preserves user data at `~/.local/share/hardwareai` and logs at `~/.local/state/hardwareai`. AppImage users can remove the downloaded file and any desktop shortcut they created.

To permanently remove HardwareAI data after uninstalling, separately run:

```bash
rm -rf -- "$HOME/.local/share/hardwareai" "$HOME/.local/state/hardwareai"
```

This removes conversations, settings, scans, and logs and cannot be undone.
