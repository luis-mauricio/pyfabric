"""Original Fabric8 algorithms, used only to check pyfabric.

Line-by-line ports of procedures in Kalkulat.pas (Abc, Rotieren, Rechnen,
Algorithmus), of the pitch code in Unit4.pas, of the drawing code in Plotten.pas
and NetzProj.pas, of the statistics, rose, density and fault code, of the strike
conversions in the screens, and of Clodat (CloUnit1 to Clounit4). Calculations keep
the behaviour of the original, including the rounding to whole degrees.

Copyright (c) 2017 arnewallbrecher, MIT License (see LICENSE).
"""

import math
from math import acos, atan, cos, log, pi, sin, sqrt, tan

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


# Plotting: Koordinaten, Rotation, Grosskreis and Kleinkreis (Plotten.pas),
# Drehen (NetzProj.pas). Positions are kept in units of the radius (x to the
# right, y up) instead of whole pixels.


def koordinaten(aa, ff, projection="equal_area", hemisphere="lower"):
    if projection == "equal_area":
        rr = sqrt(max(1 - cos(pi / 2 - ff), 0))
    elif projection == "equal_angle":
        rr = tan((pi / 2 - ff) / 2)
    elif projection == "orthographic":
        rr = cos(ff)
    else:
        rr = (pi - 2 * ff) / pi
    side = 1 if hemisphere == "lower" else -1
    return sin(aa) * rr * side, cos(aa) * rr * side


def curve(az, f, da, df, end, step):
    """Rotation (Plotten.pas): directions (azimuth, inclination) along a circle."""
    x = (cos(az) * cos(f), sin(az) * cos(f), sin(f))
    e1, e2, e3 = cos(da) * cos(df), sin(da) * cos(df), sin(df)
    points = []
    for j in range(0, end + step, step):
        a, b, c = cos(j * BO), 1 - cos(j * BO), sin(j * BO)
        d = (
            (a + b * e1 * e1, b * e1 * e2 - c * e3, b * e1 * e3 + c * e2),
            (b * e1 * e2 + c * e3, a + b * e2 * e2, b * e2 * e3 - c * e1),
            (b * e1 * e3 - c * e2, b * e2 * e3 + c * e1, a + b * e3 * e3),
        )
        y = [sum(row[i] * x[i] for i in range(3)) for row in d]
        ta = 0.0
        if y[0] == 0:
            ta = pi / 2 * (3 if y[1] < 0 else 1)
        if y[2] < 0:
            y = [-v for v in y]
        if y[0] != 0:
            ta = atan(y[1] / y[0])
        if y[0] <= 0:
            ta += pi
        fi = 0 if y[2] > 0.99999 else pi / 2 - atan(y[2] / sqrt(1 - y[2] * y[2]))
        points.append((ta, abs(pi / 2 - fi)))
    return points


def grosskreis(dip_direction, dip):
    """Great circle, with the call of Unit85.pas."""
    aa, ff = dip_direction * BO + pi, pi / 2 - dip * BO
    return curve(aa + pi / 2, 0, aa, ff, 180, 5)


def kleinkreis(trend, plunge, angle):
    a, ff = trend * BO, plunge * BO
    da, f = a, ff + angle * BO
    if f > pi / 2:
        f, a = pi - f, a + pi
    return curve(a, f, da, ff, 360, 1)


def net_point(rp, rd, tilt, hemisphere="lower"):
    """Net (Unit37.pas:844, NetzProj.pas): direction at rp degrees from the axis.

    rd is the angle of the great circle. Returns x to the right, y up and depth
    of the unit vector, before the projection.
    """
    tilt = abs(tilt) if hemisphere == "lower" else -tilt
    if tilt < 0:
        tilt += 180
    rp, rd, rot = rp * BO, rd * BO, -tilt * BO
    x, y, z = cos(rp), -sin(rp) * cos(rd), -sin(rp) * sin(rd)
    x, z = x * cos(rot) - z * sin(rot), x * sin(rot) + z * cos(rot)
    if z > 0:
        x, y, z = -x, -y, -z
    return -y, x, -z


# Strike, dip and N/S (Brunton compass).


def plane_from_strike(strike, side):
    """Typed data (Unit4.pas:1131, Unit7.pas:636, Unit10.pas:428)."""
    if strike > 180:
        strike -= 180
    return (strike - 90) % 360 if side == "N" else strike + 90


def plane_from_strike_excel(strike, side):
    """Excel data (Unit64.pas:667)."""
    if side == "N":
        return (strike - 90) % 360 if strike <= 180 else (strike + 90) % 360
    return strike + 90 if strike <= 180 else strike - 90


def plane_from_strike_file(strike, side):
    """Conversion of a file (Unit5.pas:664)."""
    azimuth = strike - 90 if side == "N" else strike + 90
    return azimuth + 360 if azimuth < 0 else azimuth - 360 if azimuth > 360 else azimuth


def strike_from_plane_file(dip_direction):
    """Conversion of a file (Unit5.pas:638)."""
    return (dip_direction + 90) % 180, "S" if 90 < dip_direction < 270 else "N"


def line_from_strike(strike, side):
    """Typed data (Unit10.pas:428)."""
    if side == "N":
        if strike > 180:
            strike -= 180
        return strike + 180 if strike > 90 else strike
    if strike < 90:
        return strike + 180
    return strike - 180 if strike > 270 else strike


# Statistics (Kalkulat.pas, Einausga.pas), rose (Rose.pas) and density (Iso.pas,
# Plotten.pas).


