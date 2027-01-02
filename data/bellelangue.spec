Name: bellelangue
Version: 0.1.2
Release: 1%{?dist}
Summary: Translate selections and screen regions in GNOME
License: Unlicense
URL: https://github.com/L-K-M/Bellelangue
Source0: %{name}-%{version}.tar.gz
BuildArch: noarch
BuildRequires: glib2-devel
BuildRequires: desktop-file-utils
BuildRequires: python3
BuildRequires: python3-gobject
BuildRequires: python3-pillow
BuildRequires: python3-langdetect
BuildRequires: libadwaita >= 1.5
Requires: python3 >= 3.11
Requires: python3-gobject
Requires: python3-pillow
Requires: python3-langdetect
Requires: python3-pip
Requires: python3-venv
Requires: libsecret
Requires: libadwaita >= 1.5
Requires: gnome-shell >= 49
Requires: gnome-shell < 52
Requires: tesseract
Requires: tesseract-langpack-eng
Recommends: espeak-ng

%description
Translate selected text and text in a screen region using a GNOME Shell
shortcut. Run OCR locally and choose offline packs or a translation provider.

This package enables signed updates from the project on GitHub.

%prep
%autosetup

%build

%install
DESTDIR=%{buildroot} bash scripts/install --package

install -Dm644 data/updates/signing-key.asc %{buildroot}/etc/pki/rpm-gpg/RPM-GPG-KEY-bellelangue
install -Dm644 data/updates/bellelangue.repo %{buildroot}/etc/yum.repos.d/bellelangue.repo

%check
desktop-file-validate %{buildroot}%{_datadir}/applications/ch.lkmc.Bellelangue.desktop
python3 -c 'import bellelangue.desktop, bellelangue.worker'
python3 -m unittest discover -s tests

%files
/etc/pki/rpm-gpg/RPM-GPG-KEY-bellelangue
%config(noreplace) /etc/yum.repos.d/bellelangue.repo
%license LICENSE
%doc README.md
%{_bindir}/bellelangue
%{_datadir}/bellelangue/
%{_datadir}/gnome-shell/extensions/bellelangue@lkmc.ch/
%{_datadir}/metainfo/ch.lkmc.Bellelangue.metainfo.xml
%{_datadir}/applications/ch.lkmc.Bellelangue.desktop
%{_datadir}/icons/hicolor/*/apps/ch.lkmc.Bellelangue.png

%changelog
* Sun Dec 27 2026 Bellelangue developers - 0.1.2-1
- Improve detection for short selections and show progress for language packs.
- Add playback and copy controls for originals, and reject incomplete translations.

* Sun Dec 27 2026 Bellelangue developers - 0.1.1-1
- Configure signed GitHub updates and move GNOME identifiers to ch.lkmc.

* Sun Dec 20 2026 Bellelangue developers - 0.1.0-1
- Initial Fedora build.
