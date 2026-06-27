"""
build_open_corpus.py
--------------------------------------------------------------------
Builds the SupplementsRx document corpus from OPEN, redistributable sources,
replacing the proprietary Natural Medicines (NatMedPro) data.

Sources:
  - Wikipedia (English)  -> overview/efficacy/safety prose   [CC BY-SA 4.0, attribute]
  - PubMed (NCBI E-utils) -> research abstracts              [public domain abstracts]

Output (drop-in compatible with the rest of the pipeline):
  ../CorpusData/documents.json      list[{id, herb, section, text}]
  ../CorpusData/corpus.faiss        FAISS L2 index (optional, if deps installed)
  ../CorpusData/bm25_index.pkl      BM25Okapi pickle (optional, if deps installed)

Usage:
  python build_open_corpus.py                 # full build (Wikipedia + PubMed + indexes)
  python build_open_corpus.py --no-pubmed     # Wikipedia only (fast)
  python build_open_corpus.py --no-index      # build documents.json only, skip embeddings
  python build_open_corpus.py --pubmed-per 5  # abstracts per supplement (default 5)

Optional: set an NCBI API key to raise PubMed rate limits:
  export NCBI_API_KEY=your_key
"""

import os, sys, json, time, argparse, urllib.parse, urllib.request
import xml.etree.ElementTree as ET

UA = {"User-Agent": "SupplementsRx-corpus-builder/1.0 (academic project; contact: you@example.com)"}
WIKI_API = "https://en.wikipedia.org/w/api.php"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
NCBI_KEY = os.environ.get("NCBI_API_KEY", "")

# ---- Seed list: common supplements / herbs (edit freely) ----
SUPPLEMENTS = [
    "Creatine","Vitamin D","Vitamin C","Vitamin B12","Magnesium","Zinc","Omega-3 fatty acid",
    "Ashwagandha","Turmeric","Curcumin","Ginkgo biloba","Ginseng","Echinacea","Melatonin",
    "Probiotic","Iron supplement","Calcium","Folate","Vitamin A","Vitamin E","Vitamin K",
    "Niacin","Biotin","Coenzyme Q10","L-theanine","Caffeine","Green tea extract","Garlic",
    "Saffron","St John's wort","Valerian (herb)","Rhodiola rosea","Milk thistle","Saw palmetto",
    "Glucosamine","Chondroitin sulfate","Collagen","Whey protein","Creatine monohydrate",
    "Beta-alanine","Citrulline","L-arginine","Taurine","Glutamine","Vitamin B6","Vitamin B1",
    "Vitamin B2","Selenium","Potassium","Chromium","Copper","Manganese","Iodine","Lutein",
    "Resveratrol","Quercetin","Berberine","Ashwagandha","Maca","Fenugreek","Tribulus terrestris",
    "Fish oil","Flaxseed","Spirulina","Chlorella","Aloe vera","Ginger","Cinnamon","Peppermint",
    "Chamomile","Lavender","Kava","Passionflower","5-Hydroxytryptophan","SAMe","DHEA",
    "Probiotics","Prebiotic","Psyllium","Apple cider vinegar","Bromelain","CoQ10","NAD+",
    "Alpha-lipoic acid","N-acetylcysteine","Magnesium glycinate","Vitamin D3","Cholecalciferol",
]

WIKI_CATEGORIES = [
    "Category:Dietary supplements", "Category:Vitamins", "Category:Amino acids",
    "Category:Herbalism", "Category:Medicinal plants", "Category:Nootropics",
    "Category:Antioxidants", "Category:Essential minerals",
]

def http_get(url, params=None, retries=3, sleep=0.4):
    if params:
        url = url + "?" + urllib.parse.urlencode(params)
    for attempt in range(retries):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read()
        except Exception as e:
            if attempt == retries - 1:
                print(f"  ! request failed: {e}")
                return None
            time.sleep(sleep * (attempt + 1))
    return None

def chunk_text(text, max_words=150):
    words = text.split()
    return [" ".join(words[i:i+max_words]) for i in range(0, len(words), max_words)] if words else []

# ---------- Wikipedia category expansion (to scale the seed list) ----------
def fetch_category_members(category, limit=500):
    """Return article titles that are members of a Wikipedia category."""
    titles, cont = [], None
    while len(titles) < limit:
        params = {"action": "query", "list": "categorymembers", "cmtitle": category,
                  "cmlimit": "500", "cmtype": "page", "format": "json"}
        if cont: params["cmcontinue"] = cont
        raw = http_get(WIKI_API, params)
        if not raw: break
        data = json.loads(raw)
        for m in data.get("query", {}).get("categorymembers", []):
            titles.append(m["title"])
        cont = data.get("continue", {}).get("cmcontinue")
        if not cont: break
        time.sleep(0.2)
    return titles[:limit]

def expand_seed_list(base):
    names = list(dict.fromkeys(base))
    seen = set(n.lower() for n in names)
    for cat in WIKI_CATEGORIES:
        print(f"  expanding from {cat} ...")
        for t in fetch_category_members(cat):
            if ":" in t:  # skip sub-categories / non-article namespaces
                continue
            if t.lower() not in seen:
                seen.add(t.lower()); names.append(t)
    print(f"  expanded seed list to {len(names)} supplements/herbs")
    return names

# ---------- Wikipedia ----------
def fetch_wikipedia(title):
    """Return clean plain-text of a Wikipedia article, or None."""
    params = {
        "action": "query", "prop": "extracts", "explaintext": "1",
        "redirects": "1", "format": "json", "titles": title,
    }
    raw = http_get(WIKI_API, params)
    if not raw:
        return None
    data = json.loads(raw)
    pages = data.get("query", {}).get("pages", {})
    for _, page in pages.items():
        if "missing" in page:
            return None
        return page.get("extract")
    return None

