import numpy as np

from backend.core.database import SessionLocal
from backend.services.recognition_service import RecognitionService


def main():

    embedding_path = "data/faces/Test_MANAGER_001/embedding.npy"

    embedding = np.load(embedding_path)

    service = RecognitionService(
        threshold=0.45
    )

    db = SessionLocal()
    
    service = RecognitionService(threshold=0.45)
    service.load_embeddings(db)

    try:
        result = service.recognize_and_mark(
            db,
            embedding
        )

        print("Recognition Result:")
        print(result)

    finally:
        db.close()


if __name__ == "__main__":
    main()