import numpy as np
from pathlib import Path


class FaceMatcher:

    def __init__(
        self,
        faces_directory="data/faces",
        threshold=0.45
    ):
        self.faces_directory = Path(faces_directory)
        self.threshold = threshold

        # Load registered embeddings once.
        self.registered_embeddings = self.load_embeddings()

    def _normalize(self, embedding):
        embedding = np.asarray(
            embedding,
            dtype=np.float32
        )

        norm = np.linalg.norm(embedding)

        if norm == 0:
            raise ValueError("Invalid zero embedding")

        return embedding / norm

    def load_embeddings(self):
        registered_embeddings = {}

        if not self.faces_directory.exists():
            return registered_embeddings

        for student_folder in self.faces_directory.iterdir():

            if not student_folder.is_dir():
                continue

            embedding_path = (
                student_folder / "embedding.npy"
            )

            if not embedding_path.exists():
                continue

            try:
                embedding = np.load(
                    embedding_path
                )

                embedding = self._normalize(
                    embedding
                )

                registered_embeddings[
                    student_folder.name
                ] = embedding

            except (OSError, ValueError) as error:

                print(
                    f"Could not load embedding for "
                    f"{student_folder.name}: {error}"
                )

        return registered_embeddings

    def compare(
        self,
        query_embedding,
        registered_embeddings
    ):
        query_embedding = self._normalize(
            query_embedding
        )

        best_roll_no = None
        best_score = -1.0

        for roll_no, stored_embedding in (
            registered_embeddings.items()
        ):

            similarity = float(
                np.dot(
                    query_embedding,
                    stored_embedding
                )
            )

            if similarity > best_score:
                best_score = similarity
                best_roll_no = roll_no

        if best_roll_no is None:
            return None, best_score

        if best_score < self.threshold:
            return None, best_score

        return best_roll_no, best_score

    def match(self, query_embedding):

        return self.compare(
            query_embedding,
            self.registered_embeddings
        )