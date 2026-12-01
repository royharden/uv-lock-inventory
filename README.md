# uv lock inventory

A Python 3.11+ study that turns small, synthetic uv lockfiles into a sorted list
of package names and versions. The projection uses Python's standard library
and runs offline without dependency resolution, package installation, or build
backend execution.

~~~python
from inventory import OwnedFixtures

fixtures = OwnedFixtures()
path = fixtures.write("sample.lock", b'''version = 1
[[package]]
name = "Example_Package"
version = "1.0"
''')
print(fixtures.read(path))
# [{'name': 'example-package', 'version': '1.0'}]
~~~

The projection accepts UTF-8 TOML with integer lock version 1 and a package
list. It normalizes package names to lowercase with hyphen separators, trims
version strings, and sorts the pairs lexically. It reports malformed input,
unsupported versions, and duplicate normalized pairs with fixed error codes.
Other lockfile fields are ignored. The study covers this small projection of
the format. It leaves version syntax, dependencies, and sources unvalidated.

The reader accepts fixtures written by the same *OwnedFixtures* instance.
The fixture directory requires exclusive ownership. Tests leave their
synthetic fixture directories available for inspection.

## Run the checks

~~~powershell
python -m unittest -v test_inventory
python mutation_check.py
~~~

The mutation check succeeds when the duplicate-package regression detects
the deliberately disabled check.

## Fixture and upstream reference

The dependency-free project and its lockfile in *fixtures/generated/* record
lock version 1, revision 5, as emitted by uv 0.13.6 at commit
*329bf9448afd9f9088d14a4d57fbc61eb454f117*. The Python implementation is
independent, and running the inventory or test suite requires only Python.
[uv source reference](https://github.com/astral-sh/uv/commit/329bf9448afd9f9088d14a4d57fbc61eb454f117)
· [Pinned lockfile documentation](https://github.com/astral-sh/uv/blob/329bf9448afd9f9088d14a4d57fbc61eb454f117/docs/concepts/projects/layout.md#the-lockfile)
· [uv 0.13.6 release](https://github.com/astral-sh/uv/releases/tag/0.13.6)

uv is a separate upstream project used to generate the example fixture and
document its format. The uv source is available under its original MIT OR
Apache-2.0 terms. The Python study runs with the standard library.
