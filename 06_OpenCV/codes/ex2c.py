import numpy as np

from coursework_io import read_image, save_image



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex2c')





def matching_cost_computation(matching_cost, left_img, right_img, d_max):

    # 先转浮点，防止uint8相减或平方溢出。

    left, right = left_img.astype(float), right_img.astype(float)

    # 8位灰度差的最大平方为255²；无效匹配不能用0，否则会被误当成完美匹配。

    matching_cost.fill(255.0 ** 2)

    # 已校正双目图只沿同一行搜索：左图x对应右图x-d。d_max=32表示搜索0到31。

    # 例如d=3：左图第3列开始，与右图第0列开始对齐，两段宽度都为w-3。

    for d in range(min(d_max, left.shape[1])):

        matching_cost[:, d:, d] = (left[:, d:] - right[:, :right.shape[1] - d]) ** 2





def cost_aggregation_window(aggregated_cost, matching_cost, kernel, d_max):

    if kernel <= 0 or kernel % 2 == 0:

        raise ValueError('Window must be positive and odd')

    radius = kernel // 2

    padded = np.pad(matching_cost[:, :, :d_max], ((radius, radius), (radius, radius), (0, 0)), mode='edge')

    # cumsum(0)沿行累加，再用cumsum(1)沿列累加，得到各视差的二维前缀和。

    # 最前面补一行、一列0，使贴边窗口也能用相同公式。

    integral = np.pad(padded, ((1, 0), (1, 0), (0, 0))).cumsum(0).cumsum(1)

    # 窗口和 = 右下 - 右上 - 左下 + 左上；最后一项补回被重复减去的区域。

    aggregated_cost[:, :, :d_max] = (integral[kernel:, kernel:] - integral[:-kernel, kernel:]

                                   - integral[kernel:, :-kernel] + integral[:-kernel, :-kernel])

    # x<d时右图坐标为负，将该中心像素的候选代价设为无穷大。

    for d in range(d_max):

        aggregated_cost[:, :d, d] = np.inf





def disparity_estimation(disparity, aggregated_cost, d_max):

    # axis=2沿视差维选择最小代价；乘255/d_max只用于灰度显示，不改变匹配。

    # 较大的窗口能抑制噪声，但也可能把物体边界两侧的代价混合。

    disparity[:] = (np.argmin(aggregated_cost[:, :, :d_max], axis=2) * (255.0 / d_max)).astype(np.uint8)





if __name__ == '__main__':

    left_img, right_img = read_image('teddy_im2.png', 0), read_image('teddy_im6.png', 0)

    h, w = left_img.shape

    d_max = 32

    matching_cost = np.empty((h, w, d_max), np.float64)

    matching_cost_computation(matching_cost, left_img, right_img, d_max)

    for kernel_size in (3, 11):

        aggregated_cost = np.empty_like(matching_cost)

        disparity = np.empty((h, w), np.uint8)

        cost_aggregation_window(aggregated_cost, matching_cost, kernel_size, d_max)

        disparity_estimation(disparity, aggregated_cost, d_max)

        save_image('ex2c_w_{}.png'.format(kernel_size), disparity)

        print('Window {} done'.format(kernel_size))

