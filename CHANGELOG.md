[Português](CHANGELOG.pt-BR.md)

# Changes

## Next version

- The name is now written PyFabric. In the code, it is still `pyfabric`.
- Magnetic declination: correction of planes, lines, directions, faults and veins, when opening a file or in *Calculate > Magnetic declination*. In the code, `correct_declination`.

## 0.9.0 (2026-12-29)

First numbered version. It has the methods planned from Fabric8, in the code and in a window:

- Orientations, stereonets, rose diagrams, statistics, density contours and clusters
- Faults, folds and strain
- Structural maps, and measurements clicked on pictures
- Notebooks and documentation in English and Portuguese

**Known limits**

- The results were not yet compared with the original program running on Windows. The [list of checks](docs/windows_checks.en-US.md) is ready.
- The window was used with a real mouse only on a Mac. On Windows and Linux, it has only automatic tests.
- The method of the clusters (Clodat) has no independent source to check it yet.
