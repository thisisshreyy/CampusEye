from ai.capture.register import FaceRegistrar


registrar = FaceRegistrar(
    camera_source=0,
    samples_required=10
)

embeddings = registrar.capture_embeddings()

if embeddings is None:
    print("Registration cancelled or not enough samples.")

else:
    print("\nCapture successful.")
    print("Samples shape:", embeddings.shape)

    reference = registrar.create_reference_embedding(embeddings)

    print("Reference embedding shape:", reference.shape)
    print("Reference embedding norm:", 
          (reference ** 2).sum() ** 0.5)

    path = registrar.save_embedding(
        "TEST_STUDENT",
        reference
    )

    print("Saved to:", path)