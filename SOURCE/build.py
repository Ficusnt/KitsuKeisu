#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
build.py — Compila KitsuKeisuu con PyInstaller.

OS-agnóstico:
  - Windows:  FoxCapitalWin-{VERSION}.exe  (con icono ICON/fox.ico)
  - Linux:    KitsuKeisuu-Tux-{VERSION}.AppImage  (via PyInstaller + appimagetool)

El ejecutable final queda en la raíz del proyecto; build/ y dist/ se
borran (son intermedios). En debug/ se guarda warn-*.txt con los avisos
de dependencias de PyInstaller.

Uso:
    python build.py
"""
import os
import shutil
import subprocess
import sys
import time
import argparse

# build.py vive en SOURCE/; la raíz del proyecto es su carpeta padre.
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPEC = os.path.join(ROOT, "INSTALL", "KitsuKeisuu.spec")
DEBUG_DIR = os.path.join(ROOT, "debug")
IS_WIN = os.name == "nt"
IS_LINUX = os.name == "posix" and not IS_WIN
IS_X86 = os.uname().machine in ("i386", "i686") if IS_LINUX else False

# Nombre que produce el spec de PyInstaller (estable, sin versión).
SPEC_EXE_NAME = "KitsuKeisuuWin"


def read_version():
    """Lee la versión del archivo VERSION en la raíz del proyecto."""
    version_file = os.path.join(ROOT, "VERSION")
    try:
        with open(version_file, encoding="utf-8") as f:
            v = f.read().strip()
        if v:
            return v
    except OSError:
        pass
    return "2.0"


# Nombre final del ejecutable en la raíz, con la versión embebida.
VERSION = read_version()
OUT_NAME = f"KitsuKeisuu-Win-{VERSION}.exe" if IS_WIN else f"KitsuKeisuu-Tux-{VERSION}"


def _rmtree(folder):
    """Borra un directorio; reintenta ante bloqueos transitorios (Windows:
    Explorer/antivirus a veces retienen el folder por unos instantes)."""
    if not os.path.isdir(folder):
        return
    print(f"  limpiando {os.path.basename(folder)}/")
    for attempt in range(4):
        try:
            shutil.rmtree(folder)
            return
        except OSError as exc:
            if attempt == 3:
                # Bloqueo persistente (antivirus, un exe abierto): avisamos y seguimos.
                print(f"  (aviso) no se pudo limpiar {folder}: {exc}")
            else:
                time.sleep(0.4)


def _which(cmd):
    """Devuelve la ruta completa de un ejecutable o None si no está."""
    try:
        import shutil as _sh
        return _sh.which(cmd)
    except Exception:
        return None


def _build_appimage_i386():
    """Build a 32-bit (i386) AppImage using Docker.

    GitHub Actions runners are 64-bit only, so we build inside an i386
    Docker container. The resulting 32-bit executable is then packaged
    as an AppImage using the host's appimagetool.
    """
    import shutil as _sh

    docker = _sh.which("docker")
    if not docker:
        print("  (aviso) docker no encontrado; no se puede construir i386")
        return None

    appimagetool = _which("appimagetool")
    if not appimagetool:
        print("  (aviso) appimagetool no encontrado; no se puede crear AppImage i386")
        return None

    dockerfile = os.path.join(ROOT, "INSTALL", "Dockerfile.i386")
    if not os.path.isfile(dockerfile):
        print("  (aviso) Dockerfile.i386 no encontrado; salteando i386")
        return None

    image_name = "kitsuikisuu-i386"
    appimage_name = f"KitsuKeisuu-Tux-i386-{VERSION}.AppImage"
    appimage_path = os.path.join(ROOT, appimage_name)

    if os.path.isfile(appimage_path):
        os.remove(appimage_path)

    print("  construyendo imagen Docker i386...")
    ret = subprocess.run(
        [docker, "buildx", "build", "--platform", "linux/i386",
         "-t", image_name, "-f", dockerfile, ROOT],
        cwd=ROOT,
    )
    if ret.returncode != 0:
        print("ERROR: falló la build de Docker i386.")
        sys.exit(ret.returncode)

    print("  extrayendo ejecutable i386 del contenedor...")
    # Create container, copy the exe out, remove container
    ret = subprocess.run(
        [docker, "create", image_name],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    if ret.returncode != 0:
        print("ERROR: falló docker create.")
        sys.exit(ret.returncode)
    container_id = ret.stdout.strip()

    try:
        ret = subprocess.run(
            [docker, "cp",
             f"{container_id}:/app/dist/{SPEC_EXE_NAME}",
             ROOT],
            cwd=ROOT,
        )
        if ret.returncode != 0:
            print("ERROR: falló docker cp del ejecutable.")
            sys.exit(ret.returncode)

        # Rename to versioned name
        built_exe = os.path.join(ROOT, SPEC_EXE_NAME)
        built_exe_i386 = os.path.join(ROOT, f"KitsuKeisuu-Tux-i386-{VERSION}")
        if os.path.isfile(built_exe):
            os.replace(built_exe, built_exe_i386)
        else:
            print(f"ERROR: no se encontró {SPEC_EXE_NAME} en el contenedor.")
            sys.exit(1)
    finally:
        subprocess.run([docker, "rm", container_id], cwd=ROOT,
                       capture_output=True)

    # Package as AppImage using host's appimagetool
    print("  empaquetando AppImage i386...")
    appdir = os.path.join(ROOT, "AppDir-i386")
    if os.path.isdir(appdir):
        _rmtree(appdir)

    bin_dir = os.path.join(appdir, "usr", "bin")
    desktop_dir = os.path.join(appdir, "usr", "share", "applications")
    icon_dir = os.path.join(appdir, "usr", "share", "icons", "hicolor", "256x256", "apps")
    os.makedirs(bin_dir, exist_ok=True)
    os.makedirs(desktop_dir, exist_ok=True)
    os.makedirs(icon_dir, exist_ok=True)

    dst_exe = os.path.join(bin_dir, f"KitsuKeisuu-Tux-i386-{VERSION}")
    shutil.copy2(os.path.join(ROOT, f"KitsuKeisuu-Tux-i386-{VERSION}"), dst_exe)
    os.chmod(dst_exe, 0o755)

    desktop_src = os.path.join(ROOT, "INSTALL", "KitsuKeisuu.desktop.txt")
    desktop_dst = os.path.join(desktop_dir, "FoxCapital.desktop")
    if os.path.isfile(desktop_src):
        shutil.copy2(desktop_src, desktop_dst)
    else:
        with open(desktop_dst, "w", encoding="utf-8") as f:
            f.write(
                "[Desktop Entry]\n"
                "Version=1.0\n"
                "Type=Application\n"
                "Name=KitsuKeisuu\n"
                "Comment=Calculadora de capital e interés\n"
                "Exec=KitsuKeisuu-Tux-i386-{VERSION}\n".format(VERSION=VERSION)
                + "Icon=fox\n"
                "Categories=Office;Finance;\n"
            )

    icon_src = os.path.join(ROOT, "ICON", "fox.ico")
    icon_dst = os.path.join(icon_dir, "fox.png")
    if os.path.isfile(icon_src):
        try:
            from PIL import Image
            img = Image.open(icon_src)
            img.save(icon_dst, "PNG")
        except ImportError:
            shutil.copy2(icon_src, icon_dst)
        except Exception:
            shutil.copy2(icon_src, icon_dst)

    apprun = os.path.join(appdir, "AppRun")
    with open(apprun, "w", encoding="utf-8") as f:
        f.write("#!/bin/bash\n"
                "HERE=\"$(dirname \"$(readlink -f \"$0\")\")\"\n"
                "export APPDIR=\"$HERE\"\n"
                "exec \"$HERE/usr/bin/KitsuKeisuu-Tux-i386-{VERSION}\" \"$@\"\n"
                .format(VERSION=VERSION))
    os.chmod(apprun, 0o755)

    cmd = [appimagetool, appdir, appimage_path]
    print("  corriendo appimagetool (i386)...")
    ret = subprocess.run(cmd, cwd=ROOT)
    if ret.returncode != 0:
        print("ERROR: falló appimagetool (i386).")
        sys.exit(ret.returncode)

    _rmtree(appdir)
    return appimage_path


def main():
    import argparse
    parser = argparse.ArgumentParser(
        description="Compila FoxCapital con PyInstaller.")
    parser.add_argument("--arch", choices=["native", "i386"], default="native",
                        help="Arquitectura de destino (default: native)")
    print("=" * 60)
    print(f"  KitsuKeisuu build ({'Windows' if IS_WIN else 'Linux'})")
    print("=" * 60)

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("ERROR: no se encontró PyInstaller. Instalá las dependencias:")
        print("  Windows:  python -m pip install -r requirements.txt")
        print("  Linux:    ./install.sh   (crea/usa .venv e instala)")
        sys.exit(1)

    # Limpieza previa para una build reproducible
    for folder in ("build", "dist"):
        _rmtree(os.path.join(ROOT, folder))
    _rmtree(DEBUG_DIR)
    root_exe = os.path.join(ROOT, OUT_NAME)
    if os.path.isfile(root_exe):
        print(f"  removiendo {OUT_NAME}")
        try:
            os.remove(root_exe)
        except OSError as exc:
            print(f"  (aviso) no se pudo remover {OUT_NAME}: {exc}")

    cmd = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", SPEC]
    print("  compilando con PyInstaller...")
    ret = subprocess.run(cmd, cwd=ROOT)
    if ret.returncode != 0:
        # Dejamos build/ y dist/ para poder depurar (warn-*.txt, xref).
        print("ERROR: falló la compilación. Se conservó build/ para depurar.")
        sys.exit(ret.returncode)

    # PyInstaller escribe dist/<SPEC_EXE_NAME>[.exe]
    built = os.path.join(ROOT, "dist", SPEC_EXE_NAME + (".exe" if IS_WIN else ""))
    if not os.path.isfile(built):
        print("ERROR: no se generó el ejecutable en dist/.")
        sys.exit(1)

    # 1) Mover el ejecutable a la raíz con nombre versionado
    print(f"  moviendo {OUT_NAME} a la raíz")
    try:
        os.replace(built, root_exe)
    except OSError as exc:
        print(f"ERROR: no se pudo mover el ejecutable: {exc}")
        sys.exit(1)

    # 2) Guardar los avisos de dependencias en debug/
    try:
        warn_src = os.path.join(ROOT, "build", SPEC_EXE_NAME,
                                f"warn-{SPEC_EXE_NAME}.txt")
        if os.path.isfile(warn_src):
            os.makedirs(DEBUG_DIR, exist_ok=True)
            shutil.copy2(warn_src,
                         os.path.join(DEBUG_DIR, f"warn-{SPEC_EXE_NAME}.txt"))
            print(f"  avisos de PyInstaller guardados en debug/"
                  f"warn-{SPEC_EXE_NAME}.txt")
        else:
            print(f"  (aviso) no se encontró warn-{SPEC_EXE_NAME}.txt de "
                  f"PyInstaller")
    except OSError as exc:
        print(f"  (aviso) no se pudo guardar el warn: {exc}")

    # 3) Borrar intermedios (build/ y dist/)
    _rmtree(os.path.join(ROOT, "build"))
    _rmtree(os.path.join(ROOT, "dist"))

    # 4) En Linux, empaquetar como AppImage
    if not IS_WIN:
        if args.arch == "i386":
            appimage_path = _build_appimage_i386()
            if appimage_path:
                print(f"  AppImage i386 creada: {os.path.basename(appimage_path)}")
        else:
            appimage_path = _build_appimage(root_exe)
            if appimage_path:
                print(f"  AppImage creada: {os.path.basename(appimage_path)}")

    print("-" * 60)
    print("  Build OK!")
    print(f"  Ejecutable: {root_exe}")
    if not IS_WIN:
        appimage_path = os.path.join(ROOT, f"KitsuKeisuu-Tux-{VERSION}.AppImage")
        if os.path.isfile(appimage_path):
            print(f"  AppImage:    {appimage_path}")
        appimage_i386_path = os.path.join(ROOT, f"KitsuKeisuu-Tux-i386-{VERSION}.AppImage")
        if os.path.isfile(appimage_i386_path):
            print(f"  AppImage i386: {appimage_i386_path}")
    print("-" * 60)


if __name__ == "__main__":
    main()