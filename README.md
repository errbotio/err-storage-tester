err-storage-tester
==================

*This is a plugin for [errbot](https://errbot.io/)
to test whether the configured storage backend works properly.*


Installation
------------

### Using Errbot's `!repos install`

Execute `!repos install errbotio/err-storage-tester`.

### Using `pip` (entry point package)

```bash
pip install git+https://github.com/errbotio/err-storage-tester.git
```

Errbot will automatically discover the plugin via the `errbot.plugins` entry point.


Usage
-----

Execute `!help StorageTester` to get an overview of available commands.

### Examples

```text
!teststorage
```

Returns `OK` if all storage operations (cleanup, set, length, delete, object serialization/deserialization, missing-key `KeyError`, and key listing) succeed, or an `ERROR: ...` message describing the failure.


Testing & Development
---------------------

Requires Python 3.12 or newer.

1. Create a virtual environment and install the plugin with development dependencies:

   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install ".[dev]"
   ```

2. Run the test suite:

   ```bash
   pytest -v
   ```

3. Run linting, import sorting, and formatting checks (or install the git pre-commit hook):

   ```bash
   ruff check .
   ruff format --check .
   ```

   To run checks automatically before every commit:

   ```bash
   pre-commit install
   pre-commit run --all-files
   ```
