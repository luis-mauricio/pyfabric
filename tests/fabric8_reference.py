"""Original Fabric8 algorithms, used only to check pyfabric.

Line-by-line ports of procedures in Kalkulat.pas (Abc, Rotieren, Rechnen,
Algorithmus) and of the pitch code in Unit4.pas. They keep the behaviour of the
original, including the rounding of every result to whole degrees.

Copyright (c) 2017 arnewallbrecher, MIT License (see LICENSE).
"""

from math import atan, cos, pi, sin, sqrt

BO = pi / 180


def abc(th, ar, fr):
    te = th * BO
    if th in (90, 180, 270, 360):
        te -= 0.0001
    if th in (0, -90, -180, -270, -360):
        te += 0.0001
    if th <= 180:
        steps = [(cos(te), 1 - cos(te), sin(te))]
    else:
        steps = [(-1, 2, 0), (cos(te - pi), 1 - cos(te - pi), sin(te - pi))]
    return ar * BO, fr * BO, steps


def rotieren(steps, a, f, ad, fd):
    am, fm = a * BO, f * BO
    ta = fi = 0.0
    e1, e2, e3 = cos(ad) * cos(fd), sin(ad) * cos(fd), sin(fd)
    for n, (aa, b, c) in enumerate(steps):
        if n == 1:
            am, fm = ta, fi
        d = (
            (aa + b * e1 * e1, b * e1 * e2 - c * e3, b * e1 * e3 + c * e2),
            (b * e1 * e2 + c * e3, aa + b * e2 * e2, b * e2 * e3 - c * e1),
            (b * e1 * e3 - c * e2, b * e2 * e3 + c * e1, aa + b * e3 * e3),
        )
        x = (cos(am) * cos(fm), cos(fm) * sin(am), sin(fm))
        y = [sum(row[i] * x[i] for i in range(3)) for row in d]
        if y[2] <= 0:
            y = [-v for v in y]
        if y[0] != 0:
            ta = atan(y[1] / y[0])
        if y[0] <= 0:
            ta += pi
        if y[0] > 0 and y[1] < 0:
            ta += 2 * pi
        if y[0] == 0 and y[1] > 0:
            ta = pi / 2
        fi = pi / 2 if y[2] > 0.999 else atan(y[2] / sqrt(1 - y[2] * y[2]))
    roa = round(ta / BO)
    return (roa - 360 if roa > 360 else roa), round(fi / BO)


def rotation(azimuth, inclination, axis_trend, axis_plunge, angle):
    ad, fd, steps = abc(angle, axis_trend, axis_plunge)
    return rotieren(steps, azimuth, inclination, ad, fd)


def rechnen_element(fs, a1, f1, a2, f2):
    """fs: 1 intersection of planes, 4 plane from lines, 5 normal to two lines."""
    a1, f1, a2, f2 = a1 * BO, f1 * BO, a2 * BO, f2 * BO
    if fs == 1:
        a1, a2, f1, f2 = a1 + pi, a2 + pi, pi / 2 - f1, pi / 2 - f2
    s1, s2, s3, s4 = sin(a1), sin(a2), sin(f1), sin(f2)
    c1, c2, c3, c4 = cos(a1), cos(a2), cos(f1), cos(f2)
    px = s1 * c3 * s4 - s3 * s2 * c4
    py = s3 * c2 * c4 - c1 * c3 * s4
    pz = c1 * c3 * s2 * c4 - s1 * c3 * c2 * c4
    if pz < 0:
        px, py, pz = -px, -py, -pz
    p = sqrt(px * px + py * py + pz * pz) or 0.000001
    pp = pz / p
    ff = pi / 2 if pp >= 1 else atan(pp / sqrt(1 - pp * pp))
    aa = 0.0
    if px == 0:
        if py > 0:
            aa = pi / 2
        if py < 0:
            aa = 3 * pi / 2
    else:
        aa = atan(py / px)
    f, azw = round(ff / BO), round(aa / BO)
    if px < 0:
        azw += 180
    if px > 0 and py < 0:
        azw += 360
    if azw > 360:
        azw -= 360
    if fs == 4:
        azw, f = azw + 180, 90 - f
    if azw > 360:
        azw -= 360
    if azw < 0:
        azw += 360
    return abs(azw), abs(f)


def rechnen_angle(fs, a1, f1, a2, f2):
    """fs: 2 angle between planes, 3 between lines, 6 pitch (strike line and line)."""
    a1, f1, a2, f2 = a1 * BO, f1 * BO, a2 * BO, f2 * BO
    if fs == 2:
        a1, a2, f1, f2 = a1 + pi, a2 + pi, pi / 2 - f1, pi / 2 - f2
    x = sin(a1) * cos(f1) + sin(a2) * cos(f2)
    y = cos(a1) * cos(f1) + cos(a2) * cos(f2)
    z = sin(f1) + sin(f2)
    half = sqrt(x * x + y * y + z * z) / 2
    # The minimum avoids the square root of a negative number from rounding noise.
    theta = 0 if half == 0 else 2 * round(atan(sqrt(1 - min(half * half, 1)) / half) / BO)
    if fs != 6 and theta > 90:
        theta = 180 - theta
    return abs(theta)


def pitch(dip_direction, line_trend, line_plunge, clockwise):
    strike = (dip_direction - 90) % 360 if clockwise else (dip_direction + 90) % 360
    return rechnen_angle(6, strike, 0, line_trend, line_plunge)


def line_from_pitch(dip_direction, dip, angle, clockwise):
    start = (dip_direction - 90) % 360 if clockwise else (dip_direction + 90) % 360
    ad, fd, steps = abc(angle if clockwise else -angle, (dip_direction + 180) % 360, 90 - dip)
    return rotieren(steps, start, 0, ad, fd)


def mean_plane(planes, limit=1.14148):
    """Algorithmus with fabric type 2 (planes): direction of the mean plane."""
    sx = sy = sz = 0.0
    for i, (a, f) in enumerate(planes):
        a, f = a * BO + pi, pi / 2 - f * BO
        x, y, z = sin(a) * cos(f), cos(a) * cos(f), -sin(f)
        if i >= 1:
            w = sqrt(sx * sx + sy * sy + sz * sz)
            if sqrt((sx / w + x) ** 2 + (sy / w + y) ** 2 + (sz / w + z) ** 2) <= limit:
                x, y, z = -x, -y, -z
        sx, sy, sz = sx + x, sy + y, sz + z
    h = sqrt(sx * sx + sy * sy + sz * sz)
    return sx / h, sy / h, sz / h
