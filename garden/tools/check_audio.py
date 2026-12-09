#!/usr/bin/env python3
"""Check delivered PCM levels, loop boundaries, lengths and score alignment."""
from pathlib import Path
import hashlib
import json
import subprocess

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / 'game/audio'
DURATIONS = {'air_lane':48, 'disc_far':48, 'disc_near':48, 'room_rail':37.6, 'room_study':46}


def main():
    rows = []
    for name, duration in DURATIONS.items():
        path = ASSETS / f'{name}.ogg'
        probe = subprocess.check_output(
            ['ffprobe','-v','error','-select_streams','a:0','-show_entries',
             'stream=sample_rate,channels,codec_name','-of','json',str(path)])
        fmt = json.loads(probe)['streams'][0]
        assert fmt == {'codec_name':'vorbis','sample_rate':'32000','channels':2}, fmt
        payload = subprocess.check_output(
            ['ffmpeg','-v','error','-i',str(path),'-f','f32le','-c:a','pcm_f32le','-'])
        samples = np.frombuffer(payload, dtype='<f4').reshape(-1,2)
        assert len(samples) == round(duration*32000)
        peak = np.abs(samples).max()
        assert 0 < peak < .9
        boundary_step = np.abs(samples[0]-samples[-1]).max()
        high_step = np.quantile(np.abs(np.diff(samples,axis=0)),.999)
        assert boundary_step < high_step, (name, boundary_step, high_step)
        rows.append({'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                     **fmt,'duration_seconds':duration,'peak_dbfs':round(float(20*np.log10(peak)),3),
                     'rms_dbfs':round(float(10*np.log10((samples**2).mean())),3),
                     'loop_step':float(boundary_step),'p999_sample_step':float(high_step)})
    print(json.dumps(rows,indent=2))


if __name__=='__main__':
    main()