# ---------- PubMed ----------
def search_pubmed(term, retmax=5):
    params = {"db": "pubmed", "term": term, "retmode": "json", "retmax": str(retmax), "sort": "relevance"}
    if NCBI_KEY: params["api_key"] = NCBI_KEY
    raw = http_get(f"{EUTILS}/esearch.fcgi", params)
    if not raw: return []
    try:
        return json.loads(raw)["esearchresult"]["idlist"]
    except Exception:
        return []

def fetch_pubmed_abstracts(pmids):
    if not pmids: return []
    params = {"db": "pubmed", "id": ",".join(pmids), "rettype": "abstract", "retmode": "xml"}
    if NCBI_KEY: params["api_key"] = NCBI_KEY
    raw = http_get(f"{EUTILS}/efetch.fcgi", params)
    if not raw: return []
    out = []
    try:
        root = ET.fromstring(raw)
        for art in root.iter("PubmedArticle"):
            pmid_el = art.find(".//PMID")
            title_el = art.find(".//ArticleTitle")
            abst_parts = [ (a.text or "") for a in art.findall(".//Abstract/AbstractText") ]
            abstract = " ".join(p for p in abst_parts if p).strip()
            if abstract:
                out.append({
                    "pmid": pmid_el.text if pmid_el is not None else "NA",
                    "title": "".join(title_el.itertext()).strip() if title_el is not None else "",
                    "abstract": abstract,
                })
    except Exception as e:
        print(f"  ! pubmed parse error: {e}")
    return out

# ---------- Build ----------
def build(args):
    documents = []
    seen = set()
    supplements = [s for s in dict.fromkeys(SUPPLEMENTS)]  # dedupe, keep order
    if args.expand:
        print("Expanding seed list from Wikipedia categories (for 30k+ corpus)...")
        supplements = expand_seed_list(supplements)
    print(f"Building corpus from {len(supplements)} supplements "
          f"(target ~{args.target} chunks)...")

    for n, name in enumerate(supplements, 1):
        if len(documents) >= args.target:
            print(f"Reached target of {args.target} chunks — stopping early.")
            break
        print(f"[{n}/{len(supplements)}] {name}  (chunks so far: {len(documents)})")
        # --- Wikipedia ---
        text = fetch_wikipedia(name)
        if text:
            for idx, chunk in enumerate(chunk_text(text, 150)):
                documents.append({"id": f"Source: Wikipedia-{name}-Overview-{idx}",
                                   "herb": name, "section": "Wikipedia", "text": chunk})
        time.sleep(0.2)
        # --- PubMed ---
        if not args.no_pubmed:
            ids = search_pubmed(f"{name} supplementation", retmax=args.pubmed_per)
            time.sleep(0.34 if not NCBI_KEY else 0.1)  # respect rate limit
            for art in fetch_pubmed_abstracts(ids):
                key = art["pmid"]
                if key in seen: continue
                seen.add(key)
                for idx, chunk in enumerate(chunk_text(art["abstract"], 150)):
                    documents.append({"id": f"Source: PubMed-{art['pmid']}-Abstract-{idx}",
                                      "herb": name, "section": "PubMed", "text": chunk})
            time.sleep(0.34 if not NCBI_KEY else 0.1)

    os.makedirs("../CorpusData", exist_ok=True)
    out_docs = "../CorpusData/documents.json"
    with open(out_docs, "w", encoding="utf-8") as f:
        json.dump(documents, f, ensure_ascii=False, indent=2)
    print(f"\nWrote {len(documents)} document chunks -> {out_docs}")

    if not args.no_index:
        build_indexes(documents)
    else:
        print("Skipped index build (--no-index).")

def build_indexes(documents):
    try:
        from sentence_transformers import SentenceTransformer
        import faiss, numpy as np, pickle
        from rank_bm25 import BM25Okapi
    except ImportError as e:
        print(f"\n[index] Skipping FAISS/BM25 build — missing dep: {e}")
        print("        pip install sentence-transformers faiss-cpu rank_bm25")
        return
    texts = [d["text"] for d in documents]
    print("[index] Embedding with all-MiniLM-L6-v2 ...")
    model = SentenceTransformer("all-MiniLM-L6-v2")
    emb = model.encode(texts, convert_to_numpy=True, show_progress_bar=True)
    index = faiss.IndexFlatL2(emb.shape[1])
    index.add(emb)
    faiss.write_index(index, "../CorpusData/corpus.faiss")
    print("[index] Wrote ../CorpusData/corpus.faiss")
    tokenized = [t.lower().split() for t in texts]
    with open("../CorpusData/bm25_index.pkl", "wb") as f:
        pickle.dump(BM25Okapi(tokenized), f)
    print("[index] Wrote ../CorpusData/bm25_index.pkl")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-pubmed", action="store_true", help="Wikipedia only")
    ap.add_argument("--no-index", action="store_true", help="skip FAISS/BM25 build")
    ap.add_argument("--pubmed-per", type=int, default=5, help="abstracts per supplement")
    ap.add_argument("--expand", action="store_true",
                    help="auto-expand the supplement list from Wikipedia categories (needed for 30k+)")
    ap.add_argument("--target", type=int, default=10**9,
                    help="stop once this many document chunks are collected (e.g., 30000)")
    args = ap.parse_args()
    print("=" * 60)
    print("SupplementsRx open corpus builder")
    if args.target < 10**9:
        print(f"Target: {args.target} chunks | expand={args.expand} | pubmed-per={args.pubmed_per}")
        print("Tip for ~30k+: python build_open_corpus.py --expand --pubmed-per 60 --target 30000")
    print("=" * 60)
    build(args)
