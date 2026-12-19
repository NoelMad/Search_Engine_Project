from flask import Flask, render_template, request
import pickle
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
import networkx as nx
import json
import numpy as np
from PIL import Image
from feature_extractor import FeatureExtractor
from datetime import datetime 
from pathlib import Path 

# Point Flask to the parent directory for templates and static folders
app = Flask(__name__, template_folder='../templates', static_folder='../static')

# Base directory of the project (4. Search Engine Application/)
BASE_DIR = Path(__file__).resolve().parent.parent

@app.route("/")
def websearch():
    return render_template("websearch.html")

@app.route("/imagesearch")
def imagesearch():
    return render_template("imagesearch.html")

@app.route("/reverseimagesearch")
def reverseimagesearch():
    return render_template("reverseimagesearch.html")

@app.route("/a")
def a():
    return render_template("A.html")

@app.route("/b")
def b():
    return render_template("B.html")

@app.route("/c")
def c():
    return render_template("C.html")

@app.route("/d")
def d():
    return render_template("D.html")

@app.route("/e")
def e():
    return render_template("E.html")

@app.route("/websearch", methods = ['GET', 'POST'])
@app.route("/results", methods = ['GET', 'POST'])
def web_search():
    if request.method == 'POST':
        query = request.form.get('query', '')
        if query == "":
            return render_template('websearch.html')
        
        websites = [
            'http://localhost:5000/a',
            'http://localhost:5000/b', 
            'http://localhost:5000/c', 
            'http://localhost:5000/d',
            'http://localhost:5000/e'
        ]

        # Check inside the data folder first, then fallback to root
        pickle_path = BASE_DIR / 'data' / 'tokenized_text_pickle.pkl'
        if not pickle_path.exists():
            pickle_path = BASE_DIR / 'tokenized_text_pickle.pkl'
            
        tokenized_text = load_tokenized_text(pickle_path)
        
        tfidf = TfidfVectorizer()
        tfidf_vectors = tfidf.fit_transform([' '.join(tokens) for tokens in tokenized_text])

        query_vector = tfidf.transform([query])
        similarities = cosine_similarity(query_vector, tfidf_vectors)

        if all_zeros(similarities[0]):
            return render_template('notfound.html')

        G = nx.DiGraph()

        for i, link in enumerate(websites):
            G.add_node(link)
            for j, sim in enumerate(similarities[0]):
                if sim > 0 and i != j:
                    G.add_edge(link, websites[j], weight = sim)
        
        pagerank = nx.pagerank(G)
        ranked_results = sorted(pagerank.items(), key=lambda x: x[1], reverse=True)

        top_urls = [x[0] for x in ranked_results if x[1] >= 0.14]
        
        # Format results into dictionaries so results.html can loop through them cleanly
        results = []
        for url in top_urls:
            page_name = url.split('/')[-1].upper()
            results.append({
                'url': url,
                'title': f"Page {page_name}",
                'snippet': f"Relevant match for query '{query}' on page {page_name}."
            })

        return render_template('results.html', results=results, query=query)
    
    # Fallback for GET requests
    return render_template('websearch.html')
        
@app.route("/search_images", methods=["GET", "POST"])
@app.route("/imageresults", methods=["GET", "POST"])
def search_images():
    if request.method == "POST":
        query = request.form.get('query', '').lower()

        if query == "":
            return render_template('imagesearch.html')
        
        json_path = BASE_DIR / 'data' / 'images.json'
        if not json_path.exists():
            json_path = BASE_DIR / 'images.json'

        with open(json_path, 'r') as f:
            image_data = json.load(f)
        
        results = []
        for img in image_data:
            if query in img.get('alt_text', '').lower() or query in img.get('title', '').lower():
                results.append(img)
        
        if len(results) == 0:
            return render_template("notfound.html")
        
        return render_template("imageresults.html", images=results, query=query)
    
    return render_template('imagesearch.html')

# Feature extractor setup with adjusted paths pointing to ../static/
fe = FeatureExtractor()
features = []
img_paths = []

feature_dir = BASE_DIR / 'static' / 'feature'
reverse_store_dir = BASE_DIR / 'static' / 'reverse_img_store'

for feature_path in feature_dir.glob("*.npy"):
    features.append(np.load(feature_path))
    img_paths.append(reverse_store_dir / (feature_path.stem + '.jpg'))

if features:
    features = np.array(features)
else:
    features = np.array([])

@app.route("/reverseimagesearchresult", methods = ['GET', 'POST'])
def reverseimagesearchresult():
    if request.method == 'POST':
        if 'query_img' not in request.files:
            return render_template('reverseimagesearch.html')
            
        file = request.files['query_img']
        if file.filename == '':
            return render_template('reverseimagesearch.html')

        img = Image.open(file.stream)
        timestamp = datetime.now().isoformat().replace(":", '.')
        uploaded_filename = f"{timestamp}_{file.filename}"
        
        uploaded_img_dir = BASE_DIR / 'static' / 'uploaded'
        uploaded_img_dir.mkdir(parents=True, exist_ok=True)
        uploaded_img_path = uploaded_img_dir / uploaded_filename
        
        img.save(uploaded_img_path)

        if len(features) == 0:
            return render_template('reverseimagesearch.html', query_path=f'../static/uploaded/{uploaded_filename}', scores=[])

        query_feature = fe.extract(img)
        dists = np.linalg.norm(features - query_feature, axis=1)
        ids = np.argsort(dists)[:3]
        
        scores = [(dists[i], f"/static/reverse_img_store/{img_paths[i].name}") for i in ids]
        
        return render_template('reverseimagesearch.html', 
                              query_path=f"/static/uploaded/{uploaded_filename}",
                              scores=scores)
    else:
        return render_template('reverseimagesearch.html')


def load_tokenized_text(filename):
    with open(filename, 'rb') as f:
        tokenized_text = pickle.load(f)
    return tokenized_text

def all_zeros(l):
    for i in l:
        if i != 0:
            return False
    return True

if __name__ == '__main__':
    app.run(debug=True)