def algorithmus(data, planes, confidence=99, limit=1.14148):
    """Kalkulat.pas:318: azimuth, inclination, Rp, k, cone and aperture."""
    n = len(data)
    sx = sy = sz = zq = 0.0
    for i, (a, f) in enumerate(data):
        a, f = a * BO, f * BO
        if planes:
            a, f = a + pi, pi / 2 - f
        x, y, z = sin(a) * cos(f), cos(a) * cos(f), -sin(f)
        if i >= 1:
            w = sqrt(sx * sx + sy * sy + sz * sz)
            zq = sz / w
            if sqrt((sx / w + x) ** 2 + (sy / w + y) ** 2 + (zq + z) ** 2) <= limit:
                x, y, z = -x, -y, -z
        sx, sy, sz = sx + x, sy + y, sz + z
    h = sqrt(sx * sx + sy * sy + sz * sz)
    xh, yh, zh = sx / h, sy / h, sz / h
    rp = abs((2 * h - n) * 100 / n)
    k = abs((n - 1) / (n - h))
    sf = sqrt(2 * (1 - 1 / n) / k)
    ab = atan(sf / sqrt(1 - sf * sf)) / BO if sf < 1 else 90
    ct = 1 - (n - h) / h * ((100 / (100 - confidence)) ** (1 / (n - 1)) - 1)
    gr = atan(sqrt(1 - ct * ct) / ct) / BO if abs(ct) <= 1 else 0
    if k < 4:
        gr = ab = 0
    if zq > 0:
        xh, yh, zh = -xh, -yh, -zh
    la = round((pi / 2 if yh == 0 else atan(xh / yh)) / BO)
    if abs(zh) > 0.99:
        la = 0
    if la < 0:
        la += 180
    if xh < 0:
        la += 180
    zh = abs(zh)
    lp = 90 if zh == 1 else round(atan(zh / sqrt(1 - zh * zh)) / BO)
    if planes:
        la, lp = la + 180, 90 - lp
    return la % 360, lp, rp, k, gr, ab


def eigenwerte(data, planes):
    """Kalkulat.pas:135: eigenvalues, axes (rounded), cylindricity and aperture.

    The Jacobi iterations of the original, on rows and columns from 0 to 2.
    """
    q = [[0.0] * 3 for _ in range(3)]
    for a, f in data:
        a, f = a * BO, f * BO
        if planes:
            a, f = a + pi, pi / 2 - f
        v = sin(a) * cos(f), cos(a) * cos(f), -sin(f)
        for i in range(3):
            for j in range(3):
                q[i][j] += v[i] * v[j]
    turns = []
    while True:
        big, i, j = max((abs(q[k][m]), k, m) for k in range(2) for m in range(k + 1, 3))
        if big <= 0.00001:
            break
        am, u = -q[i][j], 0.5 * (q[i][i] - q[j][j])
        om = am / sqrt(am * am + u * u)
        om = -om if u < 0 else om
        sn = om / sqrt(2 * (1 + sqrt(1 - om * om)))
        cx = sqrt(1 - sn * sn)
        turns.append((i, j, sn, cx))
        for k in range(3):
            q[i][k], q[j][k] = cx * q[i][k] - sn * q[j][k], sn * q[i][k] + cx * q[j][k]
        for k in range(3):
            q[k][i], q[k][j] = cx * q[k][i] - sn * q[k][j], sn * q[k][i] + cx * q[k][j]
    values = [q[i][i] / len(data) for i in range(3)]
    axes = [[float(i == j) for j in range(3)] for i in range(3)]
    for i, j, sn, cx in turns:
        for k in range(3):
            axes[i][k], axes[j][k] = (
                cx * axes[i][k] - sn * axes[j][k], sn * axes[i][k] + cx * axes[j][k]
            )
    order = sorted(range(3), key=lambda i: values[i])
    v = [max(values[i], 0.00001) for i in order]
    g3 = atan(log(v[1] / v[0]) / (log(v[2] / v[1]) or 0.000001)) / BO
    wv = sqrt(2 * v[1])
    aperture = round(2 * atan(wv / sqrt(1 - wv * wv)) / BO) if wv < 1 else 0
    # Directions as (north, east, down); the original then rounds the angles.
    return v, [(axes[i][1], axes[i][0], -axes[i][2]) for i in order], round(g3 / 0.9), aperture


def ausgabe6(azimuths, lengths=None):
    """Einausga.pas:348: mean, normalized sum, Rp, skewness and kurtosis."""
    sx = sy = xs = ys = total = 0.0
    for i, azimuth in enumerate(azimuths):
        factor = 1 if lengths is None else lengths[i]
        a = azimuth * BO
        x, y, xx, yy = factor * cos(a), factor * sin(a), cos(2 * a), sin(2 * a)
        if lengths is None and i > 0:
            w = sqrt(sx * sx + sy * sy)
            if sqrt((sx / w + x) ** 2 + (sy / w + y) ** 2) <= 1.4142:
                x, y, xx, yy = -x, -y, -xx, -yy
        sx, sy, xs, ys, total = sx + x, sy + y, xs + xx, ys + yy, total + factor
    rn, r2 = sqrt(sx * sx + sy * sy) / total, sqrt(xs * xs + ys * ys) / total
    rp = 100 * (pi * rn / 2 - 1) / (pi / 2 - 1) if lengths is None else 100 * rn
    vm, m2 = atan(sy / sx), atan(ys / xs)
    if vm < 0:
        vm += pi
    g1 = r2 * sin(m2 - 2 * vm) / (1 - rn) ** 1.5
    if m2 < 0:
        m2 += pi
    if ys < 0:
        m2 += pi
    if sy < 0:
        vm += pi
    g2 = (r2 * cos(m2 - 2 * vm) - rn**4) / (1 - rn) ** 2
    return vm / BO, rn, rp, g1, g2


def klassen(azimuths, interval, polar, increment=None):
    """Rose.pas:82: {centre: count}. With increment, the floating sectors."""
    rr = 180 if polar else 0
    step = increment or interval
    if not polar:
        azimuths = [a - 180 if a > 179 else a for a in azimuths]
    n = [0] * 1000
    for j in range(0, 180 + rr, step):
        n[j] = sum(j <= a < j + step for a in azimuths)
    half = interval // 2
    if increment is None:
        return {j + half: n[j] for j in range(0, 180 + rr, step)}
    if not polar:
        for x in range(0, interval + 1, step):
            n[x + 180] = n[x]
    return {
        i: sum(n[j] for j in range(i - half, i + half + 1, step))
        for i in range(half, 180 + rr + half + 1, step)
    }


