import os, pickle, numpy as np, faiss
from sentence_transformers import SentenceTransformer

EMB_DIM = 384
EMBED_MODEL_NAME = "all-MiniLM-L6-v2"
embedder = SentenceTransformer(EMBED_MODEL_NAME)

FAISS_INDEX_FILE = "faiss.index"
EMB_ARRAY_FILE = "embeddings.npy"
IDS_FILE = "ids.pkl"

class FaissIndexManager:
    def __init__(self, dim=EMB_DIM):
        self.dim = dim
        self.index = None
        self.ids = []
        self.embeddings = None
        self._load_or_create()

    def _load_or_create(self):
        if os.path.exists(FAISS_INDEX_FILE):
            try:
                self.index = faiss.read_index(FAISS_INDEX_FILE)
                with open(IDS_FILE, 'rb') as f:
                    self.ids = pickle.load(f)
                self.embeddings = np.load(EMB_ARRAY_FILE)
                return
            except:
                pass
        self.index = faiss.IndexFlatIP(self.dim)
        self.embeddings = np.zeros((0, self.dim), dtype='float32')

    def upsert(self, id_str, emb):
        if id_str in self.ids:
            idx = self.ids.index(id_str)
            self.embeddings[idx] = emb
            self._rebuild_index()
        else:
            self.ids.append(id_str)
            self.embeddings = np.vstack([self.embeddings, emb.reshape(1, -1)])
            self.index.add(emb.reshape(1, -1))

    def query(self, emb, top_k=10):
        if len(self.ids) == 0:
            return []
        faiss.normalize_L2(emb)
        faiss.normalize_L2(self.embeddings)
        D, I = self.index.search(emb.reshape(1, -1), min(top_k, len(self.ids)))
        return [(self.ids[idx], float(dist)) for dist, idx in zip(D[0], I[0]) if idx >= 0]

    def _rebuild_index(self):
        self.index = faiss.IndexFlatIP(self.dim)
        if len(self.embeddings) > 0:
            self.index.add(self.embeddings)

    def persist(self):
        faiss.write_index(self.index, FAISS_INDEX_FILE)
        np.save(EMB_ARRAY_FILE, self.embeddings)
        with open(IDS_FILE, 'wb') as f:
            pickle.dump(self.ids, f)

faiss_mgr = FaissIndexManager()

def compute_embedding(text):
    emb = embedder.encode([text], convert_to_numpy=True)[0].astype('float32')
    faiss.normalize_L2(emb)
    return emb