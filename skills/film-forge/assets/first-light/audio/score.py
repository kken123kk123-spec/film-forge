#!/usr/bin/env python3
"""山湖初醒  ·  First Light

Original music and sound design, 12 bars of 6/8, dotted quarter = 48.
Run python3 score.py to create a 30.000 s PCM24 master next to the script.
Requires NumPy and SciPy. All strings, keys, bell resonances, wildlife
and reflections are synthesized here without samples or network access.
The four cuts at 20, 21.25, 22.5 and 23.75 land on dotted quarters.
The field layer follows the water, right-hand wall, lift and night sky.
"""
from pathlib import Path
import wave

import numpy as np
from scipy import ndimage, signal

SR = 48000
DURATION = 30
N = SR * DURATION
TAU = 2 * np.pi
rng = np.random.default_rng(8720225)
dry = np.zeros((N, 2))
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
    """Constant-power panning and a separate stereo send to the valley."""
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


def piano(start, note, level, length=3.0, touch=.60):
    """A soft grand. Each stretched partial has its own decay, beating,
    strike point and transfer from the centre string to the unisons.
    """
    t = seconds(length)
    f = hz(note)
    # Sympathetic modes decay slowly as the transverse strike dies away.
    brightness = np.clip(.60 + .61*touch + rng.normal(0,.029), .61,1.35)
    bend = .000165*(f/290)**1.48 + .000103*(97/f)**1.48
    strike = rng.uniform(.135,.145)
    detune = rng.uniform(.00079,.00115)
    tone = np.zeros_like(t)
    for k in range(1, min(19, int(9800/f)+1)):
        partial = f*k*np.sqrt(1+bend*(k*k-1))
        amp = np.sin(np.pi*k*strike)/(np.sin(np.pi*strike)*k**1.48)
        amp *= (1.17-.22*np.exp(-((partial-970)/350)**2))
        amp *= rng.uniform(.89,1.04)/(1+(partial/(1950*brightness))**1.52)
        if k == 1 and note < 49:
            amp *= .81
        if k == 2 and note >= 69:
            amp *= .72
        if k >= 3:
            amp *= brightness**1.35
        decay = 1.91*(375/f)**.43 / (1+.113*(k-1)**1.4)
        envelope = .58*np.exp(-t*2.72/decay) + .42*np.exp(-t*.66/decay)
        beat = .59 + .41*np.cos(TAU*partial*t*detune+.04*k)
        phase = partial*t + .008*k*(1-np.exp(-t*42)) + rng.uniform(-.055,.055)
        tone += amp*envelope*beat*sine(phase)
    # Felt and the resonant board are most audible under a light strike.
    hammer = color(t, 270, 2700, 3)*np.exp(-t*87)*(.062+.095*touch)
    board = .103*(sine(103*t)+.66*sine(173*t)+.34*sine(228*t))*np.exp(-t*27)
    attack = 1-np.exp(-t*(400+180*touch))
    off = min(length*.36,.78)
    tone = (tone+hammer+board)*attack*smooth((length-t)/off)
    pos = np.clip((note-65)*.018,-.38,.40)
    put(start, tone, level, pos, .51)
    # A short cross-feed, like a second microphone at the open lid.
    put(start+.0093, filt(tone, 3400), level*.114, -.78*pos, .46)


def glass(start, note, level, pan):
    """A water-softened bell, touched once at each change in the landscape."""
    t = seconds(3.4)
    y = np.zeros_like(t)
    for r,a,life in [(1,.93,.92),(1.0019,.37,1.08),(2.005,.35,.44),
                     (2.762,.128,.24),(3.011,.18,.35),(4.111,.10,.128),(6.37,.036,.085)]:
        y += a*sine(hz(note)*r*t+.11)*np.exp(-t/life)
    y += color(t, 1120, 4700)*np.exp(-t*148)*.11
    put(start,y*(1-np.exp(-t*490))*smooth((3.4-t)/.36),level,pan,.83)


def pluck(start, note, level, pan):
    """Quiet harp arpeggios. Pluck position suppresses every sixth mode."""
    length = rng.uniform(1.1,1.5)
    t = seconds(length)
    f = hz(note)
    point = rng.uniform(.148,.190)
    y = np.zeros_like(t)
    for k in range(1,10):
        a = np.sin(np.pi*k*point)/(np.sin(np.pi*point)*k**1.86)
        y += a*sine(f*k*t*(1+.000018*k*k)+.033*k)*np.exp(-t*(1.7+.30*k**1.68))
    y += .049*color(t, 350, 2900)*np.exp(-t*52)
    put(start, y*smooth(t/.012)*smooth((length-t)/.36),level,pan,.58)


