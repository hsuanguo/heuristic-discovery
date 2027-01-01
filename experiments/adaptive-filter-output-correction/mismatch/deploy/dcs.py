"""DCS, real scalar streams with finite, ordinarily scaled data.

Detector.step(u, error) returns a latched alarm under the fixed-residual model.
Filter.step(u, desired) returns the prior prediction and then updates weights.
Adaptive triggering in Filter is an engineering rule, without the test guarantee.
Only the standard library is used. See THEORY.md before interpreting alarms.
"""
from math import frexp, ldexp, isfinite

_BINS = (30, 27, 24, 22, 20, 19, 18, 17)


def _sign(v):
    return 1 if v > 0 else -1 if v < 0 else 0


def _quant(c, p):
    r = abs(c)
    return _sign(c) * (0. if r < .125*p else .25 if r < .375*p else
                       .5 if r < .625*p else .75 if r < .8125*p else
                       .875 if r < .9375*p else .9375)


def _clip(x, cap):
    return min(cap, max(-cap, x))


def _scale(v):
    return ldexp(1., min(1023, max(-1022, 1-frexp(v)[1]))) if v else 0.


def _inverse(v):
    f, exp = frexp(v)
    return ldexp(_BINS[int(f*16)-8], -exp-4)


class _Score:
    """Only (sign, forecast) escapes this private conditional-sign encoder."""

    def __init__(self, m, adaptive):
        if type(m) is not int or not 2 <= m <= 65536:
            raise ValueError('2 to 65536 taps required')
        self.m = m
        levels = min(m >> 1, 128).bit_length()
        self.limit = 1 << (levels-1)
        self.eta = ldexp(.03125 if adaptive else .0625, 1-m.bit_length())
        self.keep = .9921875 if adaptive else .998046875
        self.i = -m
        self.P = self.C = self.prev = self.mag = self.r = self.F = 0.
        self.X = self.Y = 0.
        self.u = [0.] * (m+self.limit)
        self.v = [0.] * len(self.u)
        self.theta = [0.] * m
        self.f = [0.] * m
        self.ratios = [(0., 1.)] * levels
        # Each row is G, H, number of design rows, numerator, denominator, warm count.
        self.stats = [[0., 0., 0, 0., 0., 0] for _ in range(levels)]

    def _handoff(self):
        self.r = a = _quant(self.Y, self.X)
        w = 1.
        for j in range(len(self.stats)):
            w *= 1+a*a
            g = (1. if w*3.515625 < 4 else .875 if w*2.640625 < 4 else
                 .75 if w*1.890625 < 4 else .625 if w*1.265625 < 4 else
                 .5 if w*.765625 < 4 else .375 if w*.390625 < 4 else .25)
            self.ratios[j] = (a, 1+.5*(g-1))
            a *= a

    def update(self, sample, e):
        m, u, v = self.m, self.u, self.v
        self.i += 1
        i = self.i
        u[:-1] = u[1:]
        u[-1] = sample
        if 0 < i <= 256:
            left = u[-m-1]
            self.X += left*left
            self.Y += left*u[-m]
            if i == 256:
                self._handoff()
        val = e - _quant(self.C, self.P)*self.prev
        self.C = .984375*self.C+self.prev*e
        self.P = .984375*self.P+self.prev*self.prev
        self.prev = e
        self.mag = self.mag+(abs(val)-self.mag)*.015625 if self.mag else abs(val)
        self.F = self.r*self.F+_clip(val*_scale(self.mag)*.5, 3.)
        v[:-1] = v[1:]
        v[-1] = self.F
        s = i & -i
        if i < 1 or s > self.limit:
            return None
        j = s.bit_length()-1
        z = u[-m-s]+u[-m+s]
        G, H, n, num, den, age = self.stats[j]
        if i == 256+s:
            G = H = 0.
            n = 0
        d, J = G*u[-m]-z*H, G*(G+z*z)
        self.stats[j][:3] = [0., 0., 0] if n == 511 else [G+z*z, H+z*u[-m], n+1]
        if not d or not J:
            return None
        if not age:
            amp, num, den = 1., d*d, J
        else:
            p, q = d*d*den, num*J
            amp = (.125 if p < .0625*q else .375 if p < .25*q else
                   .625 if p < .5625*q else .875 if p < q else
                   1.25 if p < 2.25*q else 1.75 if p < 4*q else 2.25)
            num *= 1+(.25 if age < 16 else .03125)*(amp*amp-1)
        self.stats[j][3:] = [num, den, min(age+1, 16)]

        a, g = self.ratios[j]
        pad, pred, f, theta = self.F, 0., self.f, self.theta
        for h in range(m):
            b = h-m
            if b+s >= 0:
                pad *= self.r
                right = pad
            else:
                right = v[b+s]
            f[h] = g*((1+a*a)*v[b]-a*(v[b-s]+right))
            pred += theta[h]*f[h]
        stake = _clip(pred*amp, .75)
        sign = _sign(d)
        step = self.eta*(sign*amp-_clip(pred, 1.5))
        for h in range(m):
            theta[h] = self.keep*theta[h]+step*f[h]
        return sign, stake


