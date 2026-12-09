#!/usr/bin/env python3
"""Render the original score and soundscapes. Uses Python, NumPy, SciPy and FFmpeg."""
import argparse
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal

RATE = 32000
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "game/audio"


def timebase(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def field(seconds, rng, low, high):
    """Band-limit continuous noise, preserving the wrap in the filter state."""
    n = round(seconds * RATE)
    raw = rng.normal(size=n)
    filt = signal.butter(3, [low, high], btype="bandpass", fs=RATE, output="sos")
    values = signal.sosfilt(filt, np.r_[raw[-RATE:], raw])[-n:]
    return values / np.std(values)


def slow(seconds, cycles, phase=0):
    return np.sin(2 * np.pi * cycles * timebase(seconds) / seconds + phase)


def add(track, at, sound, pan=0):
    n = len(track)
    indices = (round(at * RATE) + np.arange(len(sound))) % n
    track[indices, 0] += sound * np.sqrt((1 - pan) / 2)
    track[indices, 1] += sound * np.sqrt((1 + pan) / 2)


def render_lane(seconds, rng):
    stereo = []
    for offset in range(2):
        swell = (.60 + .19 * slow(seconds, 3, .15 * offset)
                 + .17 * slow(seconds, 7, 1.9 + .33 * offset)
                 + .08 * slow(seconds, 19, 2.1))
        air = field(seconds, rng, 115, 970) * .15
        leaves = field(seconds, rng, 1320, 3900) * .07
        stereo.append(swell * (air + leaves))
    lane = np.array(stereo).T.copy()
    # A handful of foliage contacts, with no periodic metronome or birdsong.
    for _ in range(round(seconds * .8)):
        d = rng.uniform(.12, .58)
        rustle = field(d, rng, 850, 2600) * np.sin(np.pi * timebase(d) / d) ** 2
        add(lane, rng.uniform(0, seconds), .028 * rustle, rng.uniform(-.9, .9))
    return lane * .21


def render_rail(rng):
    length = 37.6
    rail = np.zeros((round(length * RATE), 2))
    cabin = field(length, rng, 40, 260)
    wheel = field(length, rng, 300, 1500)
    for c in range(2):
        rail[:, c] += (.052 * np.roll(cabin, c * 39) + .011 * np.roll(wheel, c * 11))
    # Paired axles: distant wheel, floor resonance, trailing vibration.
    t = timebase(.45)
    for i in range(48):
        onset = (i + .13) * length / 48 + .008 * np.sin(i * np.pi / 4)
        for lag, amp, pan in [(0, .17, -.32), (.122, .11, .27)]:
            grain = field(.45, rng, 340, 1900) * np.exp(-t * 47)
            strike = (np.sin(2*np.pi * 76*t) + .37*np.sin(2*np.pi * 155*t)) * np.exp(-t*22)
            env = 1 - np.exp(-t * 530)
            add(rail, onset + lag, amp * env * (strike + .21 * grain), pan)
    return rail * .68


# Composed for this work. Arrival, echo, varied return and caesura are shared
# by both listening positions. Pitches are MIDI note numbers, offsets seconds.
PHRASES = [
    (0.60, [(0,62,1,.0),(.79,69,.72,-.28),(1.58,71,.55,0),(2.91,69,.89,.11),(4.55,66,.73,-.23),(6.06,64,.39,0)]),
    (8.55, [(0,62,.81,0),(.94,69,.90,-.35),(1.72,71,.50,0),(2.00,74,.62,-.08),(3.42,71,.82,.08),(5.91,69,.46,0)]),
    (17.70, [(0,59,.78,0),(1.67,62,.71,-.4),(2.40,64,.44,0),(2.83,66,.67,0),(4.58,69,.84,-.5),(6.83,66,.50,.26)]),
    (27.24, [(0,74,.72,-.10),(.72,71,.46,0),(1.06,69,.76,.05),(2.68,66,.76,-.21),(3.65,64,.46,0),(5.62,62,.79,0)]),
    (36.95, [(0,62,.83,0),(1.07,69,.70,-.29),(2.06,71,.55,0),(3.61,69,.87,.11),(5.24,64,.57,-.21),(7.62,62,.55,0)]),
]


def pluck(pitch, strength, slide, rng):
    t = timebase(3.85)
    freq = 440 * 2 ** ((pitch - 69) / 12)
    bend = slide * np.exp(-t * 6.2) + .035 * np.sin(2 * np.pi * 4.6 * t) * (1-np.exp(-t*1.2))
    phase = 2*np.pi * np.cumsum(freq * 2**(bend / 12)) / RATE
    body = np.zeros_like(t)
    position = rng.uniform(.15,.21)
    for k in range(1, 14):
        weight = np.sin(np.pi * k * position) / (k ** 1.28)
        decay = np.exp(-t * (1.25 + .62*k))
        body += weight * decay * np.sin(k * phase * (1 + k*k*.000008))
    breath = field(3.85, rng, 850, 3700) * .029 * np.exp(-t*51)
    return strength * (1-np.exp(-t*340)) * (body + breath)


def render_disc(rng):
    length = 48
    raw = np.zeros((length * RATE, 2))
    for start, notes in PHRASES:
        for delay, note, strength, slide in notes:
            add(raw, start + delay, pluck(note, strength, slide, rng), .04)
    # Quiet open-string responses leave space for the melodic line.
    for when, pitch in [(2.9,50),(13.4,57),(17.59,47),(22.35,50),(30.1,54),(37.0,50),(42.15,57)]:
        add(raw, when, pluck(pitch, .23, 0, rng), -.05)
    mono = raw.mean(axis=1)
    tone = signal.sosfilt(signal.butter(3, [240, 3150], 'bandpass', fs=RATE, output='sos'), mono)
    # Shared stylus noise and two listening distances. No archival recordings.
    groove = field(length,rng,860,4600) * (.0021 + .00065*slow(length,62))
    for i in range(22):
        j=rng.integers(0,len(groove)-60)
        groove[j:j+60] += rng.uniform(.002,.010)*np.hanning(60)
    disc = tone + groove
    near = np.column_stack([disc + .10*np.roll(disc,677),disc + .08*np.roll(disc,823)]) * .65
    leaves = render_lane(length,rng)
    far_signal = signal.sosfilt(signal.butter(2,1650,fs=RATE,output='sos'),disc)
    far = np.column_stack([far_signal + .21*np.roll(far_signal,1373),
                           .89*far_signal+.20*np.roll(far_signal,1717)])
    distance = .26 + .065 * slow(length,3,.3)
    return leaves*.67 + far*distance[:,None], near


def render_study(rng):
    seconds=46
    bed = np.zeros((seconds*RATE,2))
    air = field(seconds,rng,60,520)
    outer = render_lane(seconds,rng)
    for c in range(2):
        bed[:,c] = np.roll(air,c*12)*.009 + outer[:,c]*.22
    # Pendulum heard principally in the quiet between phrases. The escapement
    # sits to the right of centre and its hard transients remain very small.
    t = timebase(.10)
    for i in range(seconds):
        f = 915 if i%2 else 751
        pulse = (np.sin(2*np.pi*f*t) + .55*np.sin(2*np.pi*f*1.71*t))*np.exp(-t*110)
        pulse *= (1-np.exp(-t*1300)) * (.012 + .004*np.sin(i*2*np.pi/seconds))
        add(bed,i+.45,pulse,.44)
    return bed


def encode(name, audio, destination):
    data = np.clip(audio, -1, 1).astype('<f4')
    subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y',
                    '-f','f32le','-ar',str(RATE),'-ac','2','-i','pipe:0',
                    '-map_metadata','-1','-fflags','+bitexact','-flags:a','+bitexact',
                    '-c:a','libvorbis','-q:a','5',str(destination / (name+'.ogg'))],
                   input=data.tobytes(),check=True)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,default=OUT)
    args=parser.parse_args()
    args.out.mkdir(parents=True,exist_ok=True)
    far,near=render_disc(np.random.default_rng(19160724))
    for name,mix in [('air_lane',render_lane(48,np.random.default_rng(19160729))),
                     ('room_rail',render_rail(np.random.default_rng(850))),
                     ('room_study',render_study(np.random.default_rng(242))),
                     ('disc_far',far),('disc_near',near)]:
        encode(name,mix,args.out)


if __name__ == '__main__':
    main()
