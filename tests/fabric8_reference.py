"""Original Fabric8 algorithms, used only to check pyfabric.

Line-by-line ports of procedures in Kalkulat.pas (Abc, Rotieren, Rechnen,
Algorithmus), of the pitch code in Unit4.pas, of the drawing code in Plotten.pas
and NetzProj.pas, of the statistics, rose and density code, and of the strike
conversions in the screens, and of Clodat (CloUnit1 to Clounit4). Calculations keep
the behaviour of the original, including the rounding to whole degrees.

Copyright (c) 2017 arnewallbrecher, MIT License (see LICENSE).
"""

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
