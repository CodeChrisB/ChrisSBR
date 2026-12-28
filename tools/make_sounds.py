"""python make_sounds.py : two CC0 sound packs as short mono 44.1 kHz wavs for vise.audio.play_at.
Unpack into source/cc0/firearm: https://opengameart.org/content/the-free-firearm-sound-library (Prepared SFX Library.7z)
Save into source/cc0/reload:    https://opengameart.org/content/gun-reload-sounds (gunreload1.wav, assaultriflereload1_0.wav)"""
import os, numpy as np, soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt
H = os.path.dirname(os.path.abspath(__file__)); S = H + '/../source/cc0/'; O = H + '/../scripts/kriss_vector/'
SHOT, PISTOL, RIFLE = 'firearm/Prepared SFX Library/1911/A_42P', 'reload/gunreload1', 'reload/assaultriflereload1_0'  # SHOT = a real .45
DRIVE = 6  # loudness of the shots
# name: (file, from second, to second). The shot is cut short: up to ~14 a second overlap and VISE mixes 32 sounds at most
for n, (f, t0, t1) in {'fire': (SHOT, .85, 1.35), 'fire_supp': (SHOT, .85, 1.35), 'start': (PISTOL, .66, 1.10), 'mag_out': (RIFLE, .12, .42),
                       'mag_in': (PISTOL, .05, .36), 'charge_back': (RIFLE, 1.02, 1.19), 'charge_release': (RIFLE, 1.19, 1.55)}.items():
    a, r = sf.read(S + f + '.wav', always_2d=True); a = a[int(t0 * r):int(t1 * r)].mean(1)
    if r == 96000: a, r = resample_poly(a, 147, 320), 44100
    assert r == 44100
    on = int(np.argmax(np.abs(a) > .05 * np.abs(a).max())); a = a[max(0, on - 44):][:int(.4 * r)]
    if n == 'fire_supp':  # the same shot, muffled and shorter
        a = sosfilt(butter(2, 1400, fs=r, output='sos'), a)[:int(.25 * r)]; a *= np.exp(-np.arange(len(a)) / (.06 * r))
    if SHOT == f: a = np.tanh(a / np.abs(a).max() * DRIVE)  # a dry recording is one sharp spike: press it down, the body gets louder
    k = min(len(a) // 3, int(.12 * r)); a[-k:] *= np.linspace(1, 0, k) ** 2
    a[:44] *= np.linspace(0, 1, 44)
    sf.write(O + n + '.wav', a * (.89 / np.abs(a).max()), r, 'PCM_16'); print(n, 'lead-in cut', on, 'samples, now', round(len(a) / r, 3), 's')
