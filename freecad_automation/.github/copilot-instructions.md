# Overview 

FreeCAD automation and 3D printing helper scripts (Python, macros, bash).

# FreeCAD installation

FreeCAD is installed via Flatpak (`org.freecad.FreeCAD`). To run the CLI:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD
```

Python scripts cannot be passed as positional arguments directly. Instead, use:

```bash
flatpak run --command=freecadcmd org.freecad.FreeCAD -c "__file__ = '/absolute/path/to/script.py'; exec(compile(open(__file__).read(), __file__, 'exec'))"
```

Set `__file__` when executing scripts so they can resolve their own directory.

# Project structure

- `generation/` — STL export scripts (see `generation-scripts` skill)
- `label/` — engraving/embossing macros (see `label-macro` skill)
- `.github/copilot-instructions.md` — this file
- `.github/skills/` — detailed skill docs

# Reference for Freecad API
https://wiki.freecad.org/FreeCAD_API