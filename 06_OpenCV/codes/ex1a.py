import cv2

from coursework_io import read_video, save_video, export_video_results



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex1a')





def convert_frames(frames):

    result = []

    for index, frame in enumerate(frames):

        # 复制后再改通道，避免同时修改输入列表中的原始帧。

        frame = frame.copy()

        # OpenCV通道顺序为B、G、R；index从0开始，所以index=30对应第31帧。

        if 30 <= index < 50:

            frame[:, :, [0, 2]] = 0  # B和R清零，只保留G；这不是灰度转换。

        elif 50 <= index < 70:

            frame[:, :, [0, 1]] = 0  # 只保留R。

        elif 70 <= index < 90:

            frame[:, :, [1, 2]] = 0  # 只保留B。

        result.append(frame)

    return result





if __name__ == '__main__':

    save_video('ex1_a_hand_rgbtest.mp4', convert_frames(read_video()))



    # 帧号从1开始，与报告表格一致。

    export_video_results('ex1_a_hand_rgbtest.mp4', 'ex1a', [1, 21, 31, 61, 90])

