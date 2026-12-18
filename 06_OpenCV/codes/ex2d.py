import numpy as np

from coursework_io import read_image, save_image

from ex2c import matching_cost_computation, disparity_estimation



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex2d')





def cost_aggregation_adaptiveweight(aggregated_cost, matching_cost, left_img, kernel, sigma_r, sigma_s, d_max):

    if kernel <= 0 or kernel % 2 == 0 or min(sigma_r, sigma_s) <= 0:

        raise ValueError('Use a positive odd window and positive sigmas')

    radius = kernel // 2

    h, w = left_img.shape

    source = left_img.astype(float)

    padded_image = np.pad(source, radius, mode='edge')

    # 代价数组形状为(h,w,d_max)，只填充空间维，不能填充视差维。

    padded_cost = np.pad(matching_cost, ((radius, radius), (radius, radius), (0, 0)), mode='edge')

    aggregated_cost.fill(0)

    weight_sum = np.zeros((h, w), dtype=float)

    for y in range(kernel):

        for x in range(kernel):

            neighbour = padded_image[y:y+h, x:x+w]

            spatial = ((y-radius)**2 + (x-radius)**2) / (2 * sigma_s**2)

            # 权重只由左图中心与邻居的灰度差、距离决定；跨边缘的邻居权重较小。

            weight = np.exp(-spatial - (source-neighbour)**2 / (2 * sigma_r**2))

            # weight从(h,w)变成(h,w,1)，与(h,w,32)相乘时，同一像素的32个视差共用该权重。

            aggregated_cost[:, :, :d_max] += weight[:, :, None] * padded_cost[y:y+h, x:x+w, :d_max]

            weight_sum += weight

    # 每个中心像素的权重和不同，必须独立归一化。

    aggregated_cost[:, :, :d_max] /= weight_sum[:, :, None]

    # 不允许选择会落到右图左边界之外的视差。

    for d in range(d_max):

        aggregated_cost[:, :d, d] = np.inf





if __name__ == '__main__':

    left_img, right_img = read_image('teddy_im2.png', 0), read_image('teddy_im6.png', 0)

    h, w = left_img.shape

    d_max = 32

    matching_cost = np.empty((h, w, d_max), np.float64)

    matching_cost_computation(matching_cost, left_img, right_img, d_max)

    for kernel_size in (3, 11):

        aggregated_cost = np.empty_like(matching_cost)

        disparity = np.empty((h, w), np.uint8)

        cost_aggregation_adaptiveweight(aggregated_cost, matching_cost, left_img, kernel_size, 100.0, 30.0, d_max)

        disparity_estimation(disparity, aggregated_cost, d_max)

        save_image('ex2d_aw_{}.png'.format(kernel_size), disparity)

        print('Adaptive window {} done'.format(kernel_size))

