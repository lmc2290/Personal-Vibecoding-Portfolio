# TA 招聘系统

课程负责人发布岗位，管理员审批，学生筛选岗位并申请。负责人可以审核申请、安排面试，管理员可查看工作量。

**演示结果**　用 4 门虚构课程验证岗位可见性。3 门已审批课程出现在学生端，1 门待审批课程未显示。

**查看方式**　jobs.png、mo.png、admin.png 分别为学生、课程负责人和管理员界面。Windows 安装 JDK 17 或更高版本后运行 build.cmd。42 个 Java 文件已用 JDK 25 编译，登录为本地演示逻辑。

**源码导览**　LoginPage/UnifiedDataStore.java 管理数据，TAUI/TAController.java 筛选岗位，AdminPage/AdminDashboardUI.java 展示管理功能。