def countp(data, cell):
    """Iso.pas:35: {(azimuth, inclination): count} on the nodes of its grid."""
    counts = {}

    def outside(lp, le, ip, ie):
        cosine = sin(ie * BO) * sin(ip * BO)
        cosine += cos(ip * BO) * cos(ie * BO) * cos((lp - le) * BO)
        return -abs(cosine) + (100 - cell) / 100 >= 0

    def brkr(ip, ie, lpp, j, le):
        def add(lp):
            counts[lp, ip] = counts.get((lp, ip), 0) + 1

        lp, found = lpp, False
        while True:
            if outside(lp, le, ip, ie):
                lp = lpp
                while True:
                    lp = (lp + j) % 360 if lp + j >= 360 else lp + j
                    if outside(lp, le, ip, ie):
                        return found
                    add(lp)
                    found = True
            add(lp)
            found = True
            lp = (lp or 360) - j
            if lp == lpp:
                return found

    js1, js2 = [0] * 9, [0] * 9
    for le, ie in data:
        if ie > 84:
            j, js1[8], js2[8] = 24, 84, 90
        elif ie > 72:
            j, js1[4], js2[4] = 12, 72, 84
        elif ie > 48:
            j, js1[2], js2[2] = 6, 48, 72
        else:
            j, js1[1], js2[1] = 3, 0, 48
        first = lpp = le // j * j % 360
        ip = start = ie // 3 * 3
        jj = j
        while True:
            brkr(ip, ie, lpp, j, le)
            if ip == 0:
                break
            if ip == js1[j // 3]:
                j //= 2
            ip -= 3
        lpp, j = (180 + lpp) % 360, j or 1
        while True:
            if ip == js2[j // 3]:
                j *= 2
                lpp = lpp // j * j
            found = brkr(ip, ie, lpp, j, le)
            if ip >= 90:
                break
            ip += 3
            if not found:
                break
        if ip >= 90 and found:
            continue
        lpp, ip, j = first, start, jj
        while ip < 90:
            if ip == js2[j // 3]:
                j *= 2
                lpp = lpp // j * j
            ip += 3
            if not brkr(ip, ie, lpp, j, le):
                break
    return counts


def isol(data, cell):
    """Isolinie1.pas:58: maximum count and its position, 3 degrees too high."""
    counts = countp(data, cell)
    best = 0, None, None
    for i in range(1, 121):
        for j in range(1, 31):
            count = counts.get(((i - 1) * 3, (j - 1) * 3), 0)
            if count >= best[0]:
                best = count, i * 3, j * 3
    return best


def cospowi(data, smoothing, radius=60):
    """Plotten.pas:1153: {(x, y): density / mean density}, x to the right, y up."""
    vectors = [(cos(a * BO) * cos(f * BO), sin(a * BO) * cos(f * BO), sin(f * BO))
               for a, f in data]
    result = {}
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            if x * x + y * y <= (radius - 2) ** 2:
                rho = sqrt(x * x + y * y) or 0.000001
                phi = pi / 2 - acos(1 - (rho / radius) ** 2)
                v = y / rho * cos(phi), x / rho * cos(phi), sin(phi)
                total = 0.0
                for d in vectors:
                    tau = v[0] * d[0] + v[1] * d[1] + v[2] * d[2]
                    for _ in range(11 - smoothing):
                        tau *= tau
                    total += tau
                result[x / radius, y / radius] = total
    mean = sum(result.values()) / len(result)
    return {point: value / mean for point, value in result.items()}


# Conversions of typed data.


def neugrad(azimuth, inclination):
    """Standard.pas:77: gon to whole degrees."""
    return round(azimuth - azimuth / 10), round(inclination - inclination / 10)


def utisch(azimuth, tilt, kind, stage):
    """Einausga.pas:42: universal stage; kind "axis" is type 3, "pole" is type 4."""
    a = 360 - azimuth
    if kind == "axis":
        a = a + 90 if tilt <= 0 else a - 90
    elif tilt < 0:
        a -= 180
    if stage == "Zeiss":
        a -= 90
    if a < 0:
        a += 360
    return a % 360, abs(tilt)


def line_from_strike_excel(strike, side):
    """Unit64.pas:678 and 692."""
    if strike >= 180:
        strike -= 180
    if side == "N":
        return strike if strike < 90 else strike + 180
    return strike + 180 if strike < 90 else strike


def clodat(data, planes, multiple=2.0, confidence=99, drop=True, rounded=True, reindex=True, reset=False):
    """CloUnit1.pas to Clounit4.pas: clusters, statistics of the groups and pools.

    Four switches turn errors of the original off:
    drop=False uses all the data (Clounit3.pas:66); rounded=False links the data
    without rounding their distances (Clounit2.pas:43); reindex=False pools the right
    groups (Clounit4.pas:154); reset=True restarts the count of data in each pool
    (Clounit4.pas:135).
    Returns the clusters, the groups and the pools.
    """
    n = len(data)
    x = [(0.0, 0.0, 0.0)]  # the original counts from 1
    for a, f in data:
        a, f = a * BO, f * BO
        if planes:
            a, f = a + pi, pi / 2 - f
        x.append((sin(a) * cos(f), cos(a) * cos(f), -sin(f)))

    def vecsum(p, q):
        r = sqrt(sum((c + d) ** 2 for c, d in zip(p, q)))
        return sqrt(4 - r * r) if r < sqrt(2) else r

    def param(members, count):
        total, used = [0.0] * 3, []
        for i, m in enumerate(members[:count], 1):
            v = x[m]
            if drop and not sum(v) < 1.01:
                continue
            if i >= 2:
                w = sqrt(sum(c * c for c in total)) or 0.000001
                if sqrt(sum((c / w + d) ** 2 for c, d in zip(total, v))) < sqrt(2):
                    v = tuple(-c for c in v)
            total = [c + d for c, d in zip(total, v)]
            used.append(m)
        rr = sqrt(sum(c * c for c in total)) or 0.001
        k = (count - 1) / ((count - rr) or 0.01)
        ac = 1 - (count - rr) / rr * ((100 / (100 - confidence)) ** (1 / (count - 1)) - 1)
        ac = max(-1, min(1, ac)) or 0.0001
        group = dict(
            n=count, used=len(used), rp=(2 * rr - count) * 100 / count, k=k,
            cone=atan(sqrt(1 - ac * ac) / ac) / BO, centre=[c / rr for c in total],
        )
        aperture = sqrt(2 * (1 - 1 / count) / k)
        if aperture >= 1:  # line 107: leaves without filling the group
            return {"n": count, "used": len(used), "empty": True}
        group["aperture"] = atan(aperture / sqrt(1 - aperture * aperture)) / BO
        group["cylindricity"] = eigenwerte([data[m - 1] for m in used if m], planes)[2]
        return group

    test = 1 - 1 / (n * multiple)
    whole = round if rounded else (lambda value: value)
    limit = whole(2000 * test) - (0 if rounded else 1e-9)
    linked = [
        [j for j in range(1, n + 1) if j != i and whole(1000 * vecsum(x[i], x[j])) >= limit]
        for i in range(1, n + 1)
    ]
    marked, clusters, groups = set(), [], []
    for start in range(1, n + 1):
        if start in marked:
            continue
        members = [start]
        for m in members:  # grows while it is read
            marked.add(m)
            members += [j for j in linked[m - 1] if j not in members]
        if len(members) <= 4:
            continue
        clusters.append(sorted(members))
        group = param(clusters[-1], len(members))
        if "empty" not in group and group["cylindricity"] < 50 and (
            group["cone"] > group["aperture"] or group["k"] < 4
        ):
            continue
        groups.append({**group, "cluster": len(clusters)})
    if any("empty" in g for g in groups):
        return clusters, groups, []  # the original compares left-over values

    def radius(g):
        return (g["cone"] + g["aperture"] if g["cylindricity"] <= 50 else 0.1) * BO

    done, pools, signum, merke = set(), [], 0, [0] * (n * 5)
    for start in range(len(groups)):
        if start in done:
            continue
        chain = [start]
        for i in chain:
            done.add(i)
            chain += [
                j for j, g in enumerate(groups) if j != i and j not in chain
                and vecsum(groups[i]["centre"], g["centre"])
                >= 2 * cos((radius(groups[i]) + radius(g)) / 2)
            ]
        if len(chain) < 2:
            continue
        chain.sort()
        signum = sum(groups[i]["n"] for i in chain) + (0 if reset else signum)
        read = [m for i in chain for m in clusters[i if reindex else groups[i]["cluster"] - 1]]
        merke[:len(read)] = read
        pools.append({"groups": tuple(i + 1 for i in chain), **param(merke, signum)})
    return clusters, groups, pools


# Faults (Sprint 5). Planes are (dip direction, dip) and striations (trend, signed plunge),
# negative for normal faults.


def rotate_signed(angle, trend, plunge, steps, azimuth, inclination):
    """Rotieren of Kalkulat.pas for lines, with the sign that it also returns."""
    axis_a, axis_f, parts = abc(angle, trend, plunge)
    axis = (math.cos(axis_a) * math.cos(axis_f), math.sin(axis_a) * math.cos(axis_f),
            math.sin(axis_f))
    e1, e2, e3 = axis
    am, fm, ta, fi, sign = math.radians(azimuth), math.radians(inclination), 0.0, 0.0, 1
    for number, (a, b, c) in enumerate(parts[:steps] if steps else parts):
        if number:
            am, fm = ta, fi
        matrix = ((a + b * e1 * e1, b * e1 * e2 - c * e3, b * e1 * e3 + c * e2),
                  (b * e1 * e2 + c * e3, a + b * e2 * e2, b * e2 * e3 - c * e1),
                  (b * e1 * e3 - c * e2, b * e2 * e3 + c * e1, a + b * e3 * e3))
        x = (math.cos(am) * math.cos(fm), math.cos(fm) * math.sin(am), math.sin(fm))
        y = [sum(row[i] * x[i] for i in range(3)) for row in matrix]
        if y[2] <= 0:
            y, sign = [-v for v in y], -1
        ta = math.atan2(y[1], y[0]) % (2 * math.pi)
        fi = math.pi / 2 if y[2] > 0.999 else math.atan(y[2] / math.sqrt(1 - y[2] ** 2))
    return round(math.degrees(ta)) % 360, round(math.degrees(fi)), sign


def _half_chord(a1, a2, f2):
    """Rechnen for a horizontal line and another line: angle from the chord, 0 to 180."""
    a1, a2, f2 = map(math.radians, (a1, a2, f2))
    chord = math.hypot(math.sin(a1) + math.sin(a2) * math.cos(f2),
                       math.cos(a1) + math.cos(a2) * math.cos(f2), math.sin(f2))
    half = min(chord / 2, 1)
    return 2 * round(math.degrees(math.acos(half)))


def korrdaten(plane, striation):
    """Korrdaten of Kalkulat.pas: move the striation to the plane, in whole degrees."""
    a, f = rechnen_element(4, plane[0] + 180, 90 - plane[1], striation[0], abs(striation[1]))
    a, f = rechnen_element(1, plane[0], plane[1], a, f)
    return a, -f if striation[1] < 0 else f


def al2(planes, striations, points):
    """Al2 of Harnisch.pas: number of faults with each point in compression."""
    def direction(angle, trend, azimuth, inclination):
        t = math.radians(angle)
        e1, e2 = math.cos(math.radians(trend)), math.sin(math.radians(trend))
        a, f = math.radians(azimuth), math.radians(inclination)
        x = (math.cos(a) * math.cos(f), math.sin(a) * math.cos(f), math.sin(f))
        c, s = math.cos(t), math.sin(t)
        b = 1 - c
        y = ((c + b * e1 * e1) * x[0] + b * e1 * e2 * x[1] + s * e2 * x[2],
             b * e1 * e2 * x[0] + (c + b * e2 * e2) * x[1] - s * e1 * x[2],
             -s * e2 * x[0] + s * e1 * x[1] + c * x[2])
        return math.atan2(y[1], y[0]) + (math.pi if y[2] < 0 else 0)

    counts = [0] * len(points)
    for (na, nf), (ra, rf) in zip(planes, striations):
        trend, angle = ra + 90, abs(rf) - 90
        t = direction(angle, trend, na + 180, 90 - nf)
        xr, yr = math.cos(t), math.sin(t)
        if math.hypot(xr + math.cos(math.radians(na + 180)),
                      yr + math.sin(math.radians(na + 180))) <= math.sqrt(2):
            xr, yr = -xr, -yr
        for i, (a, f) in enumerate(points):
            t = direction(angle, trend, a, f)
            near = math.hypot(xr + math.cos(t), yr + math.sin(t)) < math.sqrt(2)
            counts[i] += near != (rf < 0)
    return counts


def sigrot(sigma1, sigma3, lines):
    """Sigrot of FormFak.pas: turn sigma 1 to the centre and sigma 3 to the south."""
    trend, angle = (sigma1[0] + 270) % 360, 90 - sigma1[1]
    turn = (540 - rotate_signed(angle, trend, 0, 1, *sigma3)[0]) % 360
    turned = [rotate_signed(angle, trend, 0, 0, a, f) for a, f in lines]
    return [((a + turn) % 360, f) for a, f, _ in turned]


def _cosines(pole):
    a, f = math.radians(pole[0]), math.radians(pole[1])
    return (-math.cos(a) * math.cos(f), -math.sin(a) * math.cos(f), -math.sin(f) or -0.0001)


def bott_angle(pole, ratio, zero=0.01):
    """Formula of Bott as in Maxscher (FormFak.pas): pitch from 0 to 180, whole degrees."""
    m1, m, n = _cosines(pole)
    tangent = n / (m1 * m or 0.0001) * (m * m - (1 - n * n) / (ratio or zero))
    angle = round(math.degrees(math.atan(tangent)))
    return angle + 180 if angle < 0 else angle


def maxscher(pole, ratio):
    """Maxscher of FormFak.pas: theoretical striation, in the frame of Sigrot."""
    return rotate_signed(bott_angle(pole, ratio), *pole, 1, (pole[0] + 90) % 360, 0)[:2]


def measured_angle(pole, line):
    """Pitch of a measured striation, as in Rrechnen of FormFak.pas."""
    strike = pole[0] + 90
    angle = _half_chord(strike, *line)
    if strike > line[0]:
        angle = 180 - angle
    return angle


def direct(planes, striations, sigma1, sigma3, poles=False):
    """Direct method of Unit100.pas. Returns (R, normal stress, shear stress) of each
    fault. poles=True corrects the use of the dip line instead of the pole."""
    if poles:
        planes = [((a + 180) % 360, 90 - f) for a, f in planes]
    result = []
    for pole, line in zip(sigrot(sigma1, sigma3, planes),
                          sigrot(sigma1, sigma3, [(a, abs(f)) for a, f in striations])):
        m1, m, n = _cosines(pole)
        below = m * m * n - math.tan(math.radians(measured_angle(pole, line))) * m1 * m
        r = abs((1 - n * n) * n / (below or 0.0001))
        if r > 1.01:
            continue
        q = min(r, 0.99)
        normal = m * m * q + m1 * m1
        result.append((r, normal, math.sqrt(abs(m1 * m1 * (1 - q) - normal**2 + normal * q))))
    return result


def iteration(planes, striations, sigma1, sigma3):
    """Iteration of Unit99.pas, with SBott. Returns R and the fluctuation."""
    poles = sigrot(sigma1, sigma3, [((a + 180) % 360, 90 - f) for a, f in planes])
    lines, sums = sigrot(sigma1, sigma3, striations), []
    for step in range(101):
        total = 0
        for i, (pole, line) in enumerate(zip(poles, lines)):
            # The poles are converted a second time here.
            theory = bott_angle(((pole[0] + 180) % 360, 90 - pole[1]), step / 100, 0.001) % 180
            theory = min(theory, 180 - theory)
            angle = _half_chord((pole[0] - 90) % 360, *line)
            angle = min(angle, 180 - angle)
            total += math.sin(math.radians(abs(angle - theory)))
            lines[i] = (line[0], -abs(line[1]))
        sums.append(total / len(poles))
    least = min(sums)
    return max(i for i, s in enumerate(sums) if s == least) / 100, math.degrees(math.asin(least))


def eigenvalue_ratio(measured, table, first_ratio):
    """Interpolation of Unit34.pas. Eigenvalues with the smallest first."""
    table, measured = [list(row) for row in table], list(measured)
    if first_ratio >= 0.5:
        measured[1], measured[2] = measured[2], measured[1]
    for i in range(1, 11):
        if table[i - 1][1] > table[i][1]:
            table[i][1], table[i][2] = table[i][2], table[i][1]
    start = 0
    for i in range(11):
        if measured[1] > table[i][1]:
            start = i
    if start == 10:
        return 1.0
    x0, x1, x = (row[1] + 0.5 * row[0] for row in (table[start], table[start + 1], measured))
    return min(1, (start + (x - x0) / (x1 - x0)) / 10)


def glvert(pole, sigma1, sigma3, ratio):
    """Glvert of Kalkulat.pas: a pole and its theoretical striation, turned to the axes."""
    angle, trend = 90 - sigma1[1], sigma1[0] + 90
    south = rotate_signed(angle, trend, 0, 1, 180, 0)[:2]
    v = [(math.sin(math.radians(a)) * math.cos(math.radians(f)),
          math.cos(math.radians(a)) * math.cos(math.radians(f)), math.sin(math.radians(f)))
         for a, f in (sigma3, south)]
    chord = math.sqrt(sum((p + q) ** 2 for p, q in zip(*v)))
    turn = 2 * round(math.degrees(math.acos(min(chord / 2, 1))))  # always positive
    result = []
    for line in (pole, maxscher(pole, ratio)):
        line = rotate_signed(angle, trend, 0, 1, *line)[:2]
        result.append(rotate_signed(-turn, *sigma1, 1, *line)[:2])
    return result


def bott(plane, sigma1, sigma3, ratio):
    """Bott of Kalkulat.pas: theoretical striation of a plane, with sign."""
    pole, angle, trend = ((plane[0] + 180) % 360, 90 - plane[1]), 90 - sigma1[1], sigma1[0] - 90
    turn = rotate_signed(angle, trend, 0, 1, *sigma3)[0] - 180
    a, f, _ = rotate_signed(angle, trend, 0, 1, *pole)
    a, f, _ = rotate_signed(-turn, 0, 90, 1, a, f)
    theta = bott_angle((a, f), ratio)
    a, f, s1 = rotate_signed(theta, a, f, 1, a + 90, 0)
    a, f, s2 = rotate_signed(turn, 0, 90, 1, a, f)
    a, f, s3 = rotate_signed(-angle, trend, 0, 1, a, f)
    v = [(math.sin(math.radians(p)) * math.cos(math.radians(q)),
          math.cos(math.radians(p)) * math.cos(math.radians(q)), math.sin(math.radians(q)))
         for p, q in (sigma1, pole)]
    chord = math.sqrt(sum((p + q) ** 2 for p, q in zip(*v)))
    f = -f * s1 * s2 * s3
    return a, -f if 2 * math.acos(min(chord / 2, 1)) >= math.pi / 2 else f


def dihedra_levels(minimum, maximum, largest_count):
    """Contour levels of Unit29.pas, drawn with the labels 20, 40, 60, 80 and 95%."""
    first = minimum + maximum / largest_count
    last = maximum - maximum / (2 * largest_count)
    return [first + (last - first) * i / 4 for i in range(5)]


def fourier(points, vergence=0):
    """FBerechnen of Fourier.pas: b1, b3 and b5 of three points."""
    shear = -math.tan(math.radians(vergence))
    x = [a - shear * b for a, b in points]
    scale = math.pi / (2 * x[2])
    x, y = [a * scale for a in x], [b * scale for _, b in points]

    def determinant(m):
        return (m[0][0] * (m[1][1] * m[2][2] - m[1][2] * m[2][1])
                - m[0][1] * (m[1][0] * m[2][2] - m[1][2] * m[2][0])
                + m[0][2] * (m[1][0] * m[2][1] - m[1][1] * m[2][0]))

    matrix = [[math.sin(n * a) for n in (1, 3, 5)] for a in x]
    d0 = determinant(matrix) or 0.001
    result = []
    for column in range(3):
        changed = [[y[i] if j == column else v for j, v in enumerate(row)]
                   for i, row in enumerate(matrix)]
        result.append(determinant(changed) / d0)
    return abs(result[0]), result[1], result[2]


def isogon_ratios(upper, lower):
    """Unit69.pas:1348, 1356: length of each isogon, in pixels, over T0. Hinge first."""
    lengths = [math.hypot(a[0] - b[0], a[1] - b[1]) for a, b in zip(upper, lower)]
    return [length / round(lengths[0]) for length in lengths[1:]]


def clicked_axis(trend, plunge):
    """ButtonS1Click of Unit29.pas and Unit33.pas: axis read from a click at its true place."""
    radius, offset = 306, 18  # Globvar.pas:12-15; the net is 18 pixels below the middle
    a, r = math.radians(trend), math.sqrt(1 - math.sin(math.radians(plunge)))
    x, y = round(radius * r * math.sin(a)), round(radius * r * math.cos(a)) - offset
    rho = min(1, math.hypot(x, y) / radius)
    azimuth = round(math.degrees(math.atan2(x, y or 1))) % 360
    return azimuth, 90 - round(math.degrees(math.acos(1 - rho**2)))


def rf_mean(phi):
    """RfPhi.pas:133, Unit88.pas:666: angle where the mean is drawn, and the angle shown."""
    sine = sum(sin(2 * p * BO) for p in phi)
    cosine = sum(cos(2 * p * BO) for p in phi)
    drawn = 0.5 * atan(sine / cosine) / BO
    if sine < 0 and cosine < 0:
        drawn = -drawn
    shown = round(drawn)
    if cosine < 0:
        shown += 90
    if shown < 0:
        shown += 180
    return drawn, shown - 180 if shown > 90 else shown


def rf_symmetry(rf, phi):
    """RfPhi.pas:54, 116 and 196: symmetry index, counted in the pixels of the plot."""
    width, height = 625 - 50, 590 - 50  # Unit88.pas:649, size of ImageGrafik
    dist = width / log(int(max(rf)) + 2 - int(min(rf)) + 1)
    harmonic = len(rf) / sum(1 / r for r in rf)
    x_mean = 35 + round(log(harmonic) * dist)
    y_mean = 30 + round(height / 2 - rf_mean(phi)[0] * height / 180)
    count = {}
    for r, p in zip(rf, phi):
        x = 30 + round(log(r) * dist)
        y = round(20 + height / 2 - p * height / 180)
        key = x < x_mean, y < y_mean
        count[key] = count.get(key, 0) + 1
    difference = sum(abs(count.get((side, True), 0) - count.get((side, False), 0))
                     for side in (True, False))
    return 1 - difference / len(rf)


def rf_theta(ratio, angle, strain):
    """RfPhi.pas:357-388: angle before the strain, from the short axis of the strain."""
    xi, yi, xs, ys, h = 1 / ratio, ratio, 1 / strain, strain, abs(angle) * BO
    a = xi * cos(h) ** 2 + yi * sin(h) ** 2
    b = xi * sin(h) ** 2 + yi * cos(h) ** 2
    gamma = (yi - xi) * sin(h) * cos(h)
    first = a * xs + b * ys
    root = sqrt(max(0, first**2 - 4 * (a * xs * b * ys - gamma**2 * xs * ys)))
    xf, yf = (first - root) / 2, (first + root) / 2
    p, q = max(0, a * xs - xf), yf - xf
    theta = math.asin(min(1, sqrt(p / q))) / BO if q >= 0.00001 else 0
    return -theta if angle < 0 else theta


def rf_chi2(rf, phi):
    """RfPhi.pas:284: the strain ratio with the smallest χ²."""
    n, mean = len(rf), rf_mean(phi)[1]
    harmonic = n / sum(1 / r for r in rf)
    angles = []
    for p in phi:
        h = p - (mean + 90 if 0 <= mean <= 90 else mean + 180 - 90)
        while h <= -90:
            h += 180
        angles.append(math.copysign(89, h) if abs(h) == 90 else h)
    classes, width = (10, 18) if n >= 50 else (4, 45)
    strain, best = harmonic + 1, (1e6, None)
    while True:
        count = [0] * 102
        for r, h in zip(rf, angles):
            count[round((round(rf_theta(r, h, strain)) + 90) / width + 1)] += 1
        total = sum((c - n / classes) ** 2 / (n / classes) for c in count[1 : classes + 1])
        if total <= best[0]:
            best = total, strain
        strain -= 0.1
        if harmonic - strain >= 2 or strain <= 1:
            return best[1]


def fry_curve(points):
    """Unit67.pas:1351-1418: ratio and angle of the "calculated ellipse". y grows downwards."""
    total, count = [0.0] * 180, [0] * 180
    for i, a in enumerate(points):
        for b in points[:i]:
            (x1, y1), (x2, y2) = (b, a) if a[0] > b[0] else (a, b)
            theta = atan((y2 - y1) / (abs(x2 - x1) or 0.001)) / BO
            for k in range(max(0, int(theta) + 86), min(180, int(theta) + 95)):
                if k - 92 <= theta < k - 87:
                    total[k] += math.hypot(x2 - x1, y2 - y1)
                    count[k] += 1
    mean = [t / c if c else 0 for t, c in zip(total, count)]
    smooth = [sum(mean[(k + d) % 180] for d in range(-2, 3)) / 5 for k in range(180)]
    return max(smooth) / min(smooth), smooth.index(max(smooth)) - 90


def polygon_radius(corners):
    """Unit67.pas:825-831: shortest distance to a corner; the last corner is left out."""
    x, y = sum(c[0] for c in corners) / len(corners), sum(c[1] for c in corners) / len(corners)
    return min(math.hypot(a - x, b - y) for a, b in corners[:-1])  # regular polygons only


def panozzo(outlines):
    """Panozzo.pas:121: ratio and angle. y grows downwards."""
    lengths = []
    for degree in range(180):
        c, s, total = cos(degree * BO), sin(degree * BO), 0
        for corners in outlines:
            p = [x * c + y * s for x, y in corners]
            total += sum(abs(p[i] - p[i - 1]) for i in range(len(p)))
        lengths.append(0.5 * total / len(outlines))
    longest = max(range(180), key=lambda i: (lengths[i], i))
    return max(lengths) / min(lengths), 180 - longest


def hsu_point(x, y, z):
    """Unit98.pas:665-757: distance (before scaling) and angle in the Hsü diagram."""
    size = (x * y * z / 8) ** (1 / 3)
    e1, e2, e3 = (math.log(1 + (axis / 2 - size) / size) for axis in (x, y, z))
    amount = 1 / math.sqrt(3 * (e1 - e3) ** 2 + (e2 - e3) ** 2 + (e3 - e1) ** 2)
    lode = (2 * e2 - e1 - e3) / (e1 - e3)
    return math.log(1 + amount), 2 * atan(lode) / 3 / BO


def flattened(width, height, percent):
    """Unit59.pas:1052-1057: width and height of the rectangle that is drawn."""
    new_height = round(height * percent / 100)
    new_width = round(width * height / new_height)
    return new_width, (new_height + 10) - (height - new_height)


def wellman_ellipse(points):
    """Unit102.pas:1477-1493: centre and ratio of the first ellipse (long axis upright)."""
    x, y = zip(*points)
    long, short = max(y) - min(y), max(x) - min(x)
    return (min(x) + round(short / 2), min(y) + round(long / 2)), long / short


def shear_shift(y, angle, factor, bottom=403):
    """Unit59.pas:1004, 1140: shift of a pixel in the shear box, before rounding."""
    return math.exp((401 - y) * (factor - 1) / 10000) * math.tan(angle * BO) * (bottom - y)


def cubic(a3, a2, a1, a0):
    """KubischeGl (Basic.pas:353), three real roots, in the order of the original."""
    p = a1 / (3 * a3) - (a2 / (3 * a3)) ** 2
    q = (a2 / (3 * a3)) ** 3 - a1 * a2 / (6 * a3 * a3) + a0 / (2 * a3)
    r = (sqrt(abs(p)) if q > 0 else -sqrt(abs(p))) or 0.00001
    phi = acos(q / r**3)
    z = (-2 * r * cos(phi / 3), 2 * r * cos(pi / 3 + phi / 3), 2 * r * cos(pi / 3 - phi / 3))
    return [value - a2 / (3 * a3) for value in z]


def talbot(long, short, inside, brackets=False):
    """X/Y and Y/Z from the angles of the cone (Unit63.pas:1236-1316).

    brackets: True adds the missing brackets of error 67.
    """
    t1, t2 = tan(long * BO) ** 2, tan(short * BO) ** 2
    if inside == "extension":
        for root in cubic(t1 * t2, -(1 + t1) * (1 + t2), t1 + t2 + 2, -1):
            if root > 1.0001:
                ll = root
        s2 = t1 * ll / (ll - 1 + t1 * ll) if brackets else t1 * ll / (ll - 1) + t1 * ll
        s = [sqrt(abs(ll)), sqrt(abs(s2)), sqrt(abs(t2 * ll / (ll - 1 + t2 * ll)))]
    else:
        roots = cubic(1, -(t1 + 1) * (t2 + 1), (t1 + 1) * t2 + (t2 + 1) * t1, -t1 * t2)
        for root in roots:
            if 0 < root < 0.9999:
                lk = root
        s = [sqrt(abs(lk / (lk - t * (1 - lk)))) for t in (t1, t2)] + [sqrt(abs(lk))]
    s.sort(reverse=True)
    a, b = s[0] / s[1], s[1] / s[2]
    ratio = (a - 1) / (b - 1)
    if (inside == "extension" and ratio < 1) or (inside == "shortening" and ratio > 1):
        a, b = b, a
    return a, b


def talbot_names(inside):
    """Names of the axes, from the smallest eigenvalue (Plotten.pas:636-647)."""
    return "YZX" if inside == "extension" else "YXZ"


def talbot_selection(veins, extended):
    """Shortened veins used for the axes (Unit63.pas:1369-1385), without the begin."""
    chosen, n = {}, 0
    for vein, stretched in zip(veins, extended):
        if not stretched:
            n += 1
        chosen[n] = vein
    return [chosen[i] for i in range(1, n + 1)]


def strain_axis_label(e1, e2, angle):
    """Number at the edge of the circle, on the vertical axis (Unit91.pas:964-972)."""
    l1, l2 = 1 / (1 + e1) ** 2, 1 / (1 + e2) ** 2
    parts = 5 if (l2 - l1) / 2 < 0.25 else 10
    return round(parts * (l2 - l1) * sin(2 * angle * BO) / 2 * 10) / (parts * 10)


def strike_symbol(azimuth, length):
    """Karte.Streichen, not rounded, y to the north: ends of the strike line, centre, dip tick."""
    strike = math.radians(azimuth + 90)
    points = []
    for turn, size in ((pi, 2), (2 * pi, 2), (None, 1), (pi / 2, 5)):
        if turn is None:
            points.append((0.0, 0.0))
        else:
            angle = turn - strike
            points.append((-sin(angle) * length / size, cos(angle) * length / size))
    # The strike line, drawn through the centre, and then the tick.
    return points


def arrow_symbol(azimuth, length):
    """Karte.Pfeil, not rounded, y to the north: tail and the two corners of the head."""
    angle = pi - math.radians(azimuth)
    corners = [(angle, 1), (angle + math.radians(15), 5), (angle - math.radians(15), 5)]
    return [(-sin(a) * length / size, cos(a) * length / size) for a, size in corners]


def map_positions(latitudes, longitudes):
    """Karte.Grenzen and Unit81.ButtonStartClick, north and east, in minutes.

    Size of the map and position of each station, in pixels from the upper left corner.
    """
    top, bottom = round(max(latitudes)), int(min(latitudes))
    right, left = round(max(longitudes)), int(min(longitudes))
    top = round(top + abs(top - bottom) / 5)
    bottom = round(bottom - abs(top - bottom) / 5)
    right = round(right + abs(right - left) / 5)
    left = round(left - abs(right - left) / 5)
    width, height = abs(right - left) or 0.001, abs(top - bottom) or 0.001
    columns = rows = 660
    if width >= height:
        rows = round(660 / (width / height))
    if height >= width:
        columns = round(660 * (width / height))
    return (columns, rows), [
        (round((x - left) * columns / width), round((top - y) * rows / height))
        for y, x in zip(latitudes, longitudes)]


def map_direction(latitude, azimuth):
    """Direction in which the map of Unit81 shows a direction of the ground."""
    a = math.radians(azimuth)
    return math.degrees(math.atan2(sin(a) / cos(math.radians(latitude)), cos(a)))


def map_click(x, y, width, height, columns, rows):
    """Unit83 with a picture opened from a file (OeffnenBMP): distances for a click.

    x, y: place of the click, as fractions of the picture. width, height: margins, in minutes.
    columns, rows: size of the picture, in pixels.
    """
    if columns > rows:
        shown = 760, round(760 * rows / columns)
    else:
        shown = round(526 / (rows / columns)), 526
    across = down = 660
    if width >= height:
        down = round(660 / (width / height))
    if height >= width:
        across = round(660 * (width / height))
    return x * shown[0] * width / across, y * shown[1] * height / down


def excel_seconds(text):
    """Unit84.CheckBoxOKClick: the seconds of a coordinate such as 50°35'12.5''."""
    text = text.removesuffix("'").removesuffix("'")
    text = text[:-2]
    return float(f"{text}.{text[-1:]}")


def listed_plunge(plunge):
    """Unit57.ButtonPunkteClick: the plunge of a theoretical striation in the list."""
    return ("00" + str(plunge))[-2:]


def reconstruct(x, y, size, projection="equal_area", planes=False):
    """Unit57.Image1MouseDown: azimuth and dip of a click, after the picture was cut."""
    zero = size // 2
    across, up = x - zero, zero - y
    rho = math.sqrt(across**2 + up**2) / zero
    if rho > 1:
        return None
    up = up or 1
    azimuth = round(math.degrees(math.atan(across / up)))
    if up < 0:
        azimuth += 180
    if azimuth < 0:
        azimuth += 360
    if planes:
        azimuth = (azimuth + 180) % 360
    dip = {
        "equal_area": lambda: 90 - round(math.degrees(math.acos(1 - rho**2))),
        "equal_angle": lambda: 90 - round(math.degrees(2 * math.atan(rho))),
        "orthographic": lambda: round(math.degrees(math.acos(rho))),
        "kavraiskii": lambda: round(math.degrees((pi - rho * pi) / 2)),
    }[projection]()
    return azimuth, 90 - dip if planes else dip


def rose_click(tip, tail):
    """Unit78.ImageFotoMouseDown, Streich2: azimuth and length. The tip is clicked first."""
    (x1, y1), (x2, y2) = tip, tail
    width, height = abs(x2 - x1), abs(y2 - y1)
    angle = round(math.degrees(math.atan(width / height))) if height else 0
    if y1 == y2:
        angle = 90 if x1 > x2 else 270
    elif x1 == x2:
        angle = 0 if y2 > y1 else 180
    elif y1 > y2:
        angle = 180 - angle if x1 > x2 else angle + 180
    elif x1 < x2:
        angle = 360 - angle
    return angle, round(math.sqrt(width**2 + height**2))


def rose_north(first, second):
    """Unit78.ImageFotoMouseDown, PUNKT2: clockwise turn of the picture, or None (error 86)."""
    width, height = second[0] - first[0], second[1] - first[1]
    if abs(height) < 1e-9:
        return None  # division by zero
    return math.degrees(math.atan(width / height))


def ellipse_clicks(a, b, c, d):
    """Unit87.ImageFotoMouseDown: ratio and clockwise angle, from the ends of the two axes."""
    (x1, y1), (x3, y3) = sorted((a, b), key=lambda p: p[0])
    (x2, y2), (x4, y4) = sorted((c, d), key=lambda p: p[1])
    x3 += x3 == x1
    y4 += y2 == y4
    phi = round(math.degrees(math.atan((y3 - y1) / (x3 - x1))))
    return math.hypot(x3 - x1, y3 - y1) / math.hypot(x4 - x2, y4 - y2), phi % 180
