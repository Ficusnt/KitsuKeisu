#!/usr/bin/env python3
"""
build_linux.py — Compila KitsuKeisuu para Linux con PyInstaller.

Produce:
  - KitsuKeisuu-Tux-{VERSION}.AppImage        (--arch native, default)
  - KitsuKeisuu-Tux-i386-{VERSION}.AppImage   (--arch i386, via Docker)

Uso:
    python build_linux.py [--arch native|i386|all]
"""

import argparse
import glob
import os
import shutil
import subprocess
import sys

from build_common import (
    DEBUG_DIR,
    ROOT,
    SPEC,
    SPEC_EXE_NAME,
    VERSION,
    _rmtree,
    _which,
    _write_version_module,
)

# Nombre final del ejecutable en la raíz, con la versión embebida.
OUT_NAME = f"KitsuKeisuu-Tux-{VERSION}"

# Arquitecturas soportadas
SUPPORTED_ARCHS = ["native", "i386"]


def _build_appimage(built_exe):
    """Empaqueta el ejecutable Linux en un AppImage.

    Estructura de AppDir:
        AppDir/
          usr/bin/{OUT_NAME}           (ejecutable)
          usr/share/applications/KitsuKeisuu.desktop
          usr/share/icons/hicolor/256x256/apps/fox.png
          AppRun                       (script lanzador)

    Luego ejecuta appimagetool para generar el .AppImage final.
    """
    import importlib
    importlib.import_module("requests")  # asegurar que requests esté disponible

    appdir = os.path.join(ROOT, "AppDir")
    if os.path.isdir(appdir):
        _rmtree(appdir)

    bin_dir = os.path.join(appdir, "usr", "bin")
    desktop_dir = os.path.join(appdir, "usr", "share", "applications")
    icon_dir = os.path.join(appdir, "usr", "share", "icons", "hicolor", "256x256", "apps")
    os.makedirs(bin_dir, exist_ok=True)
    os.makedirs(desktop_dir, exist_ok=True)
    os.makedirs(icon_dir, exist_ok=True)

    dst_exe = os.path.join(bin_dir, OUT_NAME)
    shutil.copy2(built_exe, dst_exe)
    os.chmod(dst_exe, 0o755)

    desktop_src = os.path.join(ROOT, "INSTALL", "KitsuKeisuu.desktop.txt")
    desktop_dst = os.path.join(desktop_dir, "KitsuKeisuu.desktop")
    if os.path.isfile(desktop_src):
        # Copiar el .desktop y fijar Exec al nombre real del ejecutable
        # (appimagetool exige que Exec coincida con el ejecutable en usr/bin)
        with open(desktop_src, encoding="utf-8") as f:
            desktop_content = f.read()
        desktop_content = desktop_content.replace("Exec=AppRun", f"Exec={OUT_NAME}")
        with open(desktop_dst, "w", encoding="utf-8") as f:
            f.write(desktop_content)
    else:
        # Crear un .desktop mínimo si no existe
        with open(desktop_dst, "w", encoding="utf-8") as f:
            f.write(
                "[Desktop Entry]\n"
                "Version=1.0\n"
                "Type=Application\n"
                "Name=KitsuKeisuu\n"
                "Comment=Calculadora de capital e interés\n"
                f"Exec={OUT_NAME}\n"
                "Icon=fox\n"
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
        except OSError as exc:
            print(f"  (aviso) no se pudo copiar el icono: {exc}")
            shutil.copy2(icon_src, icon_dst)
    # appimagetool (2023 build) looks for the icon directly in AppDir root.
    icon_root_dst = os.path.join(appdir, "fox.png")
    if os.path.isfile(icon_dst):
        shutil.copy2(icon_dst, icon_root_dst)

    apprun = os.path.join(appdir, "AppRun")
    with open(apprun, "w", encoding="utf-8") as f:
        f.write(
            "#!/bin/bash\n"
            "HERE=\"$(dirname \"$(readlink -f \"$0\")\")\"\n"
            "export APPDIR=\"$HERE\"\n"
            f"exec \"$HERE/usr/bin/{OUT_NAME}\" \"$@\"\n"
        )
    os.chmod(apprun, 0o755)

    appimagetool = _which("appimagetool")
    if not appimagetool:
        print("  (aviso) appimagetool no encontrado; no se puede crear AppImage")
        return None

    appimage_path = os.path.join(ROOT, f"{OUT_NAME}.AppImage")
    if os.path.isfile(appimage_path):
        os.remove(appimage_path)

    print("  corriendo appimagetool...")
    env = os.environ.copy()
    env["APPDIR"] = appdir
    # appimagetool (2023 build) looks for *.desktop directly in $APPDIR,
    # not in usr/share/applications/. Copy any *.desktop file there too.
    for desktop_file in glob.glob(os.path.join(desktop_dir, "*.desktop")):
        shutil.copy2(desktop_file, os.path.join(appdir, os.path.basename(desktop_file)))
    ret = subprocess.run([appimagetool, appdir, appimage_path], cwd=appdir, env=env, check=False)
    if ret.returncode != 0:
        print("ERROR: falló appimagetool.")
        sys.exit(ret.returncode)

    _rmtree(appdir)
    return appimage_path


def _build_appimage_i386():
    """Build a 32-bit (i386) AppImage using Docker.

    GitHub Actions runners are 64-bit only, so we build inside an i386
    Docker container. The resulting 32-bit executable is then packaged
    as an AppImage using the host's appimagetool.
    """
    docker = _which("docker")
    if not docker:
        print("  (aviso) docker no encontrado; no se puede construir i386")
        return None

    appimagetool = _which("appimagetool")
    if not appimagetool:
        print("  (aviso) appimagetool no encontrado; no se puede crear AppImage i386")
        return None

    dockerfile = os.path.join(ROOT, "INSTALL", "Dockerfile.i386")
    if not os.path.isfile(dockerfile):
        print("  (aviso) Dockerfile.i386 no encontrado; saltando i386")
        return None

    image_name = "kitsukeisuu-i386"
    appimage_name = f"KitsuKeisuu-Tux-i386-{VERSION}.AppImage"
    appimage_path = os.path.join(ROOT, appimage_name)

    if os.path.isfile(appimage_path):
        os.remove(appimage_path)

    print("  construyendo imagen Docker i386...")
    ret = subprocess.run(
        [docker, "buildx", "build", "--platform", "linux/i386", "-t", image_name, "-f", dockerfile, ROOT],
        cwd=ROOT,
        check=False,
    )
    if ret.returncode != 0:
        print("ERROR: falló la build de Docker i386 (DNS bloqueado en contenedor GitHub Actions).")
        return None

    print("  extrayendo ejecutable i386 del contenedor...")
    ret = subprocess.run(
        [docker, "create", image_name],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    if ret.returncode != 0:
        print("ERROR: falló docker create.")
        sys.exit(ret.returncode)
    container_id = ret.stdout.strip()

    try:
        ret = subprocess.run(
            [docker, "cp", f"{container_id}:/app/dist/{SPEC_EXE_NAME}", ROOT],
            cwd=ROOT,
            check=False,
        )
        if ret.returncode != 0:
            print("ERROR: falló docker cp del ejecutable.")
            sys.exit(ret.returncode)
        built_exe = os.path.join(ROOT, SPEC_EXE_NAME)
        built_exe_i386 = os.path.join(ROOT, f"KitsuKeisuu-Tux-i386-{VERSION}")
        if os.path.isfile(built_exe):
            os.replace(built_exe, built_exe_i386)
        else:
            print(f"ERROR: no se encontró {SPEC_EXE_NAME} en el contenedor.")
            sys.exit(1)
    finally:
        subprocess.run([docker, "rm", container_id], cwd=ROOT, capture_output=True, check=False)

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
    desktop_dst = os.path.join(desktop_dir, "KitsuKeisuu.desktop")
    if os.path.isfile(desktop_src):
        # Copiar el .desktop y fijar Exec al nombre real del ejecutable
        # (appimagetool exige que Exec coincida con el ejecutable en usr/bin)
        with open(desktop_src, encoding="utf-8") as f:
            desktop_content = f.read()
        desktop_content = desktop_content.replace("Exec=AppRun", f"Exec=KitsuKeisuu-Tux-i386-{VERSION}")
        with open(desktop_dst, "w", encoding="utf-8") as f:
            f.write(desktop_content)
    else:
        # Crear un .desktop mínimo si no existe
        with open(desktop_dst, "w", encoding="utf-8") as f:
            f.write(
                "[Desktop Entry]\n"
                "Version=1.0\n"
                "Type=Application\n"
                "Name=KitsuKeisuu\n"
                "Comment=Calculadora de capital e interés\n"
                f"Exec=KitsuKeisuu-Tux-i386-{VERSION}\n"
                "Icon=fox\n"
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
        except OSError as exc:
            print(f"  (aviso) no se pudo copiar el icono: {exc}")
            shutil.copy2(icon_src, icon_dst)
    # appimagetool (2023 build) looks for the icon directly in AppDir root.
    icon_root_dst = os.path.join(appdir, "fox.png")
    if os.path.isfile(icon_dst):
        shutil.copy2(icon_dst, icon_root_dst)

    apprun = os.path.join(appdir, "AppRun")
    with open(apprun, "w", encoding="utf-8") as f:
        f.write(
            "#!/bin/bash\n"
            "HERE=\"$(dirname \"$(readlink -f \"$0\")\")\"\n"
            "export APPDIR=\"$HERE\"\n"
            f"exec \"$HERE/usr/bin/KitsuKeisuu-Tux-i386-{VERSION}\" \"$@\"\n"
        )
    os.chmod(apprun, 0o755)

    print("  corriendo appimagetool (i386)...")
    env = os.environ.copy()
    env["APPDIR"] = appdir
    # appimagetool (2023 build) looks for *.desktop directly in $APPDIR,
    # not in usr/share/applications/. Copy any *.desktop file there too.
    for desktop_file in glob.glob(os.path.join(desktop_dir, "*.desktop")):
        shutil.copy2(desktop_file, os.path.join(appdir, os.path.basename(desktop_file)))
    ret = subprocess.run([appimagetool, appdir, appimage_path], cwd=appdir, env=env, check=False)
    if ret.returncode != 0:
        print("ERROR: falló appimagetool (i386).")
        sys.exit(ret.returncode)

    _rmtree(appdir)
    return appimage_path


# ===========================================================================
# MAIN
# ===========================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Compila KitsuKeisuu con PyInstaller."
    )
    parser.add_argument(
        "--arch", choices=["native", "i386", "all"], default="native",
        help="Arquitectura de destino (default: native)"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  KitsuKeisuu build (Linux)")
    print("=" * 60)

    # Generar SOURCE/_version.py desde VERSION
    _write_version_module()

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("ERROR: no se encontró PyInstaller. Instalá las dependencias:")
        print("  Linux:    ./install.sh   (crea/usa .venv e instala)")
        sys.exit(1)

    # Determinar qué arquitecturas construir
    if args.arch == "all":
        arches = ["native", "i386"]
    else:
        arches = [args.arch]

    for arch in arches:
        print(f"\n{'=' * 60}")
        print(f"  KitsuKeisuu build (Linux {arch})")
        print(f"{'=' * 60}")

        if arch == "i386":
            _build_appimage_i386()
        else:
            # Native build
            print("  compilando con PyInstaller...")
            ret = subprocess.run(
                [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", SPEC],
                cwd=ROOT,
                check=False,
            )
            if ret.returncode != 0:
                # Dejamos build/ y dist/ para poder depurar (warn-*.txt, xref).
                print("ERROR: falló la compilación. Se conservó build/ para depurar.")
                sys.exit(ret.returncode)

            # PyInstaller escribe dist/KitsuKeisuuWin (sin .exe en Linux)
            built = os.path.join(ROOT, "dist", SPEC_EXE_NAME)
            if not os.path.isfile(built):
                print("ERROR: no se generó el ejecutable en dist/.")
                sys.exit(1)

            # 1) Mover el ejecutable a la raíz con nombre versionado
            root_exe = os.path.join(ROOT, OUT_NAME)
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
                                 os.path.join(DEBUG_DIR,
                                              f"warn-{SPEC_EXE_NAME}.txt"))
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
            print("  empaquetando AppImage...")
            _build_appimage(root_exe)


if __name__ == "__main__":
    main()