"""python make_sounds.py : the FO4 sounds as short mono 44.1 kHz wavs for vise.audio.play_at."""
import os, numpy as np, soundfile as sf
from scipy.signal import resample_poly
H = os.path.dirname(os.path.abspath(__file__)); S = H + '/../source/unpacked/Sound/fx/wpn/KrissVector/'; O = H + '/../scripts/kriss_vector/'
# name: (file, longest seconds). The shot is cut short: up to ~14 a second overlap and VISE mixes 32 sounds at most
for n, (f, most) in {'fire': ('WPN_Rifle_Vector_Fire_Player_01', .40), 'fire_supp': ('WPN_Rifle_Vector_Sup_Fire_Player_01', .40), 'start': ('Reload/KrissStartReload', .6), 'mag_out': ('Reload/KrissMagout', .9),
                     'mag_in': ('Reload/KrissMagIn', .9), 'charge_back': ('Reload/KrissChargeBack', .3), 'charge_release': ('Reload/KrissChargeRelease', .7)}.items():
    a, r = sf.read(S + f + '.wav', always_2d=True); a = a.mean(1)
    if r == 96000: a, r = resample_poly(a, 147, 320), 44100
    assert r == 44100
    on = int(np.argmax(np.abs(a) > .02 * np.abs(a).max())); a = a[max(0, on - 44):][:int(most * r)]
    k = min(len(a), int(.12 * r)); a[-k:] *= np.linspace(1, 0, k) ** 2
    sf.write(O + n + '.wav', a * (.89 / np.abs(a).max()), r, 'PCM_16'); print(n, 'lead-in cut', on, 'samples, now', round(len(a) / r, 3), 's')
