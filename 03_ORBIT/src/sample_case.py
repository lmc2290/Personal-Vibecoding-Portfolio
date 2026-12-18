"""Deterministic, real-STK link fixture; no reference to MATLAB at run time."""
import json
from pathlib import Path
from server import validate, simulate

CONFIG=dict(satellites=168,planes=12,altitude=1150,inclination=55,users=190,
            duration=5,step=1,elevation=20,frequency=19.45,upFrequency=29.25,
            bandwidth=200,eirp=38,gt=12,userEirp=46,threshold=-6.8,seed=1,
            lonMin=100,lonMax=120,latMin=40,latMax=60,mode='stk-link',ephemeris='168_0.5s_2h.mat')

def run():
    root=Path(__file__).parent
    data=simulate(validate(CONFIG))
    data['id']='sample168stk'
    (root/'samples').mkdir(exist_ok=True)
    (root/'samples'/'stk168.json').write_text(json.dumps(data,ensure_ascii=False),encoding='utf-8')
    lines=['# 真实星历样本结果','',
           '此样本运行不需要 MATLAB。使用原 168_0.5s_2h.mat 中 LLAresult，无合成轨道。',
           '上下行预算、仰角 EIRP/GT 插值、MCS 表和开销来自原代码。',
           '只验证链路模块：共享 132 RB 载波，不是原七波束跳波束/接入/干扰仿真。','',
           '| 时间/s | 可见覆盖/% | 双向预算通过用户 | 下行载波估算/Mbps |', '|---|---|---|---|']
    for f in data['frames']:
        lines.append(f"| {f['time']} | {f['coverage']:.2f} | {f['connected']} | {f['throughput']:.3f} |")
    lines+=['','逐用户结果、采样轨迹与配置见 stk168.json。固定用户和种子，重复运行应产生相同 frames。']
    (root/'samples'/'样本说明.md').write_text('\n'.join(lines),encoding='utf-8')
    print('\n'.join(lines))

if __name__=='__main__':
    run()
