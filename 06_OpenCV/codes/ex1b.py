import cv2

from coursework_io import read_image, read_video, save_video, export_video_results



from coursework_io import configure_output

OUTPUT_DIR = configure_output('ex1b')





def composite_frames(frames, name):

    name = cv2.resize(name, (180, 90))

    result = []

    for index, frame in enumerate(frames):

        frame = frame.copy()

        # 第1帧index=0，故从x=0开始；y保持在底部。

        x, y = 2 * index, frame.shape[0] - 90

        # 只复制仍位于画面内的部分，使源图和目标切片宽度相等。

        width = min(180, frame.shape[1] - x)

        if width > 0:

            # 数组索引先行(y)后列(x)；直接覆盖像素，所以绿色背景也会保留。

            frame[y:y + 90, x:x + width] = name[:, :width]

        result.append(frame)

    return result





if __name__ == '__main__':

    save_video('ex1_b_hand_composition.mp4',

               composite_frames(read_video(), read_image('my_name.png')))



    # 从已保存的视频提取指定帧，保证截图与视频内容一致。

    export_video_results('ex1_b_hand_composition.mp4', 'ex1b', [1, 21, 31, 61, 90])

