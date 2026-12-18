# OpenCV · 图像拼接

同一对建筑照片分别使用全量最小二乘和 RANSAC 拟合，观察错配对拼接结果的影响。

**演示结果**　SIFT 和 BFMatcher 得到 4,850 对匹配。阈值为 3 像素时，RANSAC 保留 510 对内点。两张结果图已用原始输入重新生成。

**查看方式**　运行 python -m pip install -r requirements.txt，再运行 python codes/ex2a.py。结果位于 results/ex2a。

**源码导览**　codes 收录 12 个实验脚本及公共读写模块。仅图像拼接附有完整输入，其他实验需要对应数据。
