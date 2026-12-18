import functools
import hashlib
from pathlib import Path
from mat_reader import load_numeric

DATA = Path(__file__).parent/'data'
SPECS = {
    '108.mat': (108,None), '432.mat': (432,None),
    '168_0.5s_2h.mat': (168,.5), '168_1s_2h.mat': (168,1.0),
    '492_0.5s_2h.mat': (492,.5), '492_1s_2h.mat': (492,1.0),
    '1800_1s_2h.mat': (1800,1.0), '1860_0.5s_2h.mat': (1860,.5)}

def catalog():
    return [{'file':name,'satellites':n,'interval_s':dt,'available':(DATA/name).exists()} for name,(n,dt) in SPECS.items()]

@functools.lru_cache(maxsize=1)
def load(name):
    if name not in SPECS:
        raise ValueError('请选择已登记的星历文件')
    path=DATA/name
    if not path.exists():
        raise ValueError('星历未随本包提供：'+name)
    matrix=load_numeric(path,'LLAresult')
    if len(matrix.dims)!=3 or matrix.dims[0]!=SPECS[name][0] or matrix.dims[2]!=3:
        raise ValueError('星历形状必须为卫星数 × 采样数 × 3')
    # Validate actual units/ranges instead of silently guessing height units.
    for sat in range(matrix.dims[0]):
        lon,lat,h=(matrix.at(sat,0,k) for k in range(3))
        if not -180<=lon<=180 or not -90<=lat<=90 or not 100<=h<=50000:
            raise ValueError('星历坐标不满足度/千米单位约定')
    return matrix

def positions(name, time_s):
    m=load(name)
    dt=SPECS[name][1]
    if dt is None:
        raise ValueError('该星历缺少可信采样间隔元数据，暂不运行')
    i=round(time_s/dt)
    if abs(i*dt-time_s)>1e-8 or not 0<=i<m.dims[1]:
        raise ValueError('采样时间必须落在星历采样点内')
    return [[m.at(s,i,k) for k in range(3)] for s in range(m.dims[0])]
