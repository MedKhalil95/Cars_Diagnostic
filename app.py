"""
app.py — Car Engine Health Diagnosis with Real Web Scraping
"""

import sys
import logging
from pathlib import Path

from flask import Flask, render_template, request, jsonify, Response
from flask_caching import Cache

# Add current directory to path
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

# Import the new real scraper
from car_scraper import EngineHealthAnalyzer

# Initialize app
app = Flask(__name__)
app.config["CACHE_TYPE"] = "SimpleCache"
app.config["CACHE_DEFAULT_TIMEOUT"] = 86400
cache = Cache(app)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize the engine health analyzer
analyzer = EngineHealthAnalyzer()

# Import car models and image fetcher
from car_models import CAR_MODELS
from car_image import fetch_car_image_url


@app.route("/")
def index():
    brands = list(CAR_MODELS.keys())
    return render_template(
        "index.html",
        brands=brands,
        car_models=CAR_MODELS,
        engine_types=['Petrol', 'Diesel', 'Hybrid', 'Electric'],
    )


@app.route("/predict", methods=["POST"])
def predict():
    """
    Analyze engine health using real car specifications
    """
    try:
        # Get form data
        if request.is_json:
            data = request.get_json(force=True) or {}
        else:
            data = request.form.to_dict()
        
        logger.info(f"Analyzing engine for: {data.get('brand')} {data.get('model')} {data.get('year')}")
        
        # Convert numeric fields
        numeric_fields = ['year', 'horsepower', 'mileage', 'rpm', 
                         'engine_temp', 'oil_pressure', 'coolant_temp', 
                         'fuel_pressure', 'battery_voltage']
        
        for field in numeric_fields:
            if field in data and data[field]:
                try:
                    data[field] = float(data[field])
                except ValueError:
                    data[field] = 0
        
        # Analyze engine health
        result = analyzer.analyze_engine_health(data)
        
        # Add vehicle info to result
        result['vehicle'] = {
            'brand': data.get('brand'),
            'model': data.get('model'),
            'year': data.get('year')
        }
        
        logger.info(f"Result: {result['prediction']} (confidence: {result['confidence']}%)")
        return jsonify(result)
        
    except Exception as e:
        logger.error(f"Prediction error: {str(e)}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/car-image")
@cache.cached(timeout=86400, query_string=True)
def car_image():
    """Get highly accurate car image URL"""
    brand = request.args.get("brand", "").strip()
    model = request.args.get("model", "").strip()
    year = request.args.get("year", "").strip()
    
    if not brand or not model:
        return jsonify({"error": "brand and model are required"}), 400
    
    try:
        year_int = int(year) if year else None
    except ValueError:
        year_int = None
    
    if not year_int:
        return jsonify({"error": "valid year is required"}), 400
    
    from car_image import fetch_car_image_url
    image_url = fetch_car_image_url(brand, model, year_int)
    
    if image_url:
        import urllib.parse
        proxied_url = "/api/car-image/proxy?url=" + urllib.parse.quote(image_url, safe="")
        return jsonify({
            "image_url": proxied_url,
            "source_url": image_url,
            "source": "Verified image source",
            "verified": True
        })
    else:
        return jsonify({
            "image_url": None,
            "message": f"Could not find verified image for {brand} {model} {year}"
        })

@app.route("/api/car-image/proxy")
def car_image_proxy():
    """Proxy for car images"""
    import urllib.parse
    import requests as req
    
    raw_url = request.args.get("url", "").strip()
    if not raw_url:
        return "Missing url", 400
    
    parsed = urllib.parse.urlparse(raw_url)
    if parsed.scheme != "https":
        return "Only HTTPS URLs allowed", 400
    
    cached = cache.get(f"proxy:{raw_url}")
    if cached:
        return Response(cached[0], content_type=cached[1])
    
    try:
        r = req.get(raw_url, headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
            "Referer": "https://en.wikipedia.org/",
            "Accept": "image/webp,image/apng,image/*,*/*;q=0.8",
        }, timeout=12, allow_redirects=True)
        r.raise_for_status()
        
        ct = r.headers.get("Content-Type", "image/jpeg")
        if not ct.startswith("image/"):
            return "Not an image", 400
        
        cache.set(f"proxy:{raw_url}", (r.content, ct), timeout=86400)
        return Response(r.content, content_type=ct)
    except Exception as e:
        logger.warning(f"Proxy failed for {raw_url[:80]}: {e}")
        return "Image fetch failed", 502


@app.route("/api/car-specs", methods=["GET"])
def get_car_specs():
    """API endpoint to get real car specifications"""
    brand = request.args.get("brand")
    model = request.args.get("model")
    year = request.args.get("year")
    
    if not all([brand, model, year]):
        return jsonify({"error": "Missing required parameters"}), 400
    
    try:
        year = int(year)
        specs = analyzer.scraper.get_car_specs(brand, model, year)
        
        if specs:
            return jsonify({"success": True, "specs": specs})
        else:
            return jsonify({"success": False, "message": "No specifications found"}), 404
    except Exception as e:
        return jsonify({"error": str(e)}), 500


if __name__ == "__main__":
    app.run(debug=True)