# Known-good environment for the headless GNOME Shell / GTK smoke tests.
# Build: docker build -t bellelangue-check:local tests/gnome
#
# Ubuntu 26.04 ships GNOME Shell 50 and the GTK 4 / libadwaita versions the
# app targets (GNOME Shell 49-51). The same image is used by run.sh.
FROM ubuntu:26.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get -y --no-install-recommends install \
      gnome-shell \
      gjs \
      dbus-daemon \
      python3-dbusmock \
      python3-gi \
      gir1.2-gtk-4.0 \
      gir1.2-adw-1 \
      python3-pil \
      python3-langdetect \
      libglib2.0-bin \
      libglib2.0-dev-bin \
      tesseract-ocr \
      ca-certificates \
    >/tmp/bellelangue-gnome-apt.log 2>&1 \
    || { tail -40 /tmp/bellelangue-gnome-apt.log; exit 1; }

RUN useradd -m tester
