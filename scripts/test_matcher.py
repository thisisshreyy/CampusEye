import numpy as np

from ai.recognition.matcher import FaceMatcher


def main():

    matcher = FaceMatcher(
        faces_directory="data/faces",
        threshold=0.45
    )

    query = np.load(
        "data/faces/TEST_STUDENT/embedding.npy"
    )

    match, score = matcher.match(query)

    print()
    print("========== MATCHING TEST ==========")
    print("Matched roll:", match)
    print("Similarity:", score)
    print("===================================")


if __name__ == "__main__":
    main()