"""Original dish and phased-array antenna patterns, radians and Hz."""
import math
import functools
import warnings
import bootstrap
import numpy as np
from scipy.special import j1
from scipy.signal.windows import chebwin

def dish_gain(angle, frequency_hz, gt=12, transmit=False, adjusted=False):
    if frequency_hz<8e9:
        # Source initialUsrAntenna leaves VSAT_aperture undefined in this branch.
        # Its intended isotropic model has unity pattern and -3 dBi peak.
        gain_db=-3
    else:
        aperture=.15 if gt==6 else .225 if gt==9 else .3
        x=2*math.pi*aperture*math.sin(angle)*frequency_hz/3e8
        f=1 if abs(x)<1e-14 else 2*float(j1(x))/x
        gain_db=(39.7 if transmit else 43.2)+20*math.log10(max(abs(f),1e-150))
    if adjusted:
        gain_db=gain_db*.682+13.7
    return 10**(gain_db/10)

def satellite_v2(angle, frequency_hz):
    x=2*math.pi*.1*math.sin(angle)*frequency_hz/3e8
    f=1 if abs(x)<1e-14 else 2*float(j1(x))/x
    return 10**(((43+20*math.log10(max(abs(f),1e-150)))*2/3+14)/10)

def dipole(theta):
    if abs(theta)>=math.pi/2:
        return 0.0
    return abs((math.cos(math.pi*math.cos(abs(theta)+math.pi/2))+1)/math.sin(abs(theta)+math.pi/2))/2

@functools.lru_cache(maxsize=4)
def elements(high_band=False, satellite=True):
    rows,cols=(29,29) if high_band else (32,18)
    n=rows*cols
    i=np.arange(n)
    # Source uses floor(i/rows), mod(i,cols), even for non-square arrays.
    positions=np.column_stack((i//rows,i%cols))*.5
    if satellite:
        positions*=1.5
        with warnings.catch_warnings():
            # The source explicitly specifies 30dB; this is an antenna taper,
            # not a spectral-estimation window. Keep its numerical behavior.
            warnings.filterwarnings('ignore',message='This window is not suitable for spectral analysis.*')
            weight=chebwin(n,30)
        weight=weight/weight.sum()*n
    else:
        weight=np.ones(n)
    return positions,weight

def array_gain(inv,pointing,frequency_hz,satellite=True):
    pos,w=elements(frequency_hz>=25e9,satellite)
    a,b=inv
    p,q=pointing
    d=np.array([math.sin(a)-math.sin(p),math.cos(a)*math.sin(b)-math.cos(p)*math.sin(q)])
    factor=abs(np.sum(w*np.exp(2j*math.pi*(pos@d)))/len(w))
    element=dipole(math.acos(max(-1,min(1,math.cos(a)*math.cos(b)))))
    peak=30 if satellite else (37 if frequency_hz>=25e9 else 39)
    return 10**(peak/10)*(factor*element)**2
