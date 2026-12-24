"""Planes and lines.

Axes: x = north, y = east, z = down (right-handed). Angles in degrees.
Planes and lines have no polarity: they are always reported in the lower
hemisphere. Angles are never rounded in calculations, only when displayed.
"""

import numpy as np

# Horizontal lines may get a tiny upward component from floating-point noise.
_NOISE = 1e-12


def _check(name, values, maximum):
    bad = ~((values >= 0) & (values <= maximum))  # also catches NaN
    if bad.any():
        i = int(np.argmax(np.atleast_1d(bad)))
        where = f" (measurement {i + 1})" if values.ndim else ""
        value = np.atleast_1d(values)[i]
        raise ValueError(f"{name} must be between 0 and {maximum}, got {value:g}{where}")


def _to_vector(azimuth, inclination):
    a, i = np.radians(azimuth), np.radians(inclination)
    return np.stack([np.cos(a) * np.cos(i), np.sin(a) * np.cos(i), np.sin(i)], axis=-1)


def _to_angles(vector):
    v = np.asarray(vector, dtype=float)
    if v.shape[-1:] != (3,):
        raise ValueError("vectors must have 3 components (north, east, down)")
    length = np.linalg.norm(v, axis=-1, keepdims=True)
    if not np.all(np.isfinite(length) & (length > 0)):
        raise ValueError("vectors must be finite and different from zero")
    v = v / length
    v = np.where(v[..., 2:] < -_NOISE, -v, v)
    azimuth = np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360
    horizontal = np.hypot(v[..., 0], v[..., 1])
    inclination = np.degrees(np.arctan2(np.maximum(v[..., 2], 0), horizontal))
    return azimuth, inclination


def gon_to_degrees(angle):
    """Convert gon (400 in a full circle) to degrees."""
    return np.asarray(angle, dtype=float) * 0.9


class _Orientation:
    """One measurement (numbers) or many (sequences of the same length)."""

    _names = ("azimuth", "inclination")

    def __init__(self, azimuth, inclination):
        a, i = np.broadcast_arrays(
            np.asarray(azimuth, dtype=float), np.asarray(inclination, dtype=float)
        )
        if a.ndim > 1:
            raise ValueError("use a number or a one-dimensional sequence")
        _check(self._names[0], a, 360)
        _check(self._names[1], i, 90)
        self._azimuth, self._inclination = a % 360, i.copy()
        self._azimuth = np.asarray(self._azimuth)
        self._azimuth.flags.writeable = False
        self._inclination.flags.writeable = False

    @classmethod
    def from_gon(cls, azimuth, inclination):
        """Same as the class itself, with angles in gon (400 in a full circle)."""
        return cls(gon_to_degrees(azimuth), gon_to_degrees(inclination))

    def __len__(self):
        if self._azimuth.ndim == 0:
            raise TypeError("a single measurement has no length")
        return len(self._azimuth)

    def __getitem__(self, index):
        if self._azimuth.ndim == 0:
            raise TypeError("a single measurement cannot be indexed")
        return type(self)(self._azimuth[index], self._inclination[index])

    def __str__(self):
        if self._azimuth.ndim:
            return f"{len(self)} measurements"
        azimuth = round(float(self._azimuth), 1) % 360
        inclination = round(float(self._inclination), 1)
        a, i = (f"{x:.0f}" if x == int(x) else f"{x:.1f}" for x in (azimuth, inclination))
        return f"{a.zfill(5 if '.' in a else 3)}/{i.zfill(4 if '.' in i else 2)}"

    def __repr__(self):
        name = type(self).__name__
        if self._azimuth.ndim == 0:
            return f"{name} {self}"
        shown = ", ".join(str(self[i]) for i in range(min(len(self), 5)))
        more = ", ..." if len(self) > 5 else ""
        return f"{name} ({len(self)} measurements): {shown}{more}"


class Line(_Orientation):
    """Line given by trend and plunge, for example Line(210, 25)."""

    _names = ("trend", "plunge")

    def __init__(self, trend, plunge):
        super().__init__(trend, plunge)

    @property
    def trend(self):
        return self._azimuth

    @property
    def plunge(self):
        return self._inclination

    @property
    def vector(self):
        """Unit vector (north, east, down) along the line."""
        return _to_vector(self.trend, self.plunge)

    @classmethod
    def from_vector(cls, vector):
        return cls(*_to_angles(vector))

    @classmethod
    def from_universal_stage(cls, azimuth, tilt, kind="axis", stage="Leitz"):
        """Line from universal stage readings, converted as in Fabric8.

        kind: "axis" (such as quartz c-axes) or "pole" (such as poles to mica).
        stage: "Leitz" or "Zeiss". The tilt can be positive or negative.

        For axes, the tilt must be read with the axis laid down (equatorial
        position). The zero of the azimuth and the sign of the tilt depend on the
        stage and on the section: check them with a grain of known orientation.
        The refractive index is not corrected.
        """
        if kind not in ("axis", "pole"):
            raise ValueError(f'kind must be "axis" or "pole", got {kind!r}')
        if stage not in ("Leitz", "Zeiss"):
            raise ValueError(f'stage must be "Leitz" or "Zeiss", got {stage!r}')
        azimuth, tilt = np.asarray(azimuth, dtype=float), np.asarray(tilt, dtype=float)
        _check("azimuth", azimuth, 360)
        if kind == "axis":
            turn = np.where(tilt > 0, -90, 90)
        else:
            turn = np.where(tilt < 0, -180, 0)
        if stage == "Zeiss":
            turn = turn - 90
        return cls((turn - azimuth) % 360, np.abs(tilt))


class Plane(_Orientation):
    """Plane given by dip direction and dip, for example Plane(120, 30)."""

    _names = ("dip direction", "dip")

    def __init__(self, dip_direction, dip):
        super().__init__(dip_direction, dip)

    @classmethod
    def from_strike(cls, strike, dip):
        """Plane from strike and dip, right-hand rule: it dips to the right."""
        strike = np.asarray(strike, dtype=float)
        _check("strike", strike, 360)
        return cls((strike + 90) % 360, dip)

    @property
    def dip_direction(self):
        return self._azimuth

    @property
    def dip(self):
        return self._inclination

    @property
    def strike(self):
        """Strike by the right-hand rule."""
        return (self.dip_direction - 90) % 360

    @property
    def pole(self):
        """Line perpendicular to the plane."""
        return Line((self.dip_direction + 180) % 360, 90 - self.dip)

    @property
    def vector(self):
        """Unit vector (north, east, down) along the pole."""
        return self.pole.vector

    @classmethod
    def from_vector(cls, vector):
        """Plane perpendicular to the given vector."""
        azimuth, inclination = _to_angles(vector)
        return cls((azimuth + 180) % 360, 90 - inclination)
