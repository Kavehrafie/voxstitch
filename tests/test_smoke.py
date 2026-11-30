import voxstitch
from voxstitch import timeline


def test_package_import():
    assert voxstitch.__file__ is not None
    assert timeline.__file__ is not None
