"""
car_image.py  —  robust multi-source car image fetcher with better flexibility
"""

from __future__ import annotations
import re
import time
import logging
import urllib.parse
import random
from typing import Optional, List, Dict
from urllib.parse import quote, urlparse

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

class CarImageFetcher:
    """Multi-source car image fetcher with fallback mechanisms"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.9',
            'Accept-Encoding': 'gzip, deflate, br',
            'DNT': '1',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
    def fetch_image(self, brand: str, model: str, year: int) -> Optional[str]:
        """
        Fetch car image from multiple sources with fallbacks
        Returns URL of the best available image
        """
        brand = brand.strip().title()
        model = model.strip().title()
        
        logger.info(f"Searching images for: {brand} {model} {year}")
        
        # Try multiple sources in order of reliability
        sources = [
            ("Wikimedia Commons", self._from_wikimedia),
            ("Wikipedia", self._from_wikipedia),
            ("Google Images", self._from_google_images),
            ("Bing Images", self._from_bing_images),
            ("Flickr", self._from_flickr),
            ("Unsplash", self._from_unsplash),
            ("Pexels", self._from_pexels),
            ("Pixabay", self._from_pixabay),
        ]
        
        for source_name, source_func in sources:
            try:
                url = source_func(brand, model, year)
                if url and self._validate_image(url):
                    logger.info(f"✓ Found image from {source_name}: {url[:80]}")
                    return url
            except Exception as e:
                logger.debug(f"{source_name} failed: {str(e)[:50]}")
                continue
                
        # Ultimate fallback: use placeholder with car silhouette
        logger.warning(f"No image found for {brand} {model} {year}")
        return self._get_placeholder_image(brand, model, year)
    
    def _validate_image(self, url: str) -> bool:
        """Check if image URL is valid and accessible"""
        try:
            # Quick HEAD request to check if image exists
            resp = self.session.head(url, timeout=5, allow_redirects=True)
            if resp.status_code == 200:
                content_type = resp.headers.get('content-type', '')
                if 'image' in content_type:
                    return True
            return False
        except:
            # If HEAD fails, try a quick GET with stream
            try:
                resp = self.session.get(url, timeout=5, stream=True)
                if resp.status_code == 200 and 'image' in resp.headers.get('content-type', ''):
                    return True
            except:
                pass
            return False
    
    def _from_wikimedia(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Wikimedia Commons"""
        queries = [
            f'"{year}" "{brand}" "{model}" filetype:jpg OR filetype:png',
            f'"{brand} {model}" {year}',
            f'{brand} {model}',
        ]
        
        for query in queries:
            encoded = quote(query)
            url = f"https://commons.wikimedia.org/w/api.php?action=query&list=search&srsearch={encoded}&srnamespace=6&format=json&srlimit=20"
            
            try:
                resp = self.session.get(url, timeout=8)
                data = resp.json()
                hits = data.get('query', {}).get('search', [])
                
                for hit in hits:
                    title = hit.get('title', '')
                    if any(ext in title.lower() for ext in ['.jpg', '.jpeg', '.png', '.webp']):
                        # Get the actual image URL
                        file_name = title.replace('File:', '')
                        image_url = f"https://commons.wikimedia.org/wiki/Special:FilePath/{quote(file_name)}?width=800"
                        return image_url
            except:
                continue
                
        return None
    
    def _from_wikipedia(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Wikipedia infobox image"""
        # Try different article name formats
        articles = [
            f"{brand} {model}",
            f"{brand}_{model}",
            f"{model} ({brand})",
        ]
        
        for article in articles:
            url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(article)}"
            try:
                resp = self.session.get(url, timeout=8)
                data = resp.json()
                
                if 'thumbnail' in data and 'source' in data['thumbnail']:
                    img_url = data['thumbnail']['source']
                    # Get higher resolution version
                    img_url = img_url.replace('/240px-', '/800px-')
                    return img_url
            except:
                continue
                
        return None
    
    def _from_google_images(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Google Images using custom search"""
        query = f"{year} {brand} {model} car exterior"
        
        # Use Google's custom search (you'll need an API key for production)
        # For demo, we'll use a free scraping approach with proper headers
        search_url = "https://www.google.com/search"
        params = {
            'q': query,
            'tbm': 'isch',
            'tbs': 'isz:l',  # Large images
        }
        
        try:
            resp = self.session.get(search_url, params=params, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Extract image URLs from the page
            img_tags = soup.find_all('img')
            for img in img_tags:
                src = img.get('src', '')
                if src and src.startswith('http') and not src.startswith('data:'):
                    if any(size in src for size in ['800', '1024', '1200']):
                        return src
        except:
            pass
            
        return None
    
    def _from_bing_images(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Bing Images"""
        query = f"{year} {brand} {model} car"
        encoded = quote(query)
        url = f"https://www.bing.com/images/search?q={encoded}&first=1&count=10"
        
        try:
            resp = self.session.get(url, timeout=10, headers={'User-Agent': self.session.headers['User-Agent']})
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Find image URLs in the page
            img_containers = soup.find_all('a', class_='thumb')
            for container in img_containers[:5]:
                img_url = container.get('href', '')
                if img_url and img_url.startswith('http'):
                    # Bing images often have redirect URLs, extract actual image URL
                    match = re.search(r'imgurl=([^&]+)', img_url)
                    if match:
                        actual_url = urllib.parse.unquote(match.group(1))
                        if actual_url:
                            return actual_url
        except:
            pass
            
        return None
    
    def _from_flickr(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Flickr (free API without key gives limited results)"""
        query = f"{year} {brand} {model} car"
        encoded = quote(query)
        url = f"https://www.flickr.com/search/?text={encoded}&license=4%2C5%2C9%2C10&sort=relevance"
        
        try:
            resp = self.session.get(url, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Find photo elements
            photos = soup.find_all('div', class_='photo-list-photo-interaction')
            for photo in photos[:3]:
                img = photo.find('img')
                if img and img.get('src'):
                    src = img['src']
                    # Get larger version
                    src = src.replace('_m.', '_b.').replace('_n.', '_b.')
                    return src
        except:
            pass
            
        return None
    
    def _from_unsplash(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Unsplash Source API (free, no API key needed)"""
        query = f"{brand} {model} car"
        encoded = quote(query)
        
        # Unsplash Source API for random relevant images
        # Note: This doesn't guarantee exact model match but gives car images
        url = f"https://source.unsplash.com/800x600/?{encoded},automobile"
        
        # Check if it returns a valid image
        try:
            resp = self.session.head(url, timeout=5)
            if resp.status_code == 200 and 'image' in resp.headers.get('content-type', ''):
                return url
        except:
            pass
            
        return None
    
    def _from_pexels(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Pexels API (free tier available)"""
        # Pexels API requires key, but we can use their search page
        query = f"{brand} {model} car"
        encoded = quote(query)
        url = f"https://www.pexels.com/search/{encoded}/"
        
        try:
            resp = self.session.get(url, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Extract image URLs from photo items
            photos = soup.find_all('img', class_='photo-item__img')
            for photo in photos[:3]:
                src = photo.get('src', '')
                if src and src.startswith('https'):
                    # Get larger version
                    src = src.replace('?auto=compress&cs=tinysrgb&h=350', '?auto=compress&cs=tinysrgb&w=800')
                    return src
        except:
            pass
            
        return None
    
    def _from_pixabay(self, brand: str, model: str, year: int) -> Optional[str]:
        """Fetch from Pixabay (free API, no key needed for search page)"""
        query = f"{brand} {model} car"
        encoded = quote(query)
        url = f"https://pixabay.com/images/search/{encoded}/"
        
        try:
            resp = self.session.get(url, timeout=10)
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # Find image elements
            images = soup.find_all('img', class_='lazyload')
            for img in images[:3]:
                src = img.get('data-src', '') or img.get('src', '')
                if src and 'pixabay' in src and src.startswith('https'):
                    # Get medium size
                    src = src.replace('_150.', '_960.')
                    return src
        except:
            pass
            
        return None
    
    def _get_placeholder_image(self, brand: str, model: str, year: int) -> str:
        """Generate a placeholder image URL with car information"""
        # Use a free car silhouette API or placeholder service
        query = f"{brand} {model}"
        encoded = quote(query)
        
        # Multiple placeholder options
        placeholders = [
            f"https://via.placeholder.com/800x450/1a1a2e/4f7cff?text={brand}+{model}+{year}",
            f"https://placekitten.com/800/450",  # Fallback to something fun
            "https://images.unsplash.com/photo-1494976388531-d1058494cdd8?w=800",  # Generic sports car
            "https://images.unsplash.com/photo-1549317661-bd32c8ce0db2?w=800",  # Classic car
        ]
        
        # Try to get a brand-appropriate placeholder
        brand_placeholders = {
            'Toyota': 'https://images.unsplash.com/photo-1621007947382-bb3c3994e3fb?w=800',
            'BMW': 'https://images.unsplash.com/photo-1555215695-3004980ad54e?w=800',
            'Mercedes': 'https://images.unsplash.com/photo-1617814076367-b759c7d7e738?w=800',
            'Ford': 'https://images.unsplash.com/photo-1551830820-330a71b99659?w=800',
            'Honda': 'https://images.unsplash.com/photo-1580273916550-e323be2ae537?w=800',
            'Volkswagen': 'https://images.unsplash.com/photo-1627651011234-4fc48cfec2cd?w=800',
        }
        
        if brand in brand_placeholders:
            return brand_placeholders[brand]
        
        return random.choice(placeholders)


class GenerationAwareFetcher(CarImageFetcher):
    """Enhanced fetcher that knows about car generations"""
    
    # Generation information for better image search
    GENERATIONS = {
        "toyota corolla": {
            "E210": (2019, 2024, "12th generation"),
            "E170": (2014, 2018, "11th generation"),
            "E140": (2009, 2013, "10th generation"),
        },
        "bmw 3 series": {
            "G20": (2019, 2024, "7th generation"),
            "F30": (2012, 2019, "6th generation"),
            "E90": (2005, 2012, "5th generation"),
        },
        "volkswagen golf": {
            "Mk8": (2020, 2024, "8th generation"),
            "Mk7": (2013, 2019, "7th generation"),
            "Mk6": (2009, 2012, "6th generation"),
        },
    }
    
    def _get_generation_suffix(self, brand: str, model: str, year: int) -> Optional[str]:
        """Get generation code for better search accuracy"""
        key = f"{brand.lower()} {model.lower()}"
        if key in self.GENERATIONS:
            for gen_code, (start, end, _) in self.GENERATIONS[key].items():
                if start <= year <= end:
                    return gen_code
        return None
    
    def fetch_image(self, brand: str, model: str, year: int) -> Optional[str]:
        """Enhanced fetch with generation awareness"""
        # Try generation-specific search first
        gen = self._get_generation_suffix(brand, model, year)
        
        if gen:
            # Search with generation code
            gen_query = f"{brand} {model} {gen} {year}"
            logger.info(f"Trying generation-specific search: {gen_query}")
            
            # Try supercars.net which has generation-specific images
            try:
                url = f"https://www.supercars.net/blog/{brand.lower()}-{model.lower()}-{gen.lower()}/"
                resp = self.session.get(url, timeout=8)
                if resp.status_code == 200:
                    soup = BeautifulSoup(resp.text, 'html.parser')
                    img = soup.find('img', class_='aligncenter')
                    if img and img.get('src'):
                        return img['src']
            except:
                pass
        
        # Fall back to standard search
        return super().fetch_image(brand, model, year)


# Singleton instance for use across the app
_image_fetcher = GenerationAwareFetcher()

def fetch_car_image_url(brand: str, model: str, year: int) -> Optional[str]:
    """
    Public API: Get best available image URL for the car
    """
    return _image_fetcher.fetch_image(brand, model, year)