#!/usr/bin/env python3
"""Construct the private cue and seam audition reel from the delivered Ogg files."""
from pathlib import Path
import subprocess
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
RATE = 32000
mix = np.zeros((51 * RATE, 2), dtype=np.float32)


def place(name, timeline, start, duration, attack, release):
    data = subprocess.check_output(
        ['ffmpeg','-v','error','-i',str(ROOT/'game/audio'/f'{name}.ogg'),
         '-f','f32le','-c:a','pcm_f32le','-'])
    original = np.frombuffer(data,dtype='<f4').reshape(-1,2)
    n = round(duration * RATE)
    samples = original[(round(start*RATE)+np.arange(n)) % len(original)]
    t = np.arange(n)/RATE
    amplitude = np.minimum(np.minimum(t/attack,(duration-t)/release),1)
    begin = round(timeline*RATE)
    mix[begin:begin+n] += samples * amplitude[:,None]


place('room_rail', 2, 34.6, 7, 1.1, .6)
place('air_lane', 10, 13, 8.5, 1.2, 1.5)
place('disc_far', 17, 36, 9.5, 1.5, .5)
place('disc_near', 26, 45, 10.5, .5, 2)
place('room_study', 34.5, 40, 12.5, 1.5, 1.2)
out = ROOT/'qa/audio/listening-reel.mp3'
subprocess.run(['ffmpeg','-nostdin','-loglevel','error','-y','-f','f32le','-ar',str(RATE),
                '-ac','2','-i','pipe:0','-c:a','libmp3lame','-b:a','128k',
                '-metadata','title=小径分岔的花园 · 声场试听','-metadata','artist=小径分岔的花园 制作组',
                str(out)],input=mix.astype('<f4').tobytes(),check=True)
