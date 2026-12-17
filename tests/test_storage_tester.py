import importlib.metadata
from pathlib import Path

from errbot.utils import entry_point_plugins, find_roots

pytest_plugins = ["errbot.backends.test"]


class TestPackaging:
    def test_entry_point_registered(self):
        eps = importlib.metadata.entry_points(group="errbot.plugins")
        names = [ep.name for ep in eps]
        assert "storage_tester" in names

        ep = next(ep for ep in eps if ep.name == "storage_tester")
        plugin_cls = ep.load()
        assert plugin_cls.__name__ == "StorageTester"

    def test_entry_point_discovers_plug_file(self):
        paths = entry_point_plugins("errbot.plugins")
        plug_files = [Path(p) / "storage_tester.plug" for p in paths if (Path(p) / "storage_tester.plug").exists()]
        assert plug_files, "Expected storage_tester.plug to be discoverable via errbot.plugins entry point"

    def test_repo_root_discovers_plug_file(self):
        repo_root = Path(__file__).resolve().parent.parent
        roots = find_roots(str(repo_root))
        expected = str(repo_root / "src" / "storage_tester")
        assert expected in roots


class BrokenStore:
    """Minimal configurable storage backend used to verify error detection."""

    def __init__(self, *, get_override=None, remove_noop=False, missing_returns=None, extra_keys=None):
        self.data = {}
        self.get_override = get_override
        self.remove_noop = remove_noop
        self.missing_returns = missing_returns
        self.extra_keys = extra_keys

    def get(self, key):
        if key not in self.data:
            if self.missing_returns is not None:
                return self.missing_returns
            raise KeyError(key)
        if self.get_override is not None and key in self.get_override:
            return self.get_override[key]
        return self.data[key]

    def set(self, key, value):
        self.data[key] = value

    def remove(self, key):
        if self.remove_noop:
            return
        del self.data[key]

    def len(self):
        return len(self.data)

    def keys(self):
        if self.extra_keys is not None and "clazz" in self.data:
            return list(self.data.keys()) + self.extra_keys
        return self.data.keys()

    def close(self):
        pass


class TestStorageTesterCommands:
    def _plugin(self, testbot):
        return testbot.bot.plugin_manager.plugins["StorageTester"]

    def test_plugin_loads_and_shows_in_status(self, testbot):
        testbot.push_message("!status plugins")
        assert "StorageTester" in testbot.pop_message()

    def test_teststorage_command(self, testbot):
        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "OK"

        plugin = self._plugin(testbot)
        assert list(plugin.keys()) == ["clazz"]
        assert type(plugin["clazz"]).__name__ == "MyClass"

    def test_teststorage_cleans_preexisting_keys_and_is_repeatable(self, testbot):
        plugin = self._plugin(testbot)
        plugin["stale_a"] = 1
        plugin["stale_b"] = 2

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "OK"
        assert list(plugin.keys()) == ["clazz"]

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "OK"
        assert list(plugin.keys()) == ["clazz"]

    def test_teststorage_detects_non_empty_after_cleanup(self, testbot):
        plugin = self._plugin(testbot)
        broken = BrokenStore(remove_noop=True)
        broken.set("stuck", "value")
        plugin._store = broken

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "ERROR: it should be empty"

    def test_teststorage_detects_bad_set_value(self, testbot):
        plugin = self._plugin(testbot)
        plugin._store = BrokenStore(get_override={"foo": "wrong"})

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "ERROR: did not store foo"

    def test_teststorage_detects_bad_deserialized_class(self, testbot):
        plugin = self._plugin(testbot)
        plugin._store = BrokenStore(get_override={"clazz": "not-a-class"})

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "ERROR: Should be type MyClass"

    def test_teststorage_detects_missing_key_error(self, testbot):
        plugin = self._plugin(testbot)
        plugin._store = BrokenStore(missing_returns="unexpected")

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "ERROR: should have raised a KeyError"

    def test_teststorage_detects_inconsistent_keys(self, testbot):
        plugin = self._plugin(testbot)
        plugin._store = BrokenStore(extra_keys=["unexpected"])

        testbot.push_message("!teststorage")
        assert testbot.pop_message() == "ERROR: key sets inconsistent"
