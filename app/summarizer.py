from typing import List
try:
    from transformers import pipeline
    summarizer = pipeline("summarization")
except:
    summarizer = None

def simple_summarize(texts: List[str], max_sentences=5):
    joined = "\n\n".join(texts)
    if summarizer is not None:
        try:
            out = summarizer(joined, max_length=200, min_length=30, truncation=True)
            return out[0]['summary_text']
        except:
            pass
    sents = []
    for t in texts:
        parts = [s.strip() for s in t.split('.') if s.strip()]
        for p in parts:
            sents.append(p)
            if len(sents) >= max_sentences:
                break
        if len(sents) >= max_sentences:
            break
    return '. '.join(sents) + ('.' if sents else '')