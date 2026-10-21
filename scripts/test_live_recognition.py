import cv2

from ai.capture.webcam import Camera
from ai.detection.detector import FaceDetector
from ai.embeddings.encoder import FaceEncoder
from ai.recognition.matcher import FaceMatcher


def main():

    camera = Camera(0)
    detector = FaceDetector()
    encoder = FaceEncoder()
    matcher = FaceMatcher(
        faces_directory="data/faces",
        threshold=0.45
    )

    print("Live recognition started.")
    print("Press Q to quit.")

    while True:

        frame = camera.read()

        faces = detector.detect(frame)

        for face in faces:

            embedding = encoder.encode(face, frame)

            roll_no, score = matcher.match(embedding)

            x1, y1, x2, y2 = map(int, face.bbox)

            if roll_no is not None:
                label = f"{roll_no} ({score:.2f})"
            else:
                label = f"Unknown ({score:.2f})"

            cv2.rectangle(
                frame,
                (x1, y1),
                (x2, y2),
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                label,
                (x1, y1 - 10),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.6,
                (255, 255, 255),
                2
            )

        cv2.imshow("Live Recognition", frame)

        if cv2.waitKey(1) & 0xFF == ord("q"):
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()