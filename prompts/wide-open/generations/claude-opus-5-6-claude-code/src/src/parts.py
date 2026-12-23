"""Uses another builder's folder from inside your Blender run, without file names getting in each other's way (several folders have a nodes.py or kit.py):

  import parts
  hands = parts.get("hands")                 # hands/api.py. parts.get("space", "scene") = space/scene.py
  h = hands.load("final"); hands.animate(h, 0, 90)

Every call runs with that folder's own files in place, late imports inside its functions included."""
import contextlib, importlib.util, os, sys

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_own = {}          # folder -> its modules by name
_got = {}


def _folder(m):
    f = getattr(m, "__file__", None)
    if not f or not isinstance(f, str) or not f.startswith(HERE + os.sep):
        return None
    d = f[len(HERE) + 1:].split(os.sep)[0]
    return None if d in ("src", "py", "tools") else d


@contextlib.contextmanager
def inside(name):
    before = {k: m for k, m in list(sys.modules.items()) if _folder(m)}; path = list(sys.path)
    for k in before:
        del sys.modules[k]
    sys.modules.update(_own.get(name, {}))
    sys.path[:] = [f"{HERE}/{name}", f"{HERE}/src"] + [p for p in path if not p.startswith(HERE + "/") and p != HERE] + [HERE]
    try:
        yield
    finally:
        _own[name] = {k: m for k, m in list(sys.modules.items()) if _folder(m)}
        for k in _own[name]:
            del sys.modules[k]
        sys.modules.update(before); sys.path[:] = path


class Part:
    def __init__(s, name, file):
        s._name = name; path = f"{HERE}/{name}/{file}.py"
        with inside(name):
            spec = importlib.util.spec_from_file_location(f"{name}_{file}", path); s._m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = s._m; spec.loader.exec_module(s._m)

    def __getattr__(s, k):
        v = getattr(s._m, k)
        if not callable(v) or isinstance(v, type):
            return v

        def call(*a, **b):
            with inside(s._name):
                return v(*a, **b)
        return call


def get(name, file="api"):
    if (name, file) not in _got:
        _got[name, file] = Part(name, file)
    return _got[name, file]
