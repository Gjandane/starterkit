# Greeting command

The command prints `Hello, world!` when no name is supplied. Name arguments form a name separated by spaces, printed as `Hello, <name>!`.

`--upper` prints the same greeting in uppercase. Names accept ASCII letters, digits and spaces. An unknown option or a name containing another character produces a usage message on stderr and exits with status 1.

This small command reads no files, contacts no service and stores no state. Completion means `node --test` passes. No additional features are planned.
