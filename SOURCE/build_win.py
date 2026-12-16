#!/usr/bin/env python3
"""
build_win.py — Compila KitsuKeisuu para Windows con PyInstaller.

Produce: KitsuKeisuuWin-{VERSION}.exe  (con icono ICON/fox.ico)

Uso:
    python build_win.py
"""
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
    _write_version_module,
)

# Nombre final del ejecutable en la raíz, con la versión embebida.
OUT_NAME = f"KitsuKeisuuWin-{VERSION}.exe"


def main():
    print("=" * 60)
    print("  KitsuKeisuu build (Windows)")
    print("=" * 60)

    # Generar SOURCE/_version.py desde VERSION
    _write_version_module()

    try:
        import PyInstaller  # noqa: F401
    except ImportError:
        print("ERROR: no se encontró PyInstaller. Instalá las dependencias:")
        print("  Windows:  python -m pip install -r requirements.txt")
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
    ret = subprocess.run(cmd, cwd=ROOT, check=False)
    if ret.returncode != 0:
        # Dejamos build/ y dist/ para poder depurar (warn-*.txt, xref).
        print("ERROR: falló la compilación. Se conservó build/ para depurar.")
        sys.exit(ret.returncode)

    # PyInstaller escribe dist/KitsuKeisuuWin.exe
    built = os.path.join(ROOT, "dist", SPEC_EXE_NAME + ".exe")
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

    print("-" * 60)
    print("  Build OK!")
    print(f"  Ejecutable: {root_exe}")
    print("-" * 60)


if __name__ == "__main__":
    main()
