#!/usr/bin/env python3
"""RINGTIDE • 环潮  |  Soundtrack and effects, 16 bars at 120 BPM.

Run python3 score.py to write a 32 s stereo master next to this script.
Requires NumPy and SciPy. All instruments, effects and spaces are synthesized.
No external samples, model weights or internet connection are needed.
"""
from pathlib import Path
import math
import wave

import numpy as np
from scipy import ndimage, signal

SR, DURATION = 48000, 32
N = SR * DURATION
TAU = 2 * np.pi
rng = np.random.default_rng(808017)
dry = np.zeros((N, 2), dtype=np.float64)
send = np.zeros_like(dry)
timeline = np.arange(N) / SR


def seconds(length):
    return np.arange(round(length * SR)) / SR


def hz(midi):
    return 440 * 2 ** ((midi - 69) / 12)


def sine(cycles):
    return np.sin(TAU * cycles)


def smooth(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def curve(t, *points):
    return np.interp(t, *zip(*points))


def filt(x, cut, kind='lowpass', order=2):
    return signal.sosfilt(signal.butter(order, cut, btype=kind, fs=SR, output='sos'), x, axis=0)


def color(t, lo, hi, order=2):
    v = filt(rng.standard_normal(t.size), [lo, hi], 'bandpass', order)
    return v / (np.std(v) + 1e-10)


def put(start, mono, level, pan=0, space=.35):
    """Constant-power panning; the send is independent of the direct signal."""
    i = int(round(start * SR))
    left, right = max(0, i), min(i + len(mono), N)
    if left >= right:
        return
    x = mono[left-i:right-i] * level
    if np.ndim(pan):
        pan = pan[left-i:right-i]
    for ear, factor in enumerate((1 - pan, 1 + pan)):
        v = x * np.sqrt(.5 * factor)
        dry[left:right, ear] += v
        send[left:right, ear] += v * space


# A stretched, damped three-string unison with a felt hammer and after-ring.
def key(start, note, level, pan=0, length=3.45, space=.51, hard=.49):
    t = seconds(length)
    freq = hz(note)
    x = np.zeros_like(t)
    body = [.94, .44, .24, .14, .049, .075, .048, .029, .010, .035, .015, .008]
    for k, amp in enumerate(body, 1):
        f = freq * k * math.sqrt(1 + .000275 * (k*k - 1) * (freq/480)**.42)
        if f > 15400:
            break
        # Sympathetic modes in the coupled bridge decay more slowly.
        tone = sine(t * f + .021 * k * (1 - np.exp(-t*35)) + .045 * k)
        beating = .45 + .55 * np.cos(TAU * t * f * .00136 + .05 * k)
        tau = (1.85 * (410/freq)**.38) / (1 + .14 * (k-1)**1.54)
        decay = .57 * np.exp(-t * 2.85/tau) + .43 * np.exp(-t * .70/tau)
        x += amp * (1+(hard-.46)*k*.21) * tone * beating * decay
    hammer = color(t, 200, 2200, 2) * np.exp(-t*78) * .145 * hard
    soundboard = (sine(116*t) + .66*sine(163*t)) * np.exp(-t*27) * .042
    x = (x + hammer + soundboard) * (1-np.exp(-t*610)) * smooth((length-t)/.55)
    put(start, x, level, pan, space)
    put(start+.373, filt(x, 2100), level*.114, -.65*pan, space*.97)
    put(start+.744, filt(x, 1850), level*.056, .4, space*.97)


def chime(start, note, level, pan=0, length=2.9):
    t = seconds(length)
    x = np.zeros_like(t)
    for ratio, a, decay in [(1, .78, .85), (2.004, .32, .60), (2.675, .082, .27),
                             (4.12, .039, .19), (5.04, .028, .14), (6.687, .04, .053)]:
        f = hz(note) * ratio
        x += a * sine(t*f+.13) * np.exp(-t/decay)
    put(start, x * (1-np.exp(-750*t)) * smooth((length-t)/.32), level, pan, .87)


# Each player uses two band-limited periodic tables, sampled along a continuously
# integrated trajectory. Dynamics change the harmonic balance as well as level.
def table(note, family, n=4096):
    f = hz(note)
    k = np.arange(1, min(int(12800/f), 82)+1)
    u = k*f
    if family == 'horn':
        a = k**(-.90) * (.69 + 1.31 * np.exp(-((u-535)/375)**2))
        bright = a / (1 + (u/1740)**3)
        soft = a / (1 + (u/610)**3)
        phase = rng.normal(0, .22, k.size) - np.pi/2
    elif family == 'choir':
        form = .05 + 1.25*np.exp(-((u-650)/172)**2) + .61*np.exp(-((u-1040)/205)**2)
        form += .24*np.exp(-((u-2300)/396)**2)
        bright = form * k**(-.97)
        soft = (.19+1.5*np.exp(-((u-425)/135)**2)) * k**(-1.42)
        phase = rng.uniform(0, TAU, k.size)
    else:
        body = .72+.48*np.exp(-((u-469)/230)**2)+.45*np.exp(-((u-2260)/677)**2)
        a = k**(-.96) * body * rng.uniform(.68, 1.34, k.size)
        bright = a / (1 + (u/5350)**3)
        soft = a / (1 + (u/1120)**2.5) / k**.30
        phase = rng.uniform(0, TAU, k.size)
    tables = []
    for weights in (soft, bright):
        s = np.zeros(n//2+1, dtype=complex)
        s[k] = weights * np.exp(1j*phase)
        x = np.fft.irfft(s)
        tables.append(x / max(np.std(x), .000001) * .70)
    return tables


def orchestra(notes, dynamics, family, strength, pan, players, spread, offset=0):
    """Draw connected notes [(score time, MIDI), ...] with individual vibrato,
    imperfect intonation, bow changes and a short portamento at each change.
    """
    anchor = notes[0][0]
    t = seconds(dynamics[-1][0]-anchor) + anchor
    for p in range(players):
        placement = np.clip(pan + spread * (2*(p+.5)/players-1) + rng.normal(0,.035), -.9, .9)
        f = np.full_like(t, notes[0][1], dtype=np.float32)
        bow = np.ones_like(f)
        for beat, pitch in notes[1:]:
            a = int((beat-anchor-.095+rng.normal(0,.016))*SR)
            b = a+int(rng.uniform(.098, .162)*SR)
            a, b = max(0,a), min(b,len(t))
            if a < b:
                z = smooth(np.linspace(0,1,b-a))
                f[a:b] += (pitch-f[a]) * z
                f[b:] = pitch
                bow[a:b] *= 1 - rng.uniform(.10,.27)*np.sin(z*np.pi)
        env = curve(t,*dynamics) * bow
        noise_t = np.arange(t[0]-.5,t[-1]+.6,.128)
        pitch_var = np.interp(t, noise_t, rng.normal(0,.039,len(noise_t)))
        vibrato = sine(rng.uniform(4.4,5.9)*t +.094*sine(.56*t+.2)+rng.random())
        vibrato *= {'strings':.115,'horn':.035,'choir':.156}[family]
        dev = rng.normal(0, .055) + pitch_var + vibrato*(.51+.5*env)
        phase = (np.cumsum(hz(f.astype(float)+dev+offset))/SR+rng.random()) * 4096
        phase = phase % 4096
        index = phase.astype(np.int32)
        frac = phase-index
        n = (index+1) & 4095
        soft, bright = table(float(np.median(f))+offset, family)
        def read(a):
            return a[index]*(1-frac) + a[n]*frac
        tone = read(soft)*(1-env) + read(bright)*env
        width = np.interp(t,noise_t, rng.uniform(.87,1.12,len(noise_t)))
        if family == 'strings':
            tone += color(t, 1200, 5100)*.032*env
        put(anchor+rng.uniform(-.011,.016), tone * width * env, strength/np.sqrt(players),
            placement, {'strings':.55,'horn':.37,'choir':.84}[family])


def foundation(start, note, length, strength, rise=.12):
    t = seconds(length+.31)
    x = hz(note)*t
    voice = sine(x) + .52*sine(2*x+.12) + .25*sine(3*x) + .13*sine(4*x-.17) + .11*sine(6*x)
    voice = np.tanh(1.53*voice)
    env = smooth(t/rise)*smooth((length+.29-t)/.39)*(.77+.23*np.exp(-2*t))
    put(start, voice*env, strength, 0,.09)


def bow_pluck(start, note, strength, pan, decay=.132):
    t = seconds(.67)
    x = t*hz(note)
    tone = sine(x)*.84 + sine(2.003*x)*.63 + sine(3*x)*.35 + sine(4*x+.4)*.17
    tone += (sine(5*x)*.18 + sine(6*x)*.09 + color(t,430,4100)*.112) * np.exp(-t*16)
    env = (1-np.exp(-t*71))*np.exp(-t/decay)*smooth((.67-t)/.18)
    put(start, tone * env, strength, pan,.40)


def music():
    # The five-note cell C#–G#–A–C#–B is first heard over a minor pedal,
    # then appears in ice, on the bow and finally alone at the piano.
    bass = [30,28,26,25,28,30,28,26,35,33,28,26,28,33,30,30]
    g = [.26,.19,.064,.091,.18,.28,.25,.26,.28,.263,.293,.322,.30,.326,.117,.047]
    for k, (note, power) in enumerate(zip(bass,g)):
        foundation(2*k, note, 1.72 if k in (1,4,7,10,13) else 2., power, .066 if k in (0,5,8,11,13) else .18)
    harmony = [
        (0, [42,49,57,61,68]), (2,[40,47,56,61,66]),
        (4, [38,45,54,61,64]), (6,[37,45,52,59,64]),
        (8, [40,47,54,57,64]), (9.25,[40,47,52,56,64]),
        (10,[42,49,57,61,68]), (12,[40,49,57,61,69]),
        (14,[38,45,54,61,66]), (16,[35,47,54,61,62]),
        (18,[45,49,54,61,64]), (20,[40,47,54,57,66]),
        (21,[40,47,52,56,64]), (22,[38,45,54,61,64]),
        (24,[40,47,54,59,66]), (25,[40,47,56,59,64]),
        (26,[45,52,57,61,71]), (28,[42,49,57,61,68]), (30,[42,49,57,61,66])]
    swell = [(0,.0),(.12,.67),(.86,.47),(1.78,.58),(2.21,.52),(3.43,.73),(3.81,.0),
             (4,.0),(4.6,.094),(5.74,.146),(6.1,.125),(7.57,.21),(8,.21),(8.86,.36),
             (9.64,.73),(9.9,.09),(10.02,.69),(10.8,.48),(11.73,.68),(12.21,.53),
             (13.61,.74),(14.37,.49),(15.51,.78),(15.86,.075),(16.13,.63),
             (16.78,.48),(17.85,.68),(18.24,.52),(19.67,.75),(20.11,.70),
             (21.45,.91),(21.86,.06),(22.19,.83),(23.22,.65),(24,.80),(24.37,.72),
             (25.74,.94),(26.1,.88),(27.2,.70),(27.91,.16),(28.48,.11),(30.24,.067),(31.9,0)]
    for index, (strength, position) in enumerate([(.123,.1),(.106,-.23),(.113,.26),(.100,-.48),(.083,.38)]):
        orchestra([(beat,chord[index]) for beat,chord in harmony],swell,'strings',
                  strength,position,5,.43)
    horns = [(0,49),(2,47),(3.5,47),(9.5,52),(10,54),(11,56),(11.5,57),(12,61),(13,59),
             (13.5,57),(14,54),(15,52),(16,47),(17,49),(17.5,50),(18,54),(19,57),
             (20,59),(21,56),(22,57),(23,61),(23.5,62),(24,64),(25,59),(26,61),(27,59),(27.5,57)]
    horn_env = [(0,0),(.089,.78),(.68,.51),(1.83,.62),(2.67,.31),(3.68,.54),(3.84,0),
                (9.41,0),(9.83,.19),(10.08,.88),(10.74,.59),(11.65,.71),(12.16,.87),
                (12.81,.58),(13.77,.68),(14.26,.71),(15.47,.58),(15.84,.03),
                (16.1,.71),(16.7,.46),(17.89,.65),(18.09,.73),(19.2,.61),(20.82,.79),
                (21.45,.86),(21.82,.03),(22.18,.79),(23.56,.74),(24.38,.84),(25.8,.92),
                (26.12,.96),(27.2,.64),(28.21,0)]
    orchestra(horns,horn_env,'horn',.157,-.08,4,.45)
    orchestra([(u,n-12) for u,n in horns],horn_env,'horn',.108,.08,3,.23)
    choir = [(8,64),(10,66),(12,69),(14,66),(16,62),(18,64),(20,66),(21,64),(22,66),
             (23,69),(24,71),(25,68),(26,69),(27.5,64),(28,66)]
    orchestra(choir, [(8,0),(9.7,.23),(10,.55),(11.8,.42),(13.3,.65),(15.15,.51),
                (15.8,.08),(16.6,.31),(19.4,.46),(21.48,.79),(21.88,.09),
                (22.73,.8),(24.98,.73),(26.6,.93),(28.27,.13),(30.62,0)],'choir',.096,.09,6,.76)
    melody = [
        (.015,73,.264),(1.04,68,.144),(1.53,69,.169),(2.03,73,.210),(3.01,71,.143),
        (4.03,73,.182),(5.02,68,.119),(5.51,69,.132),(6.02,76,.185),(7.01,73,.151),(7.49,71,.100),
        (8.,69,.155),(8.75,68,.105),(9.25,64,.098),
        (10.02,73,.217),(11.01,68,.120),(11.51,69,.167),(12.03,76,.23),
        (13.04,73,.157),(13.53,71,.123),(14.01,69,.184),(15.02,66,.126),
        (16.03,71,.169),(17.02,66,.128),(17.5,69,.118),(18.01,73,.189),(19.03,69,.138),
        (20.01,71,.185),(21.,68,.125),(22.02,73,.255),(23.02,76,.169),(23.52,78,.195),
        (24.05,80,.22),(25,76,.140),(25.54,71,.152),(26.02,73,.25),(27.04,71,.141),(27.52,69,.146),
        (28.04,73,.163),(29.06,68,.104),(29.58,69,.122),(30.22,66,.132)]
    for t,n,level in melody:
        key(t,n,level*1.072,(n-72)*.033,space=.48 if t>=28 else .56)
    for beat,n,vol in [(0,54,.20),(0,61,.139),(2,59,.13),(4,54,.124),(6,52,.121),(8,52,.13),
                        (10,54,.18),(12,57,.145),(14,54,.131),(16,50,.18),(18,54,.155),
                        (20,52,.17),(22,54,.2),(24,56,.16),(26,57,.2),(28,54,.144),(30.2,49,.062)]:
        key(beat+.005,n,vol,-.28,hard=.32)
    for t,n,level in [(0.,85,.065),(4.01,85,.107),(5.51,81,.056),(6.02,88,.073),
                      (7.03,85,.064),(8.02,81,.060),(10,85,.056),(12,88,.048),(22,85,.068),
                      (24,92,.042),(26,85,.066),(28.05,85,.043),(30.22,78,.029)]:
        chime(t,n,level,.31)
    for bar,root in enumerate(bass[:14]):
        if bar < 3:
            continue
        strength = [.0,.0,.0,.020,.050,.086,.084,.085,.159,.177,.183,.114,.119,.066][bar]
        a, b, c, d, e = next(chord for beat,chord in harmony if beat==bar*2)
        for j, note in enumerate([a, b, c, d, b, a, c, b]):
            t = 2*bar+j*.25
            if bar in (4,7,10,13) and j==7:
                continue
            gain = strength * [1,.48,.70,.77,.65,.89,.68,.45][j]
            bow_pluck(t+rng.uniform(-.008,.008),note,gain,rng.uniform(-.25,.25))
            bow_pluck(t+.014,note+12,gain*.58,rng.uniform(-.66,.66),.089)


# Phase-connected sub drop, tuned drum modes, membrane strike and distant boom.
def hit(start, root, level=1, weight=1):
    t = seconds(2.9)
    f = hz(root)
    phase = t*f + 10*(1-np.exp(-t*6)) + 1.45*(1-np.exp(-t*77))
    sub = (sine(phase) + .34*sine(2*phase) + .15*sine(3*phase+.09)) * np.exp(-t*2.98)
    drum = np.zeros_like(t)
    for k,a,d in [(1,.89,2.35),(1.515,.43,3.5),(2.121,.32,4.85),(2.53,.31,6.61),
                   (3.208,.20,8.1),(4.021,.18,10.12),(6.11,.11,16.2)]:
        drum += a*sine(k*(t*f*2+1.88*(1-np.exp(-t*11)))+.03)*np.exp(-t*d)
    attack = .20*color(t,130,990)*np.exp(-t*19) + .095*color(t,700,5050)*np.exp(-t*33)
    env = smooth(t/.005)*smooth((2.9-t)/.60)
    put(start, np.tanh(1.27*sub)*env, level*.43*weight,0,.064)
    put(start, np.tanh(.89*drum+attack)*env, level*.39,.034,.40)
    for p in (-.71,.71):
        rumble = color(t,67,300)*.089+color(t,335,1660)*.033
        put(start+.023,rumble*np.exp(-t*2.96)*smooth(t/.049)*env,level,p,.33)


def passby(peak, before, after, level, direction=1, high=1.):
    """A sweep through several noisy bands with a brief Doppler whistle."""
    t = seconds(before+after)-before
    prox = np.where(t<0,t/before,t/after)
    whoosh = np.maximum(0.,1-abs(prox))**2.18
    x = color(t,75,289)*.61 + color(t,282,890)*.29
    x += high*(.17*color(t,1610,6400) + .115*color(t,7800,16600))*whoosh
    x += .24*sine(np.cumsum(227-109*np.tanh(5*t))/SR)*whoosh
    put(peak-before,x*whoosh,level,direction*.87*np.tanh(4*prox),.27)


def sea():
    # Breakers arrive with a low rolling thud. The hiss reaches the shore later.
    for side in (-.87,.87):
        t = timeline
        wind = color(t,74,270)*.66+color(t,384,1600)*.25+color(t,3800,7000)*.067
        wind *= 1+.20*sine(.89*t+side)+.21*sine(.31*t+.24*side)
        env = curve(t,(0,.31),(.3,.64),(2.36,.33),(3.68,.69),(4,.02),(9,.0),
                    (12,.10),(14,.03),(15.5,.05),(16.01,.65),(16.65,.38),(18.91,.72),
                    (20,.40),(21.38,.84),(21.94,.08),(22.4,.33),(25,.52),(27.7,.54),(31.65,0))
        put(0,wind*env,.062,side,.21)
    for at,duration,level in [(-1.1,3.,.043),(1.52,2.50,.039),(15.9,2.55,.027),(21.94,3.56,.048),
                              (24.70,2.52,.041),(26.03,3.67,.055),(28.45,3.47,.037)]:
        t = seconds(duration)
        for p in (-.92,.92):
            surf = color(t,110,412)*.71*smooth(t/.088)*np.exp(-t*.99)
            spray = color(t,345,1730)*.72 + color(t,1900,8420)*.31
            ripple = 1 + .143*sine(1.46*t+p*.31)+.16*sine(3.1*t+p)+.053*sine(7.4*t+p)
            surf += spray*ripple*smooth(t/.56)*np.exp(-t*.64)
            put(at+.085*p,surf*smooth((duration-t)/.67),level,p,.19)


def crystals():
    # Small resonators in a spinning stream. Density and angular speed increase.
    for j in range(475):
        u = (j/475)**.74
        at = 3.93+5.88*u+rng.uniform(-.033,.033)
        size = rng.uniform(.018,.126)
        t = seconds(size)
        f = hz(rng.choice([73,76,78,81,83,85,88,90,93,95,97])+rng.choice([0,12,12,24]))
        x = .64*sine(f*t) + .26*sine(1.38*f*t) + .41*rng.standard_normal(t.size)
        p = .85*sine(1.12*u+1.6*u*u)+rng.uniform(-.13,.13)
        amp = rng.uniform(.009,.043)*(.62+.35*sine(4*u+.07)+.4*u)
        put(at, x*np.exp(-t*6/size)*smooth(t/.0011)*smooth((size-t)/.008), amp,p,.55)
    for j,note in enumerate([73,78,81,85,80,76,71,76,80,83,88,85,83,78,76,71,76,80]):
        t = 4+j/3
        chime(t+rng.uniform(.017,.05),note,rng.uniform(.007,.033),.69*sine(.113*j),.81)
    for p in (-.78,.78):
        t = seconds(6.27)
        x = color(t,273,760)*.49 + color(t,1320,5910)*.24 + color(t,7200,13820)*.134
        whoosh = (.53+.21*sine(t*.73+p*.25) + .11*sine(.44*t+p*.58))
        env = curve(t,(0,0),(.60,.70),(2.48,.47),(4,.69),(5.88,1.52),(6.27,0))
        put(3.81,x*whoosh*env,.039,p,.37)


def design():
    sea()
    crystals()
    for at,n,level,sub in [(0,30,.89,1),(2,28,.36,.71),(8,28,.34,.77),(9,28,.29,.63),
              (10,30,.99,1),(11.5,30,.34,.75),(12,28,.61,.87),(13.5,28,.33,.76),(14,26,.70,1),
              (15,26,.38,.83),(16,35,.95,.96),(16.75,35,.39,.56),(17.5,35,.51,.78),(18,33,.71,.86),
              (19,33,.34,.68),(19.5,33,.35,.65),(20,28,.76,.96),(20.75,28,.42,.78),(21,28,.38,.68),
              (22,26,1.,1.09),(23.5,26,.36,.68),(24,28,.70,.82),(25,28,.38,.68),(26,33,1.08,1.0)]:
        hit(at,n,level,sub)
    for args in [(0,.44,1.63,.094,-1,.98),(3.77,1.08,.31,.116,1,.99),(4,.18,1.1,.038,-1,1.65),
                 (6.8,1,.54,.042,-1,.91),(8.10,.6,.69,.054,1,1.26),(9.785,1.66,.18,.061,-1,.72),
                 (10.12,.29,1.86,.087,1,.77),(11.45,.62,.43,.082,-1,1.08),
                 (13.69,.72,.65,.072,1,.83),(15.69,1.23,.27,.121,-1,.78),
                 (16.1,.22,1.7,.113,1,.81),(17.62,.54,.71,.133,-1,.81),(19.17,.57,.57,.11,1,.85),
                 (21.49,1.43,.250,.134,1,.69),(22.08,.18,1.62,.099,-1,1.06),
                 (25.8,1.56,.21,.039,1,.89),(26,.25,1.63,.062,-1,1.03),(27.94,.90,1.64,.082,1,.53)]:
        passby(*args)
    for end,duration,gain in [(3.91,1.23,.047),(9.86,2.11,.052),(15.86,1.06,.045),
                              (21.63,2.04,.068),(25.97,2.28,.053)]:
        t = seconds(duration)
        freq = 92.5*2**(2.9*t/duration)
        phase = np.cumsum(freq)/SR
        breath = color(t,490,2240)*.31 + color(t,2790,10100)*.245
        rise = breath + .33*sine(phase) + .19*sine(phase*2.01) + .09*sine(phase*4.02)
        put(end-duration,rise*(t/duration)**2.5*smooth((duration-t)/.09),gain,-.06,.48)
    for at,amp in [(0,.032),(10,.024),(16,.028),(22,.038),(26,.041)]:
        for p in (-.79,.79):
            t = seconds(2.50)
            splash = color(t,5300,15100)*.59+color(t,1190,3700)*.35
            put(at,splash*smooth(t/.039)*np.exp(-t*1.83)*smooth((2.5-t)/.5),amp,p,.42)


def theatre():
    """Tuned frame drum with a short flammed skin strike; bowed ice tails."""
    accents = [(0,.86),(10,.93),(11.49,.33),(12,.59),(14,.54),(16,1.),(16.743,.57),
               (17.239,.26),(17.51,.58),(18,.95),(18.74,.35),(19,.47),(19.5,.56),
               (20,.91),(20.49,.41),(20.753,.52),(21.005,.71),(21.255,.36),
               (22,1.09),(24,.79),(26,1.23)]
    for start, weight in accents:
        # Overtones are inharmonic. A short pitch sweep follows membrane tension.
        t = seconds(1.34)
        pitch = rng.uniform(107,136)
        y = np.zeros_like(t)
        for ratio,gain,decay in [(1,1,.20),(1.591,.67,.19),(2.123,.38,.19),(2.91,.39,.14),
                                 (3.654,.36,.12),(4.97,.24,.11),(6.311,.22,.075),(8.03,.18,.064)]:
            phase = (pitch*t+1.33*(1-np.exp(-t*26))+ .33*(1-np.exp(-t*163)))*ratio
            y += gain*sine(phase+rng.uniform(.0,.11))*np.exp(-t/decay)
        stick = color(t,620,4780)*np.exp(-t*62) + .38*color(t,2200,11900)*np.exp(-t*119)
        rough = .46*color(t,309,2900)*np.exp(-t*13)
        z = np.tanh(.69*y)*.228 + .154*stick + rough*.173
        z *= smooth(t/.0026)*smooth((1.34-t)/.15)
        p = rng.uniform(-.30,.30)
        put(start, z, weight,p,.68)
        put(start+.026,z,weight*.25,-p,.70)
    for start, pitch, duration, gain, backwards in [
        (3.91,85,1.2,.046,True),(9.87,81,1.86,.061,True),(9.89,85,2.68,.084,True),
        (10,85,1.73,.030,False),(15.78,83,1.1,.042,True),(16,83,2.6,.038,False),
        (21.66,80,1.4,.050,True),(22,85,3.16,.049,False),(25.98,88,2.18,.048,True),
        (26.,85,2.84,.043,False),(26.04,81,3.75,.044,False)]:
        t = seconds(duration)
        f = hz(pitch)
        for side in (-.80,.80):
            y = np.zeros_like(t)
            for ratio, strength in [(1,.70),(2.002,.47),(3.027,.33),(4.123,.29),(6.02,.13),(7.03,.10)]:
                y += strength*sine(t*f*ratio*rng.uniform(.997,1.003)+rng.random())
            y *= .66+.28*sine(3.05*t+rng.random())+.27*sine(.87*t+.23*side)
            y += color(t,2900,10500)*.23
            y *= smooth(t/.03)*np.exp(-t*2.6/duration)*smooth((duration-t)/.46)
            put(start-duration if backwards else start, y[::-1] if backwards else y, gain,side,.77)


def room():
    # Broad early reflections and diffuse late energy with shorter treble RT60.
    wet = np.zeros_like(send)
    for ear in range(2):
        source = .60*send[:,ear]+.40*send[:,1-ear]
        for dt,level in [(21,.17),(34,.14),(53,-.118),(69,.107),(81,.084),(104,-.076)]:
            delay = int((dt+rng.uniform(-3.5,3.5))*.001*SR)
            wet[delay:,ear] += source[:-delay]*level
        t = seconds(4.25)
        haze = (color(t,170,960,2)*np.exp(-t*1.87)+color(t,976,3890,2)*.71*np.exp(-t*2.01)
                    +color(t,4300,11400,2)*.43*np.exp(-t*3.99))
        haze *= smooth((t-.031)/.044)
        haze /= np.sqrt(np.sum(haze*haze))
        wet[:,ear] += signal.oaconvolve(source,haze)[:N]*.80
    return filt(filt(wet,112,'highpass'),9950)


def loudness(stereo):
    # BS.1770 K weighting coefficients for 48 kHz with two-stage gating.
    sections = [[1.53512485958697,-2.69169618940638,1.19839281085285,1,-1.69065929318241,.73248077421585],
                [1,-2,1,1,-1.99004745483398,.99007225036621]]
    z = signal.sosfilt(np.array(sections),stereo,axis=0)
    power = np.sum(z*z, axis=1).reshape(-1,SR//10).mean(axis=1)
    windows = np.convolve(power,np.ones(4)/4,'valid')
    active = windows[windows>10**((-70+.691)/10)]
    relative = max(10**((-70+.691)/10),.1*active.mean())
    return 10*np.log10(np.mean(windows[windows>relative]))-.691


def master(x):
    for cut, duration, depth in [(4,.25,.78),(10,.135,.64),(16,.141,.59),(22,.341,.91),(26,.128,.43),(28,.145,.52)]:
        g = curve(timeline,(cut-duration,1.),(cut-.045,1.-depth),(cut-.006,1.-depth),(cut,1.))
        x *= g[:,None]
    x = filt(x,23,'highpass',3)
    x += .275*filt(x,[1600,12500],'bandpass')
    x -= .074*filt(x,[190,380],'bandpass')
    # Give the bass a stable, centred image for phone downmix and headphones.
    low_side = filt((x[:,0]-x[:,1])*.5,126)
    x[:,0] -= low_side
    x[:,1] += low_side
    x = np.tanh(x*.86)/.86
    x *= (smooth(timeline/.005)*smooth((DURATION-timeline)/1.05))[:,None]
    target = -14.65
    x *= 10**((target-loudness(x))/20)
    for _ in range(3):
        peak = ndimage.maximum_filter1d(np.abs(x).max(axis=1),size=1061)
        req = np.clip(.785/np.maximum(peak,.001), .05, 1)
        prior = ndimage.minimum_filter1d(req,size=2451,origin=1210)
        env = np.minimum(req,.39+.61*prior)
        env = ndimage.uniform_filter1d(env,size=413)
        env = ndimage.uniform_filter1d(env,size=345)
        x *= env[:,None]
        x *= 10**((target-loudness(x))/20)
    print(f'Final stereo mix: {loudness(x):.2f} LUFS, {20*np.log10(np.max(np.abs(x))):.2f} dBFS sample peak')
    return x


def write(path, x):
    """Interleaved little-endian PCM24 with triangular dither."""
    noise = rng.uniform(-.5,.5,x.shape)+rng.uniform(-.5,.5,x.shape)
    pcm = np.rint(8388607*np.clip(x,-.999999,.999999)+noise).astype('<i4')
    with wave.open(str(path),'wb') as output:
        output.setparams((2,3,SR,N,'NONE','not compressed'))
        output.writeframes(np.ascontiguousarray(pcm).view(np.uint8).reshape(-1,4)[:,:3].tobytes())


if __name__ == '__main__':
    music()
    design()
    theatre()
    write(Path(__file__).with_name('score.wav'),master(dry+room()))
