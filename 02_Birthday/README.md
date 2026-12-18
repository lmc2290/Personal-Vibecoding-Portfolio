# Birthday Wish · 跨端 3D 体验

在桌面、VR 头显和手机 AR 中展示同一个生日场景，观察人物手势、镜头运动与空间定位。

**演示结果**　views.jpg 对照四个视角。OpenGL.mp4、VR.mp4、AR.mp4 展示三端操作。

**查看方式**　桌面端已编译通过。配置 x86 GLUT 后，在 Visual Studio x86 开发者命令行运行 OpenGL/build.cmd，再打开 Birthday.exe。

**源码导览**　OpenGL/Scene 包含建模、动画与相机源码。Unity 目录包含 Cardboard、AR Foundation、Vuforia 的交互和构建脚本，重建移动端还需原场景、模型、SDK 和授权。
