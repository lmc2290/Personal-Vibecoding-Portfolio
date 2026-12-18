import numpy as np

from numpy.random import randn

import matplotlib.pyplot as plt



# Hyperparameters

N      = 64    # batch size

D_in   = 1000  # input dimension

H      = 100   # hidden dimension

D_out  = 10    # output dimension

lr     = 1e-4  # learning rate

num_it = 2000  # training iterations



from pathlib import Path



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex4a')





def activation(z, kind):

    if kind == 'sigmoid':

        # 截断指数输入避免exp溢出；sigmoid导数为a*(1-a)，饱和区梯度会很小。

        value = 1 / (1 + np.exp(-np.clip(z, -500, 500)))

        return value, value * (1 - value)

    if kind == 'tanh':

        value = np.tanh(z)

        return value, 1 - value ** 2  # tanh导数；输出范围为[-1,1]。

    if kind == 'relu':

        return np.maximum(z, 0), (z > 0).astype(float)  # ReLU在z=0处取导数0。

    raise ValueError('Unknown activation')





def train(x, y, hidden=H, kind='sigmoid', iterations=num_it, seed=0):

    rng = np.random.RandomState(seed)

    # 按输入维度的平方根缩放初始权重，控制初始输出量级，降低饱和或数值过大的风险。

    w1 = rng.randn(x.shape[1], hidden) / np.sqrt(x.shape[1])

    w2 = rng.randn(hidden, y.shape[1]) / np.sqrt(hidden)

    losses = []

    for _ in range(iterations):

        # x:(N,D_in)，w1:(D_in,H)，h:(N,H)，w2:(H,D_out)。

        # 输出层是线性的；只在隐藏层施加非线性。

        h, derivative = activation(x @ w1, kind)

        prediction = h @ w2

        residual = prediction - y

        # SSE是所有样本、所有输出维误差平方之和，没有除以样本数。

        losses.append(float(np.sum(residual ** 2)))

        # SSE对预测值的导数是2*(prediction-y)，通过链式法则向前一层传播。

        grad_prediction = 2 * residual

        # h.T@grad_prediction得到(H,D_out)；传回隐藏层后逐元素乘激活函数导数。

        grad_w2 = h.T @ grad_prediction

        grad_w1 = x.T @ ((grad_prediction @ w2.T) * derivative)

        # 两层梯度均使用更新前的权重算好，再同步执行梯度下降。

        w1 -= lr * grad_w1

        w2 -= lr * grad_w2

    final_prediction = activation(x @ w1, kind)[0] @ w2

    losses.append(float(np.sum((final_prediction - y) ** 2)))

    return np.array(losses)





if __name__ == '__main__':

    results = OUTPUT_DIR

    results.mkdir(exist_ok=True)

    rng = np.random.RandomState(0)

    # 固定随机数据用于比较优化过程；训练误差下降不等于真实分类任务的泛化能力。

    x, y = rng.randn(N, D_in), rng.randn(N, D_out)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4))

    summary = {}

    for hidden, kind in [(50, 'sigmoid'), (100, 'sigmoid'), (200, 'sigmoid'),

                         (100, 'tanh'), (100, 'relu')]:

        losses = train(x, y, hidden, kind)

        label = 'H={}, {}'.format(hidden, kind)

        summary[label] = {'initial_loss': float(losses[0]), 'final_loss': float(losses[-1])}

        if kind == 'sigmoid':

            axes[0].semilogy(np.maximum(losses, 1e-20), label=label)

        if hidden == 100:

            axes[1].semilogy(np.maximum(losses, 1e-20), label=label)

        print(label, summary[label])

    for ax, title in zip(axes, ['Hidden dimension comparison', 'Activation comparison']):

        ax.set(xlabel='Gradient updates', ylabel='Sum of squared errors', title=title)

        ax.grid(alpha=0.3)

        ax.legend()

    fig.tight_layout()

    fig.savefig(str(results / 'ex4a_loss_curves.png'), dpi=160)

    plt.close(fig)