class Detector:
    """A .05 test for a single fixed-model stream. Do not reset it to reuse alpha."""

    def __init__(self, taps=32, *, reserve=False):
        self._core = _Score(taps, False)
        self.wealth = 1.
        self.alarm = False
        self._cash = .25 if reserve else 0.
        self._active = 1.-self._cash
        self._width = self._left = 1024
        self._transfer = self._cash*(1/2048)
        self._skill = 0.

    def step(self, sample, error):
        u, e = float(sample), float(error)
        if not (isfinite(u) and isfinite(e)):
            raise ValueError('finite samples required')
        if self.alarm:
            return True
        pair = self._core.update(u, e)
        if pair is not None:
            s, stake = pair
            bet = _clip(stake*min(1.25, .125+.25*self._skill), .875)
            self._cash -= self._transfer
            self._active = (self._active+self._transfer)*(1+s*bet)
            self._left -= 1
            if not self._left:
                self._width *= 2
                self._left = self._width
                self._transfer *= .25
            self._skill = max(0., .99609375*self._skill+(s*stake-.5*(stake*stake)))
            self.wealth = self._active+self._cash
            self.alarm = self.wealth > 20
        return self.alarm


class Filter:
    """Explicit LMS loop. History is M samples, oldest first. w[0] multiplies u[t]."""

    def __init__(self, taps=32, history=None):
        self._core = _Score(taps, True)
        self.m = taps
        prior = [0.] * taps if history is None else list(map(float, history))
        if len(prior) != taps or not all(map(isfinite, prior)):
            raise ValueError('history must be M finite values, oldest first')
        self.x, self.w = prior[::-1], [0.]*taps
        self._P = self._C = self._last = 0.
        self._clock = 0
        self.peak = self.scale = self.p = self.last_d = 0.
        self.votes = self.streak = self.age = 0
        self.rejected = False
        self.restarts = self.skipped = self.alarms = self.raised = 0
        self._tests = self._hold = 0
        self._credit = 1.

    def _inspect(self, sample, e):
        pair = self._core.update(sample, e)
        if pair is None:
            return False
        s, stake = pair
        self._credit = max(0., self._credit*.9921875+s*stake-stake*stake*.5)
        return True

    def _control(self, sample, e, base):
        m = self.m
        if not self.age:
            self._hold = self._tests = 0
            self._credit = 0.
        ready = self.age >= 4*m
        hit = self._inspect(sample, e if ready else 0.)
        if not ready:
            return base
        if hit:
            self._tests += 1
            if self._tests >= m and self._credit > (1.5 if self._hold else 3.):
                self.alarms += 1
                self._hold, self._credit = 16*m, 0.
        if not self._hold:
            return base
        self._hold -= 1
        rate = max(base, .1875 if self._hold < 8*m else .625)
        self.raised += int(rate > base)
        return rate

    def step(self, sample, desired):
        sample, d = float(sample), float(desired)
        if not (isfinite(sample) and isfinite(d)):
            raise ValueError('finite input and target required')
        m, old, w = self.m, self.x, self.w
        x = [sample] + old[:-1]
        self.x = x
        y = 0.
        for i in range(m):
            y += x[i]*w[i]
        P = H = self._P
        C = self._C
        refresh = not (self._clock & 4095)
        if not refresh:
            P += sample*sample-old[-1]*old[-1]
            C += sample*old[0]-old[-1]*self._last
            refresh = P <= self.peak*2**-32 or H <= self.peak*2**-32
        if refresh:
            H = P = C = 0.
            for a, b in zip(x, old):
                P += a*a
                C += a*b
                H += b*b
        self._P, self._C, self._last = P, C, old[-1]
        self._clock += 1
        e, p, s = d-y, self.p, self.scale
        if P == 0:
            self._inspect(sample, 0.)
            self.rejected, self.last_d, self.p = True, d, e
            return y
        prior = self.peak > 0
        if not prior:
            s = ldexp(1.5, (frexp(P)[1] - m.bit_length()) >> 1)
        self.peak = max(P, self.peak - self.peak * 2**-10)
        reg = self.peak * 2**-6
        u = abs(e)
        reject = u > 4*s
        if reject:
            B = _sign(C) if prior and 2*abs(C) > H else 0
            D = d - B*self.last_d
            Y = y - B*(self.last_d-p)
            self.votes = max(0, self.votes + (1 if abs(D) <= 2*abs(Y) else -1))
            direction = _sign(Y)*_sign(D-Y)
            self.streak = (self.streak + direction if _sign(self.streak) == direction
                           else direction)
            if self.votes >= 4 or abs(self.streak) >= 12:
                self.restarts += 1
                self.age = self.votes = self.streak = 0
                s = max(s, min(u, abs(p)))
                reject = False
        else:
            self.votes = max(0, self.votes-1)
            self.streak = _sign(self.streak)*max(0, abs(self.streak)-2)

        if reject:
            self._inspect(sample, 0.)
            self.skipped += 1
            self.p = e
        else:
            t = self.age
            rate = (1. if t < 4*m else .5 if t < 6*m else .25 if t < 10*m else
                    .125 if t < 18*m else .0625 if t < 34*m else .03125)
            a, L = abs(C), H+reg
            b = _sign(C) * (0. if a < .125*L else .25 if a < .375*L else
                            .5 if a < .625*L else .75 if a < .8125*L else
                            .875 if a < .9375*L else 1.)
            rate = self._control(sample, e, rate)
            if not prior or self.rejected or 2*abs(e-b*p) < u:
                b = 0.
            v = max(0., P + b*b*H - 2*b*C) + reg
            gain = rate * _inverse(v) * (e-b*p)
            for i in range(m):
                w[i] += gain * (x[i] - b*old[i])
            self.p = e - gain*(P-b*C)
        self.scale = max(5e-324, s + (min(u, 3*s)-s) * (2**-7 if reject else 2**-4))
        self.rejected, self.last_d = reject, d
        self.age = min(self.age+1, 34*m)
        return y
