"""Custom exceptions for roadprofile."""


class RoadProfileError(Exception):
    """Base class; `code` mirrors the MATLAB error identifier."""

    code = "roadprofile:unknown"


class InvalidLengthError(RoadProfileError):
    code = "roadprofile:invalidLength"


class InvalidParameterError(RoadProfileError):
    code = "roadprofile:invalidParameter"


class InvalidClassError(RoadProfileError):
    code = "roadprofile:invalidClass"


class EmptyBandError(RoadProfileError):
    code = "roadprofile:emptyBand"


class InvalidFrequencyError(RoadProfileError):
    code = "roadprofile:invalidFrequency"


class InvalidWidthError(RoadProfileError):
    code = "roadprofile:invalidWidth"


class InvalidPositionError(RoadProfileError):
    code = "roadprofile:invalidPosition"


class InvalidSegmentError(RoadProfileError):
    code = "roadprofile:invalidSegment"


class UnknownPatternError(RoadProfileError):
    code = "roadprofile:unknownPattern"