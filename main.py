#!/usr/bin/env python3
"""Night Shift Operator - retro-futuristic mission patch.

The artwork was rendered ahead of time and ships beside this script
as entry.png (1024x1024).  At grading time this program only needs
the Python standard library: it copies that finished image into the
output directory named by MAKEFUN_OUTPUT_DIR, falling back to
/output when the variable is not set.
"""

import os
import shutil


def source_path():
    """Return the path of the bundled artwork next to this script."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, "entry.png")


def output_dir():
    """Return the destination directory, honouring the environment."""
    chosen = os.environ.get("MAKEFUN_OUTPUT_DIR", "").strip()
    return chosen if chosen else "/output"


def main():
    src = source_path()
    if not os.path.isfile(src):
        raise SystemExit("bundled entry.png not found beside main.py")
    dest_dir = output_dir()
    os.makedirs(dest_dir, exist_ok=True)
    dest = os.path.join(dest_dir, "entry.png")
    # Avoid copying a file onto itself if the output dir is the repo.
    if os.path.abspath(src) != os.path.abspath(dest):
        shutil.copyfile(src, dest)
    print("wrote", dest, os.path.getsize(dest), "bytes")


if __name__ == "__main__":
    main()
