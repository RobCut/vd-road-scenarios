import roadprofile
from roadprofile.errors import RoadProfileError


def test_version():
    assert roadprofile.__version__ == "0.2.0.dev0"


def test_error_codes_are_unique():
    codes = [cls.code for cls in RoadProfileError.__subclasses__()]
    assert len(codes) == len(set(codes)) == 9