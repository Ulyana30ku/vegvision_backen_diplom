import cv2


class CameraStreamClient:
    def __init__(self, stream_url: str):
        self.stream_url = stream_url

    def read_frame(self):
        cap = cv2.VideoCapture(self.stream_url)

        if not cap.isOpened():
            raise RuntimeError("Не удалось подключиться к видеопотоку камеры")

        success, frame = cap.read()
        cap.release()

        if not success:
            raise RuntimeError("Не удалось получить кадр с камеры")

        return frame