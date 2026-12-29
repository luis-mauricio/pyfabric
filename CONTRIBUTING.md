[Português](CONTRIBUTING.pt-BR.md)

# How to contribute

You can write in English or Portuguese. You do not need to know how to program to report an error or suggest something.

## Report an error

Open an [issue](https://github.com/luis-mauricio/pyfabric/issues/new) and write:

1. What you did, step by step, or the code you ran.
2. What you expected and what appeared. For a wrong value, say where the right one comes from: a calculation by hand, another program or a publication.
3. The version of pyfabric, shown in the title of the window, and your system (Windows, Mac or Linux).

A small data file that shows the problem helps a lot. Issues are public: do not send confidential data or coordinates.

Do you have Fabric8 working on Windows? The [list of checks](docs/windows_checks.en-US.md) shows what still needs to be compared.

## Suggest a method

Give the publication that describes it and, if possible, an example with a known result. Methods that are not in Fabric8 are added beside the existing ones and do not replace them.

## Change the code

1. Open an issue first, to agree on the change.
2. Install the project as in the [README](README.md).
3. Write the code, the names and the error messages in English. Change the documentation in both languages.
4. Add a test with a value that does not come from the code itself, such as an exact solution or a published example.
5. Run `python -m pytest`. All the tests should pass.
6. Open a pull request that explains what changed and why.

Contributions are published under the [MIT License](LICENSE) of the project.
