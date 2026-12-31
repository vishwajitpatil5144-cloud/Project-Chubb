import threading
import numpy as np

_model=None
_lock=threading.Lock()


def get_model():
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                from sentence_transformers import SentenceTransformer
                _model=SentenceTransformer("all-MiniLM-L6-v2")
    return _model


def encode(texts):
    model=get_model()
    vectors=model.encode(texts,normalize_embeddings=True,show_progress_bar=False)
    return np.asarray(vectors,dtype=np.float32)
