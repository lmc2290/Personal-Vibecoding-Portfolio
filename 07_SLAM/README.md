# SLAM · 迷宫机器人

结合地图、雷达观测和机器人运动控制，展示迷宫导航过程。

**演示结果**　maze.mp4 是实机行驶片段。仿真、蓝牙通信和控制器代码分开存放。

**查看方式**　仿真入口为 Simulation.py。需 Tk、NumPy、SciPy、OpenCV、Matplotlib、Pillow、Shapely、scikit-image 与 BreezySLAM。

**源码导览**　Maze.py 与 Robot.py 描述环境和运动，Slam.py 处理建图。Device 中的设备地址已清空，Core 仅含应用层代码，实机另需适配硬件与驱动。