def players_table(note, family, n=4096):
    """Two band-limited bow positions per player, one near the fingerboard."""
    f = hz(note)
    k = np.arange(1, min(int(8900/f), 90)+1)
    u = k*f
    formants = {
        'bass': [(92,31,.48),(197,76,.61),(487,158,.61),(1210,450,.56)],
        'cello': [(182,67,.67),(305,74,.56),(522,130,.31),(1650,471,.66)],
        'viola': [(247,80,.60),(408,85,.46),(820,210,.43),(1960,520,.97)],
        'violin': [(468,110,.70),(710,156,.56),(1170,196,.43),(2630,612,1.14)]
    }
    texture = .62
    for centre, width, vol in formants[family]:
        texture += vol*np.exp(-((u-centre*rng.uniform(.96,1.04))/width)**2)
    a = k**(-.99) * texture * rng.uniform(.72,1.21,k.size)
    bright = a / (1 + (u/4090)**3.16)
    soft = a / (1 + (u/1310)**2.57) / k**.21
    phase = rng.uniform(0, TAU, k.size)
    tables = []
    for weights in (soft, bright):
        s = np.zeros(n//2+1, dtype=complex)
        s[k] = weights * np.exp(1j*phase)
        x = np.fft.irfft(s)
        tables.append(x / max(np.std(x), .000001) * .70)
    return tables


def strings(notes, swells, family, strength, pan, players, spread):
    """A chamber section. The players breathe and change bow together,
    but have independent intonation, vibrato, dynamics and timing.
    """
    anchor = notes[0][0]
    t = seconds(swells[-1][0]-anchor) + anchor
    pitch_centre = np.mean([n for u,n in notes])
    depth = {'violin':.148,'viola':.119,'cello':.100,'bass':.043}[family]
    for p in range(players):
        place = np.clip(pan+spread*(2*(p+.5)/players-1)+rng.normal(0,.048),-.90,.90)
        f = np.full_like(t, notes[0][1], dtype=np.float32)
        bow = np.ones_like(f)
        for beat, pitch in notes[1:]:
            change = beat-anchor+rng.normal(0,.025)
            a = int((change-.052)*SR)
            b = a + int(rng.uniform(.064,.123)*SR)
            a, b = max(0,a), min(b,len(t))
            if a < b:
                z = smooth(np.linspace(0,1,b-a))
                step = pitch-f[a]
                f[a:b] += step*z
                f[b:] = pitch
                a = max(0, a-int(.077*SR))
                b = min(len(t), b+int(.135*SR))
                rebow = np.sin(np.linspace(0,np.pi,b-a))**2
                amount = rng.uniform(.16,.31) if abs(step)<3 else rng.uniform(.48,.72)
                bow[a:b] *= 1-amount*rebow
        env = curve(t,*swells)*bow
        knots = np.arange(t[0]-.50,t[-1]+.66,.153)
        pitch_var = np.interp(t,knots,rng.normal(0,.053,len(knots)))
        vibrato = sine(rng.uniform(4.63,5.81)*t+.085*sine(.68*t+rng.random())+rng.random())
        dev = rng.normal(0,.050)+pitch_var+depth*vibrato*(.42+.56*env)
        phase = (np.cumsum(hz(f.astype(float)+dev))/SR+rng.random())*4096 % 4096
        index = phase.astype(np.int32)
        frac = phase-index
        n = (index+1) & 4095
        soft,bright = players_table(pitch_centre,family)
        def read(a):
            return a[index]*(1-frac) + a[n]*frac
        tilt = np.clip(.086+.79*env,0,1)
        tone = read(soft)*(1-tilt)+read(bright)*tilt
        tone += .027*color(t,1190,5300)*(.64+.36*env)
        width = np.interp(t,knots,rng.uniform(.87,1.13,len(knots)))
        put(anchor+rng.uniform(-.010,.015),tone*width*env,strength/np.sqrt(players),
            place,.58 if family!='bass' else .30)


def keys():
    # The opening A–D–E–F#–D question returns at the shoreline.
    # Each row begins a bar, each position counts eighth notes.
    melody = [
        [(0,69,.94),(2,74,.83),(3,76,.92),(4.15,78,.56),(5,74,.71)],
        [(0,71,.86),(3,69,.71),(5,66,.48)],
        [(0,74,.93),(2,78,.77),(3,81,.83),(5,78,.58)],
        [(0,76,.88),(3,74,.69),(4.5,73,.53),(5,69,.49)],
        [(0,67,.80),(2,71,.69),(3,74,.83),(4.16,76,.55),(5,71,.61)],
        [(0,74,.72),(3,73,.55),(5,69,.23)],
        [(0,71,.65),(2,74,.32),(3,78,.85),(4.18,81,.76),(5,78,.64)],
        [(0,76,.70),(3,74,.68),(5,69,.15)],
        [(0,71,1.10),(2,79,.69),(3,78,1.02),(4.5,76,.58),(5,74,.53)],
        [(0,74,1.02),(2,73,.56),(3,71,.95),(4.5,69,.44)],
        [(0,69,.90),(2,74,.75),(3,76,.79),(4.15,78,.41)],
        [(0,74,.65)]]
    eighth = 2.5/6
    for bar, line in enumerate(melody):
        for beat, note, force in line:
            at = bar*2.5 + beat*eighth + rng.uniform(.010,.047)
            sustain = 2.11 if beat<3 else 1.44
            if bar > 9:
                sustain = 3.5
                at += beat*.016
            piano(at,note,.209*force,sustain,force*.80)
    # Open voicings. Only wide intervals are doubled below middle C.
    bass = [
        (38,45,54,64),(31,43,50,59),(35,42,50,57),(33,45,54,61),
        (28,40,47,55),(33,45,52,62),(31,43,50,59),(30,42,50,57),
        (28,40,47,55),(33,45,52,61),(26,38,45,54),(38,45,54,64)]
    for i, notes in enumerate(bass):
        intensity = [.95,.81,.84,.68,.73,.66,.77,.88,1.04,.95,.99,.43][i]
        for j,(n,force) in enumerate(zip(notes,[.16,.126,.102,.081])):
            at = i*2.5+.008+[0,.029,.052,.095][j]+rng.uniform(-.005,.005)
            if i == 11 and j == 0:
                continue
            if i == 10 and j == 3:
                piano(at+.063,62,.104,4.5,.45)
            piano(at,n,force*intensity,2.94 if i<10 else 4.5,.32+.15*intensity)
    for at,n,gain in [(1.71,57,.060),(3.77,54,.073),(4.19,62,.062),(6.27,62,.066),
                      (8.36,57,.061),(9.19,64,.055),(11.26,59,.073),(13.77,57,.088),
                      (14.20,61,.047),(16.28,62,.078),(18.77,57,.043),(21.26,59,.095),
                      (23.37,57,.068),(23.77,64,.060),(26.28,57,.078)]:
        piano(at,n,gain,1.94,.44)
    # A small arpeggiated current gathers under the flight across the lake.
    ripples = [
        (5, [45,52,57,64,61,57],.046),
        (6, [43,50,54,59,62,69,66,62,59,66,62,54],.060),
        (7, [42,50,54,57,62,66,69,66,62,57,62,54],.045),
        (8, [40,47,52,55,59,64,67,64,59,62,59,55],.069),
        (9, [45,52,57,62,61,57,64,61,57],.055)]
    for bar, line, strength in ripples:
        gap = eighth if bar==5 else eighth*.5
        for j, note in enumerate(line):
            weight = [1,.57,.62,.85,.49,.68][j%6]
            pluck(bar*2.5+j*gap+rng.uniform(.004,.025), note,
                  strength*weight, -.43+.64*(note-40)/31)
    for at,n,gain,p in [(2.5,83,.037,-.34),(5,86,.029,.43),(7.5,88,.021,-.26),
                        (10,79,.036,.32),(12.5,86,.025,-.36),(15,83,.006,.43),
                        (25,81,.026,.05),(27.5,86,.019,-.21)]:
        glass(at-.003,n,gain*1.43,p)


def chamber():
    # Dadd9 | Gmaj7 | Bm7 | Dmaj9/A | Em7 | Asus4–A |
    # Gmaj9 | D/F# | Em9 | Asus4–A | Dadd9 | D.
    chord = [
        (0,   38,45,54,62,64), (2.5,31,43,50,59,66),
        (5,   35,42,50,57,66), (7.5,33,45,54,61,64),
        (10,  28,40,47,55,62), (12.5,33,45,52,57,62),
        (13.75,33,45,52,57,61), (15,31,43,50,59,66),
        (17.5,30,42,50,57,64), (18.75,30,42,50,57,62),
        (20,  28,40,47,55,62), (22.5,33,45,52,57,62),
        (23.34,33,45,52,57,61), (25,26,38,45,54,62),
        (26.25,26,38,45,54,64), (27.5,26,38,45,54,62)]
    dynamics = [(0,0),(.27,.36),(1.12,.32),(2.11,.45),(2.68,.26),
                (4.48,.42),(5.30,.36),(6.74,.55),(7.77,.38),(9.58,.49),
                (10.42,.32),(11.36,.48),(12.12,.26),(12.82,.27),(13.89,.42),
                (14.77,.61),(15.32,.42),(15.79,.31),(16.24,.57),(16.92,.94),
                (17.77,.62),(18.63,.37),(19.19,.18),(19.49,.21),(19.91,.58),
                (20.32,.93),(21.15,.72),(21.48,.83),(22.39,.60),(22.70,.81),
                (23.55,.56),(23.89,.69),(24.76,.30),(25.21,.69),
                (26.30,.57),(27.61,.30),(28.80,.11),(29.75,0)]
    for j,(family,level,pan,count,spread) in enumerate([
        ('bass',.123,.06,3,.25),('cello',.107,.25,5,.48),
        ('cello',.082,-.15,4,.47),('viola',.083,.22,5,.49),
        ('violin',.080,-.31,6,.54)]):
        strings([(line[0],line[j+1]) for line in chord],dynamics,family,level,pan,count,spread)
    # A long line over the last four scene changes, ending on the tonic.
    strings([(9.82,67),(11.24,71),(12.50,69),(13.75,64),(15,66),(15.84,69),
             (16.26,74),(17.50,73),(18.75,74),(20,71),(20.84,76),(21.25,74),
             (22.50,69),(23.34,73),(23.78,71),(24.39,69),(25,66),(26.26,69),
             (27.5,74)],
            [(9.82,0),(11.32,.24),(12.17,.11),(13.80,.21),(14.71,.39),
             (15.77,.18),(16.24,.55),(16.91,.99),(17.8,.62),(18.63,.34),
             (19.27,.08),(19.56,.11),(20.12,.82),(20.72,.65),(21.27,.82),
             (22.37,.51),(22.65,.66),(23.83,.54),(24.80,.17),(25.40,.45),
             (26.8,.32),(27.5,.19),(28.93,0)],'violin',.118,-.10,7,.73)


def bird(at, pan, notes, strength):
    """A distant thrush phrase made from short, breath-shaped glissandi."""
    for offset,length,f0,f1,f2,trill in notes:
        t = seconds(length)
        u = t/length
        pitch = f0*(1-u)**2 + 2*f1*u*(1-u) + f2*u*u
        phase = np.cumsum(pitch*(1+.012*sine(t*26+rng.random())))/SR
        y = sine(phase)+.16*sine(2*phase+.18)+.049*sine(3*phase+.32)
        y += .059*color(t,1640,6310)
        if trill:
            y *= .5+.5*sine(trill*t)
        y *= smooth(u/.16)*smooth((1-u)/.38)*(.82+.18*sine(.8*u+.13))
        put(at+offset,y,strength,pan,.89)
        put(at+offset+.154,filt(y,2870),strength*.23,-pan*.57,.92)


def water(at, duration, strength, pan, ocean=False):
    """Shallow wavelets. Individually pitched bubbles lift in pitch as they
    rise. A spreading broadband wash arrives a fraction after the crest.
    """
    t = seconds(duration)
    splash = color(t,115,408)*.56+color(t,536,1640)*.29
    wash = color(t,465,2910)*.46+color(t,3090,8940)*.17
    ripple = 1+.19*sine(1.39*t+pan*.28)+.15*sine(3.98*t+pan)+.07*sine(8.82*t+pan)
    splash *= smooth(t/(duration*.048))*np.exp(-t*4.7/duration)
    wash *= smooth(t/(duration*.26))*np.exp(-t*2.69/duration)*ripple
    put(at,(splash+wash)*smooth((duration-t)/.38),strength,pan,.20)
    if ocean:
        return
    for _ in range(round(duration*72)):
        dt = duration*rng.beta(1.87,4.68)
        length = rng.uniform(.019,.123)
        t = seconds(length)
        u = t/length
        f = np.exp(rng.uniform(np.log(345),np.log(4100)))
        z = sine(f*t*(1+rng.uniform(.012,.16)*u))
        z += .41*rng.standard_normal(t.size)
        z *= smooth(u/.068)*np.exp(-u*6)*smooth((1-u)/.20)
        p = np.clip(pan+rng.uniform(-.21,.21),-.96,.96)
        put(at+dt,z,strength*rng.uniform(.17,1.1)*(610/f)**.23,p,.25)


def outdoors():
    t = timeline
    # The quiet air never stops. Three slightly different bands of movement
    # evoke the shore, the trees, and finally dry wind crossing the dunes.
    for p in (-.90,.90):
        breeze = color(t,87,283)*.61 + color(t,327,1090)*.33 + color(t,1490,6240)*.12
        breeze *= 1+.26*sine(.56*t+p*.32)+.19*sine(.33*t+p*.36)+.09*sine(1.44*t+p)
        motion = curve(t,(0,.48),(1.4,.29),(2.5,.40),(4.91,.65),(6.2,.38),(8.1,.64),
                       (9.8,.37),(11.4,.59),(12.1,.21),(13.2,.26),(14.85,.35),
                       (15.5,.24),(17.1,.47),(18.81,.14),(19.27,.086),(20.39,.65),
                       (21.9,.45),(23,.29),
                       (24.83,.20),(26.6,.39),(28.66,.60),(30,0))
        put(0,breeze*motion,.019,p,.16)
        leaves = color(t,240,730)*.42+color(t,890,3470)*.41+color(t,4100,7200)*.19
        pulse = np.interp(t,np.linspace(0,DURATION,1001),rng.uniform(.65,1.36,1001))
        leaves *= pulse*(1+.18*sine(t*4.67+p)+.15*sine(t*1.13+p*.28))
        leaves *= curve(t,(0,0),(8.8,0),(10.34,.81),(11.28,.52),(11.96,0),
                        (14.82,0),(15.24,.65),(15.62,0),(30,0))
        put(0,leaves,.017,p,.21)
    for line in [(-.22,1.74,.036,-.67),(.56,1.93,.026,.59),(1.87,1.67,.019,-.58),
                 (11.61,1.63,.039,.43),(12.35,1.83,.026,-.65),
                 (23.69,1.19,.030,-.56),(24.17,1.24,.019,.67),
                 (24.93,2.35,.030,.57),(25.68,1.86,.024,-.76),(27.38,2.28,.030,-.50),
                 (28.24,1.89,.021,.61)]:
        water(*line)
    for p in (-.81,.81):
        water(22.41+.041*p,1.63,.095,p,True)
        water(22.95-.084*p,1.30,.051,p,True)
    first = [(0,.16,2150,2490,1810,0),(.219,.108,1820,2310,2580,0),
             (.387,.17,2630,2040,1840,20)]
    second = [(0,.14,2700,2150,2510,0),(.181,.087,2520,2810,2930,0),
              (.304,.094,2810,2720,2110,0),(.48,.154,2340,2670,1990,22)]
    bird(.39,-.47,first,.016)
    bird(1.56,.64,second,.008)
    bird(10.18,.55,[(0,.13,2560,2830,2110,0),(.21,.12,2340,2120,2560,0),
                    (.33,.19,2600,2270,1880,17)],.015)
    bird(11.03,-.58,first[1:],.009)
    bird(25.77,.61,[(0,.12,2260,2810,2450,0),(.16,.15,2230,1970,1750,0)],.009)
    bird(27.95,-.49,[(0,.14,2400,1940,2180,0),(.20,.107,2240,2890,2710,0),
                     (.33,.117,2630,2390,2160,0),(.69,.17,2180,2500,1780,18)],.012)


# Landscape details and moving reflections.
def flutter(t, spacing, depth):
    """Correlated variation in pressure, irregular at several time scales."""
    u = np.arange(0,t[-1]+spacing,spacing)
    return 1+depth*np.interp(t,u,rng.uniform(-1,1,u.size))


def skim():
    """Small crests below the camera. Near bubbles scatter the sound of the
    next crest. Distant ones blend, with only their lower modes audible.
    """
    for at,spread,pan,level in [(11.80,.31,.20,.017),(13.48,.23,-.35,.032),
            (13.88,.17,.32,.034),(14.19,.15,-.68,.046),(14.44,.18,.16,.041),
            (14.65,.112,-.38,.057),(14.80,.14,.62,.036),(15.12,.19,-.78,.018)]:
        t = seconds(spread*6)
        u = (t-2.6*spread)/spread
        # The gentler back of each crest is low and blunt. The face is bright.
        body = color(t,202,466,2)*.51+color(t,539,1280,2)*.35
        lip = color(t,1480,3350,3)*.30+color(t,3920,7740,2)*.12
        y = np.exp(-.7*u*u)*body*flutter(t,.043,.47)
        y += np.exp(-1.5*(u-.14)**2)*lip*flutter(t,.016,.53)*flutter(t,.049,.37)
        position = pan+np.sign(pan)*.14*np.tanh(1.1*u)
        put(at-2.6*spread,y,level,position,.17)
        for _ in range(75):
            dt = np.clip(rng.normal(.19,.66),-2,2)
            # Damped, rising bubble modes. Smaller bubbles ring for less time.
            f = np.exp(rng.uniform(np.log(330),np.log(4150)))
            tau = rng.uniform(.0031,.0085)*(1100/f)**.34
            b = seconds(tau*7)
            phase = f*b*(1+rng.uniform(.003,.026)*b/tau)
            z = sine(phase)+.15*sine(phase*2.49)+.11*rng.standard_normal(b.size)
            z *= smooth(b/.00057)*np.exp(-b/tau)
            p = np.clip(pan+.095*dt+rng.uniform(-.27,.27),-.97,.97)
            put(at+dt*spread,z,level*rng.uniform(.16,1.03)*(890/f)**.25,p,.28)


def wall():
    """Move past three uneven rock faces. For each point of reflection,
    re-read common air pressure at the time it left the flight path.
    Varying round-trip distance provides pitch change without oscillators.
    """
    t = seconds(4.8)
    at = t+12.94
    low = color(t,51,139,3)
    buffeting = low*flutter(t,.082,.54) + .61*color(t,148,316,2)
    breath = .74*color(t,325,873,2)+.38*color(t,880,1920,3)
    breath *= flutter(t,.064,.32)*flutter(t,.022,.28)
    wisps = .26*color(t,1620,3620,3)+.10*color(t,3650,6730,3)
    wisps *= flutter(t,.016,.55)
    # Centre, then lean towards the wall and turn out over open water.
    speed = curve(at,(12.94,0),(13.47,.12),(14.12,.30),(14.60,.47),(14.93,.38),
                  (15.28,.52),(15.75,.83),(15.99,.70),(16.39,.55),(16.9,.34),(17.61,0))
    put(12.94,(buffeting+.78*breath+wisps)*speed,.057,
        curve(at,(12.94,-.18),(15.0,-.14),(15.81,.14),(16.62,-.61),(17.74,-.18)),.21)
    # Granite absorbs less treble near the camera. Separate ledges and
    # shorter veins underneath make the reflection move between the ears.
    for focus,distance,velocity,volume,azimuth in [
            (15.24,9.6,29,.043,.60),(15.77,5.4,32,.103,.92),(16.03,6.3,36,.051,.82)]:
        along = (at-focus)*velocity
        r = np.hypot(distance,along)
        weight = (distance/r)**1.75*smooth((at-14.12)/.65)*smooth((17.23-at)/.65)
        pan = azimuth*(distance/r)**.49
        back = smooth((at-focus+.07)/.45)
        source = .72*buffeting+.73*breath+.58*wisps
        face = np.interp(t-2*r/343,t,source)
        face += .43*np.interp(t-2*np.hypot(distance+1.91,along-1.72)/343,t,breath+wisps)
        face += .40*color(t,113,247,3)*flutter(t,.067,.32)
        near = face*(1-back) + filt(face,682)*back
        put(12.94,near*weight,volume,pan,.16)
        put(12.94+.107,filt(near*weight,1120),volume*.19,-.63*pan,.60)
    # Brief ridges within the right-side shadow, then a soft left-hand release.
    for focus,width,lo,hi,pan,volume in [
            (15.29,.092,750,1850,.54,.015),(15.54,.056,610,2420,.78,.019),
            (15.80,.079,912,3070,.84,.032),(15.98,.040,518,1680,.88,.019),
            (16.12,.112,259,810,.64,.021),(16.46,.222,390,1390,-.70,.018)]:
        offset = at-focus
        u = offset/width
        z = color(t,lo,hi,3)
        y = np.interp(t-.17*np.hypot(offset,width),t,z)*flutter(t,.033,.27)
        put(12.94,y*np.exp(-u*u/1.67),volume,pan,.24)

def skin(at, note, strength, life, pan=0):
    """A mallet on skin, tuned near the current bass. The membrane relaxes
    in the first 40 ms. Different overtone decays give each touch a soft rim.
    """
    t = seconds(5*life)
    y = np.zeros_like(t)
    for mode,gain,rel in [(1,1,1),(1.597,.29,.66),(2.141,.18,.60),
                          (2.302,.16,.47),(2.921,.12,.35),(4.153,.059,.26)]:
        phi = hz(note)*mode*(t+.0056*(1-np.exp(-t/.039)))
        y += gain*sine(phi+rng.uniform(-.14,.14))*np.exp(-t/(life*rel))
    y += .31*color(t,94,280,2)*np.exp(-t/.067)+.072*color(t,340,1980)*np.exp(-t/.035)
    put(at,y*smooth(t/.013)*smooth((5*life-t)/.14),strength,pan,.28)


def drift(at, length, pan, level, scale):
    """Short gusts in powder and sand, with grains catching and settling.
    Irregular bursts follow a soft pressure front, then fall away quickly.
    """
    t = seconds(length)
    u = t/length
    env = smooth(u/.25)*smooth((1-u)/.82)*(1+.23*sine(2.32*u-.11))
    dust = color(t,1020*scale,3460*scale,3)*.49+color(t,3570*scale,6220*scale)*.29
    body = color(t,218*scale,920*scale)*.82+color(t,93,302)*.46
    pulse = flutter(t,.022,.28)*flutter(t,.007,.15)
    pos = pan*np.tanh(4*(u-.27))
    put(at,(body*.83+dust*pulse)*env*flutter(t,.07,.21),level,pos,.21)
    for _ in range(146):
        dt = rng.beta(2,3)
        f = rng.uniform(1250,4900)*scale
        life = rng.uniform(.0008,.0038)
        t = seconds(8*life)
        y = (sine(f*t)+.3*sine(1.62*f*t))*np.exp(-t/life)*smooth(t/.00041)
        put(at+dt*length,y,level*rng.uniform(.10,.60),pan*np.tanh(4*(dt-.27)),.19)


def coda():
    """A distant high harmonic in the night gap. Four breath-length cuts
    carry separate timbres on the same pulse, with room for the wave.
    """
    glass(18.96,86,.034,-.36)
    glass(19.37,93,.016,.45)
    t = seconds(1.11)
    z = t/1.11
    # Bowed glass grows out of the same upper partials heard in the gap.
    y = (.81*sine(hz(74)*t)+.45*sine(hz(81)*t+.19)+.28*sine(hz(86)*t+.21))
    y += .55*color(t,330,980,2)+.31*color(t,1140,3720,2)
    put(19.04,y*(z**3.7)*smooth((1-z)/.18),.052,.20,.77)
    for hit in [(20,28,.36,.364),(21.25,35,.28,.27),
                (22.50,33,.288,.302),(23.75,33,.212,.225)]:
        skin(*hit)
    drift(19.92,1.21,.63,.022,1.11)
    drift(21.19,1.18,-.84,.053,.79)
    # Backwash starts as the image clears, with a short, bright breaking lip.
    for at,p,v in [(22.49,.52,.038),(22.64,-.73,.042),(22.73,.26,.029)]:
        t = seconds(1.14)
        hiss = color(t,1210,3680,3)*.72+color(t,4620,8890,3)*.26
        hiss *= flutter(t,.025,.27)*flutter(t,.049,.19)
        body = color(t,72,207,3)*.96+color(t,218,639,2)*.71
        y = hiss*smooth(t/.26)+body*smooth(t/.12)*np.exp(-t*3.22)
        put(at,y*smooth((1.14-t)/.92),v,p,.16)
    water(23.68,1.23,.052,.70)
    water(23.92,.84,.034,-.70)


def marks():
    """Small dry strokes as the contour drawing fills in. Use a rounded
    wooden resonance and tapered granular contact, from left to right.
    """
    for start,level,pan in [(2.53,.021,-.46),(2.84,.014,-.17),(3.03,.017,.29)]:
        t = seconds(.48)
        u = t/.48
        rub = color(t,1210,3120,2)*.54+color(t,3180,7340,2)*.31
        y = rub*flutter(t,.0038,.57)*flutter(t,.041,.35)
        y += .33*color(t,518,1206,3)
        put(start,y*smooth(u/.14)*smooth((1-u)/.80),level,pan+.41*u,.27)
    # Light sweeps across the ridge before the snow arrives.
    t = seconds(1.42)
    resonant = .58*sine(hz(78)*t)+.41*sine(hz(81)*t)+.24*sine(hz(86)*t)
    y = resonant*(1+.39*sine(.94*t))*smooth(t/.48)*smooth((1.42-t)/1.04)
    put(5.91,y,.034,-.60+.88*smooth(t/1.16),.86)


def location():
    """Camera movements and the quartet of cuts in the last ten seconds."""
    skim()
    wall()
    skin(.005,38,.16,.31)
    skin(2.50,31,.077,.22)
    skin(4.23,31,.068,.18)
    drift(4.17,.89,.66,.020,.58)
    drift(5.99,.96,-.61,.006,1.22)
    drift(7.39,1.27,.67,.022,1.19)
    drift(9.79,.91,-.66,.018,.84)
    skin(16.25,31,.19,.31)
    coda()
    marks()
    # Keep the hall stable when the detail of a water or wind cue changes.
    rng.bit_generator.state = np.random.default_rng(110).bit_generator.state


def valley():
    """Early reflections from shore and stone, with a diffuse, dark tail."""
    wet = np.zeros_like(send)
    for ear in range(2):
        source = .6*send[:,ear]+.4*send[:,1-ear]
        for dt,level in [(18,.14),(31,.11),(41,-.114),(59,.121),(76,.081),(108,-.071),
                         (174,.057),(248,.059),(321,-.042)]:
            delay = int((dt+rng.uniform(-2.9,2.9))*.001*SR)
            wet[delay:,ear] += source[:-delay]*level
        t = seconds(5.5)
        # Filter unnormalised noise so that low tones don't saturate the hall.
        air = rng.standard_normal(t.size)
        tail = (filt(air,[131,1190],'bandpass')*np.exp(-t*1.61)
                +filt(air,[1190,3890],'bandpass')*.89*np.exp(-t*2.13)
                +filt(air,[3890,9400],'bandpass')*.54*np.exp(-t*3.57))
        tail *= smooth((t-.025)/.059)*smooth((5.5-t)/.3)
        tail /= np.sqrt(np.sum(tail*tail))
        wet[:,ear] += signal.oaconvolve(source,tail)[:N]*.59
    return filt(filt(wet,116,'highpass'),9400)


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
    x = filt(x,29,'highpass',3)
    x -= .089*filt(x,[210,378],'bandpass')
    x += .115*filt(x,[1900,9000],'bandpass')
    side = filt((x[:,0]-x[:,1])*.5,135)
    x[:,0] -= side
    x[:,1] += side
    x *= (smooth(timeline/.014)*smooth((DURATION-timeline)/1.41))[:,None]
    # Phrase-level dynamics leave space after the first view of the lake,
    # then carry the music up over the ridge and home with the returning tide.
    arc = curve(timeline,(0,.95),(1.71,.91),(2.43,.81),(4.74,.83),(5.33,.85),
                (8.56,.80),(10.02,.78),(11.47,.77),(12.34,.72),(13.72,.84),
                (14.76,.93),(15.85,1.04),(16.73,1.09),(17.29,.95),(18.59,.79),
                (19.43,.69),(20.00,1.14),(20.92,.93),(21.27,1.07),(22.36,.92),
                (22.57,1.08),(23.66,.90),(23.81,1.00),(24.73,.73),(25.01,.95),
                (26.4,.88),(28.0,.83),(30,.72))
    x *= arc[:,None]
    target = -15.07
    # Linked look-ahead catches isolated transients with a smooth recovery.
    x *= 10**((target-loudness(x))/20)
    for _ in range(3):
        peak = ndimage.maximum_filter1d(np.abs(x).max(axis=1),size=1311)
        req = np.clip(.772/np.maximum(peak,.001),.05,1)
        prior = ndimage.minimum_filter1d(req,size=2971,origin=1440)
        env = np.minimum(req,.39+.61*prior)
        env = ndimage.uniform_filter1d(env,size=513)
        env = ndimage.uniform_filter1d(env,size=445)
        x *= env[:,None]
        x *= 10**((target-loudness(x))/20)
    tp = np.max(np.abs(signal.resample_poly(x,4,1,axis=0)))
    print(f'Final stereo mix: {loudness(x):.2f} LUFS, {20*np.log10(tp):.2f} dBTP')
    return x


def write(path, x):
    """Interleaved little-endian PCM24 with triangular dither."""
    noise = rng.uniform(-.5,.5,x.shape)+rng.uniform(-.5,.5,x.shape)
    pcm = np.rint(8388607*np.clip(x,-.999999,.999999)+noise).astype('<i4')
    with wave.open(str(path),'wb') as output:
        output.setparams((2,3,SR,N,'NONE','not compressed'))
        output.writeframes(np.ascontiguousarray(pcm).view(np.uint8).reshape(-1,4)[:,:3].tobytes())


if __name__ == '__main__':
    keys()
    chamber()
    outdoors()
    location()
    write(Path(__file__).with_name('score.wav'),master(dry+valley()))
