<img src="data/icons/192x192.png" width="96" height="96" alt="">

# Bellelangue

> [!IMPORTANT]
> This codebase was written with substantial help from large language models.

**Version** v<!-- version -->0.1.2<!-- /version --> · [Releases](https://github.com/L-K-M/Bellelangue/releases)

Translate a selection or draw a rectangle around text on your GNOME desktop. The translation opens near the pointer. Bellelangue also accepts typed and pasted text in its own window.

![A French selection translated into English on Fedora 44](docs/selection.png)

| Shortcut | Action |
| --- | --- |
| Super + Alt + T | Translate selected text |
| Super + Alt + Shift + T | Drag around text to recognise and translate it |
| Esc | Cancel capture or close the popup |
| Ctrl + C | Copy the translation in the popup |
| Ctrl + Enter | Translate in the desktop window |
| Ctrl + Shift + S | Swap source and target languages in the desktop window |
| Ctrl + , | Open settings in the desktop window |

Use the language buttons to correct the detected source or try another target. Navigate the popup with Tab or the arrow keys and press Enter to choose. Page Up and Page Down scroll long translations. Expand a long original with the down arrow beside it. The copy icon always copies the full original, including text recognised from the screen.

The speaker beside the original reads it aloud once the source language is known. **Listen** reads the translation. Press the same control again to stop. These controls appear when eSpeak NG is installed and require a voice for that language. With Flatpak, use the GNOME popup for playback through the host.

The desktop window shows a live count against the 4,000-character limit and disables **Translate** with an inline warning when the text is too long. **Clear** empties the original. **Swap** reverses the source and target languages; when a translation is already visible, it moves that translation into the original box and translates it back in the other direction. Errors offer **Open Settings** beside the message, while dictionary and idiom notes use a quieter style.

## Install on GNOME

Bellelangue requires **GNOME Shell 49–51**. Run `gnome-shell --version` to check. Choose one format from the [latest release](https://github.com/L-K-M/Bellelangue/releases/latest). The native installers include the GNOME Shell extension and enable this app’s signed GitHub update source. Install only from a trusted release. [Verify the downloads](docs/publishing.md#check-the-first-download) against primary fingerprint `D1D67D1FAC834831F2FF8742692A02F73F4CA2E8`.

### Fedora 44

Download the RPM and run this command in a folder containing only the chosen version.

```sh
sudo dnf install ./bellelangue-*.fc44.noarch.rpm
```

### Ubuntu 26.04 and compatible Debian systems

Download the DEB. APT checks the GNOME version and installs dependencies.

```sh
sudo apt install ./bellelangue_*_all.deb
```

### Flatpak and the GNOME Shell extension

Download `bellelangue.flatpakref` and the matching Shell extension ZIP. The reference adds the signed remote and chooses x86_64 or aarch64 automatically. It may offer the GNOME 50 runtime from Flathub. The ZIP runs inside the host GNOME Shell with its privileges.

The Flatpak requests network access for providers and downloads, GNOME Shell access to enable shortcuts, and Secret Service access for saved keys. The host extension passes selections and captures to the sandbox on request. Install espeak-ng on the host for speech.

```sh
flatpak install --user --from ./bellelangue.flatpakref
gnome-extensions install ./bellelangue-*.shell-extension.zip
```

Sign out and back in, then run `gnome-extensions enable bellelangue@lkmc.ch`. Flatpak keeps app data under `~/.var/app/ch.lkmc.Bellelangue/`. The architecture-specific .flatpak files are also available for manual installation. Use the reference above to receive signed updates.

### Updates

After the first install use GNOME Software, `sudo dnf upgrade`, `sudo apt update && sudo apt upgrade` or `flatpak update --user`. Background installation depends on your system settings. Old standalone RPM and DEB installations need one manual upgrade to enable the repository. Native updates keep your settings and keys. Sign out and back in after extension changes and enable the new extension ID if needed.

Flatpak updates the app separately from the host extension. For a new extension run `gnome-extensions install --force ./bellelangue-*.shell-extension.zip` with the new release ZIP, then sign out and back in.

### Start translating

1. Open **Bellelangue** from Activities. If **Enable** appears beside **GNOME shortcuts**, click it. Sign out and back in if GNOME has not discovered the extension yet. After upgrades, sign out and back in to load new Shell code.
2. Open **Settings**. Under **Language packs**, download a translation direction, for example **French → English**. Alternatively choose a provider. Choose your default target and click **Save**.
3. Select “Bonjour, comment allez-vous ?” in another window and press **Super + Alt + T**. If the application doesn't share a selection, use the screen area shortcut.

Check `gnome-extensions info bellelangue@lkmc.ch` if shortcuts do not work. The extension must be active. Check for conflicts in GNOME Keyboard settings. The desktop translator can run without the extension.

### Screen recognition

![A German sentence recognised from the screen and translated locally](docs/capture.png)

Tesseract runs locally. For German and French recognition, install the language data, reopen Settings and select the languages under **Text recognition**. Use only the languages you need. The translation engine detects the language after recognition.

```sh
# Fedora
sudo dnf install tesseract-langpack-deu tesseract-langpack-fra
# Ubuntu
sudo apt install tesseract-ocr-deu tesseract-ocr-fra
```

Draw a tight rectangle around a line or paragraph. Low contrast, small text and complex layouts can cause mistakes. Review the original in the popup.

## Translation engines

- **Offline language packs** use Argos models for French, German, Italian and Spanish to or from English. For German → French, install German → English and English → French. This intermediate step can lose meaning. Bellelangue detects one source language per selection. For mixed-language passages, translate one language at a time. If a short word has several possible languages, choose the source manually.
- **DeepL** uses the API Free or API Pro endpoint and the corresponding key. **LibreTranslate** accepts a complete translation URL and an optional key.
- **Ollama** and **llama.cpp** connect to a local server. Choose a locally hosted model with good language and JSON support.
- **OpenAI**, **Anthropic**, **Venice**, **OpenRouter** and **OpenAI compatible** accept a model ID. For a custom provider, enter the full Chat Completions URL. **Models** requests the catalog using the entered or stored key. You can also type an ID. Chat models are asked for a dictionary gloss for individual words and an explanation for idioms. Output quality and language support depend on the provider.

The first offline download creates a private Python environment with CTranslate2, SentencePiece and wordfreq from PyPI. This needs access to PyPI, its file host and compatible binary wheels. For short selections Bellelangue compares local word frequencies across the five supported languages. If you installed packs with an earlier version, choose **Settings → Language packs → Update** when offered to add the word lists. This keeps your existing packs.

Packs come from argos-net.com. You can cancel a transfer before installation. Bellelangue checks each pack against its bundled SHA-256 digest before installing it. Downloads are independent of saving your default languages. The models and their original licenses belong to their respective publishers. They are not bundled. After installation, offline translation needs no network connection.

### Privacy and limits

- Only the shortcuts request a selection or capture a region. GNOME's primary selection can outlive focus changes. Check what you select before invoking a shortcut. No keyboard simulation, clipboard fallback or background screen monitoring is used.
- Captures travel through memory and pipes. Only text goes to a translation engine. The regular clipboard changes when you copy. Bellelangue keeps no history. Other software, including clipboard managers, may retain copied text.
- External translation requires **Allow sending text** for the selected provider, endpoint and model. Fees and provider retention policies may apply. Some common secret patterns are blocked, but the filter can miss sensitive content. Local servers can also forward requests. Check the server configuration. Dismissing a request cannot recall text already sent.
- Settings are stored under `~/.config/bellelangue`. API keys use Secret Service, scoped by provider and endpoint. To delete a stored key, select **Remove saved key** and **Save** before switching providers or uninstalling. The downloaded runtime and models live under `~/.local/share/bellelangue/{runtime,packs}`. XDG directory overrides apply.
- Selections and recognised text are limited to 4,000 characters. The image limit is 16 megapixels and 32 MiB. Quick changes in the popup and desktop language menus apply to that translation. Use Settings to change the defaults.

## Development

On Fedora 44 with GNOME, install the dependencies and build from the repository root.

```sh
sudo dnf install rpm-build glib2-devel desktop-file-utils python3-gobject libadwaita \
  python3-pillow python3-langdetect python3-pip libsecret tesseract tesseract-langpack-eng espeak-ng
python3 -m unittest discover -s tests
scripts/build-rpm
```

The RPM, source archive and checksums are written to `dist/`. With `dpkg-deb` installed, run `scripts/build-deb` for the Debian package. Run `sha256sum --check --ignore-missing SHA256SUMS` in the download directory to check the files.

For a per-user installation on Linux, use `scripts/install --user` with the runtime dependencies above. Use `scripts/uninstall-user` to remove that copy while preserving settings, keys and packs. Avoid mixing per-user and system packages.

The extension reads the primary selection with [St.Clipboard](https://gnome.pages.gitlab.gnome.org/gnome-shell/st/enum.ClipboardType.html) and captures a [Shell screenshot area](https://gnome.pages.gitlab.gnome.org/gnome-shell/shell/method.Screenshot.screenshot_area.html). A short-lived Python process receives JSON or PNG on stdin and returns a result on stdout. The GTK window uses the same worker. Provider, keyring, packaging and extension patterns are adapted from [Belleprose](https://github.com/L-K-M/Belleprose). The offline runtime uses [Argos language packs](https://argos-translate.readthedocs.io/en/latest/) and [CTranslate2](https://opennmt.net/CTranslate2/python/ctranslate2.Translator.html).

The automated tests use synthetic text and local fixtures. For desktop verification, exercise selection, reverse-direction dragging, Esc, Ctrl + C, changing targets, an empty selection, a missing pack, the Settings dialog and the typed translator. Use a disposable GNOME session for shortcut tests.

## Releases

See [Publishing Bellelangue](docs/publishing.md) for builds, signed updates and verification. To remove a native package and its repository use `sudo dnf remove bellelangue` or `sudo apt purge bellelangue`. For Flatpak run `gnome-extensions uninstall bellelangue@lkmc.ch` and `flatpak uninstall --user ch.lkmc.Bellelangue`.

### Flatpak builds

Install flatpak-builder, the GNOME 50 SDK and runtime from Flathub, zip and the GLib schema compiler. Run `scripts/build-flatpak` for the current architecture. The bundle includes Tesseract, Leptonica, English, French, German, Italian and Spanish tessdata_fast, and pinned Python dependencies. Their licenses remain in the bundle. The matching ZIP launches the translator with Flatpak for both shortcuts. The native extension uses the system executable.

## License

Bellelangue is released under the [Unlicense](LICENSE). Dependencies and language data retain their own licenses.
