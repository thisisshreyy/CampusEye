import argparse
import os

import cv2

from ai.detection.detector import FaceDetector


def main():
    parser = argparse.ArgumentParser(description="Run face detection on an image.")
    parser.add_argument("image", help="Path to the input image.")
    parser.add_argument(
        "--output",
        default="assets/output/class_detected.jpg",
        help="Path for the annotated output image.",
    )
    args = parser.parse_args()

    print("Step 1: Imports successful")

    detector = FaceDetector()
    img = cv2.imread(args.image)

    if img is None:
        raise SystemExit(f"Could not load image: {args.image}")

    print("Step 2: Image loaded successfully")

    faces = detector.detect(img)
    print(f"Step 3: Faces detected = {len(faces)}")

    for i, face in enumerate(faces, start=1):
        bbox = face.bbox.astype(int)
        confidence = face.det_score
        print(f"Face {i}: confidence = {confidence:.2f}")

        cv2.rectangle(
            img,
            (bbox[0], bbox[1]),
            (bbox[2], bbox[3]),
            (0, 255, 0),
            2,
        )
        cv2.putText(
            img,
            f"Face {i}",
            (bbox[0], bbox[1] - 10),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.6,
            (0, 255, 0),
            2,
        )

    output_dir = os.path.dirname(args.output)
    if output_dir:
        os.makedirs(output_dir, exist_ok=True)

    if not cv2.imwrite(args.output, img):
        raise SystemExit(f"Could not save output image: {args.output}")

    print("Step 4: Detection output saved successfully!")
    print(f"Output file: {args.output}")


if __name__ == "__main__":
    main()
