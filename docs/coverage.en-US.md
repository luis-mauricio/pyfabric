[Português](coverage.pt-BR.md)

# What was read and migrated from Fabric8

The [complete list](coverage.csv) has the 175 source files of Fabric8 and shows what happened to each routine. It exists so that nothing is left behind without being noticed.

- In the calculation files, there is one row for each routine.
- In the screens, there is one row for each routine with calculations, and one that sums up the others.
- Libraries, menus and settings have one row for the whole file.

| Status | Rows | Meaning |
|---|---|---|
| `migrated` | 178 | The calculation or plot is in pyfabric |
| `other method` | 55 | pyfabric gets the same result in another way, such as NumPy or Matplotlib |
| `later` | 16 | Planned; the column `sprint` shows when |
| `out of scope` | 57 | Printing, reports in RTF, HPGL and DXF, and file formats of Fabric8 |
| `not used` | 66 | Fabric8 itself does not use it |
| `no calculation` | 171 | Menus, colours, texts, files and libraries |

**Column `read`:** `yes`, `partly` or `no`. It was measured by comparing the source code with what was displayed during the migration, and not from memory. All migrated routines were read in full.

**Limits**

- The routines of the screens were separated by a program, which looks for mathematical functions and calls to the calculation routines. A simple calculation, only with additions and multiplications, may be in the row "other routines", which was not read in full. In Sprint 9, a second search looked for simple calculations in these rows, and the ones found were read. Two of them change data (errors 88 and 89).
- Reading a routine does not guarantee that all of its errors were found.
