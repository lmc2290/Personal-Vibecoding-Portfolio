# ORBIT LAB · 卫星通信仿真

调整轨道和链路参数，观察卫星覆盖与用户连接的变化。

**演示结果**　在 96 颗卫星、50 个模拟用户的场景中，每 30 秒采样一次。5 分钟内连接人数在 30 至 36 之间变化，首帧 35 人。

**查看方式**　用 Python 3.12 运行 python src/replay.py，输出与 synthetic.csv 一致。synthetic.png 展示首帧。

**源码导览**　src/server.py 负责场景校验和计算，src/static 为工作台，src/network.py 负责组网。仅合成示例可独立复现，其他模式需相应依赖和星历。
