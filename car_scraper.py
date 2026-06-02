"""
car_scraper.py - Real car data scraper for engine health comparison
"""

import re
import logging
import requests
from bs4 import BeautifulSoup
from typing import Dict, Optional, List, Tuple
from datetime import datetime
import time
from urllib.parse import quote

logger = logging.getLogger(__name__)

class CarDataScraper:
    """Scrapes real car specifications from multiple sources"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        })
        
    def get_car_specs(self, brand: str, model: str, year: int) -> Optional[Dict]:
        """
        Fetch real car specifications from multiple sources.
        Returns dict with specs like horsepower, engine specs, etc.
        """
        brand = brand.lower().strip()
        model = model.lower().strip()
        
        # Try multiple sources
        specs = None
        
        # Source 1: Car.info API (free, structured data)
        specs = self._scrape_carinfo(brand, model, year)
        if specs:
            return specs
            
        # Source 2: UltimateSpecs
        specs = self._scrape_ultimatespecs(brand, model, year)
        if specs:
            return specs
            
        # Source 3: AutoData.net
        specs = self._scrape_autodata(brand, model, year)
        if specs:
            return specs
            
        return None
    
    def _scrape_carinfo(self, brand: str, model: str, year: int) -> Optional[Dict]:
        """Scrape from car.info (good structured data)"""
        try:
            # Search for the car
            search_url = f"https://www.car.info/en-se/{brand}/{model}"
            resp = self.session.get(search_url, timeout=10)
            
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                
                # Find year-specific specs
                specs = self._extract_carinfo_specs(soup, year)
                if specs:
                    logger.info(f"Found specs from car.info for {brand} {model} {year}")
                    return specs
                    
        except Exception as e:
            logger.debug(f"car.info scrape failed: {e}")
        return None
    
    def _scrape_ultimatespecs(self, brand: str, model: str, year: int) -> Optional[Dict]:
        """Scrape from ultimatespecs.com"""
        try:
            # Format: https://www.ultimatespecs.com/car-specs/{brand}/{model}
            brand_formatted = brand.replace(' ', '-')
            model_formatted = model.replace(' ', '-')
            url = f"https://www.ultimatespecs.com/car-specs/{brand_formatted}/{model_formatted}"
            
            resp = self.session.get(url, timeout=10)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                specs = self._extract_ultimatespecs_data(soup, year)
                if specs:
                    logger.info(f"Found specs from UltimateSpecs for {brand} {model} {year}")
                    return specs
                    
        except Exception as e:
            logger.debug(f"UltimateSpecs scrape failed: {e}")
        return None
    
    def _scrape_autodata(self, brand: str, model: str, year: int) -> Optional[Dict]:
        """Scrape from auto-data.net"""
        try:
            # Search query
            query = f"{year} {brand} {model} specifications"
            encoded_query = quote(query)
            url = f"https://www.auto-data.net/en/search?q={encoded_query}"
            
            resp = self.session.get(url, timeout=10)
            if resp.status_code == 200:
                soup = BeautifulSoup(resp.text, 'html.parser')
                specs = self._extract_autodata_specs(soup, brand, model, year)
                if specs:
                    logger.info(f"Found specs from AutoData for {brand} {model} {year}")
                    return specs
                    
        except Exception as e:
            logger.debug(f"AutoData scrape failed: {e}")
        return None
    
    def _extract_carinfo_specs(self, soup: BeautifulSoup, year: int) -> Optional[Dict]:
        """Extract specs from car.info page"""
        specs = {}
        
        # Find specification table
        spec_rows = soup.find_all('div', class_='specs-row')
        
        for row in spec_rows:
            label_elem = row.find('div', class_='specs-label')
            value_elem = row.find('div', class_='specs-value')
            
            if label_elem and value_elem:
                label = label_elem.text.strip().lower()
                value = value_elem.text.strip()
                
                if 'horsepower' in label or 'power' in label:
                    hp = self._extract_number(value)
                    if hp:
                        specs['horsepower'] = hp
                elif 'engine' in label and 'size' in label:
                    engine_cc = self._extract_number(value)
                    if engine_cc:
                        specs['engine_cc'] = engine_cc
                elif 'torque' in label:
                    torque = self._extract_number(value)
                    if torque:
                        specs['torque'] = torque
                elif 'fuel' in label:
                    specs['fuel_type'] = value.lower()
                    
        return specs if specs else None
    
    def _extract_ultimatespecs_data(self, soup: BeautifulSoup, year: int) -> Optional[Dict]:
        """Extract specs from UltimateSpecs"""
        specs = {}
        
        # Find tables with specifications
        tables = soup.find_all('table', class_='specs')
        
        for table in tables:
            rows = table.find_all('tr')
            for row in rows:
                cells = row.find_all('td')
                if len(cells) >= 2:
                    label = cells[0].text.strip().lower()
                    value = cells[1].text.strip()
                    
                    if 'power' in label and 'hp' in value:
                        hp = self._extract_number(value)
                        if hp:
                            specs['horsepower'] = hp
                    elif 'engine' in label and 'cc' in value:
                        engine_cc = self._extract_number(value)
                        if engine_cc:
                            specs['engine_cc'] = engine_cc
                    elif 'torque' in label:
                        torque = self._extract_number(value)
                        if torque:
                            specs['torque'] = torque
                            
        return specs if specs else None
    
    def _extract_autodata_specs(self, soup: BeautifulSoup, brand: str, model: str, year: int) -> Optional[Dict]:
        """Extract specs from AutoData"""
        specs = {}
        
        # Find links to specific car model
        car_links = soup.find_all('a', href=True)
        
        for link in car_links:
            link_text = link.text.lower()
            if brand.lower() in link_text and model.lower() in link_text and str(year) in link_text:
                car_url = link['href']
                if not car_url.startswith('http'):
                    car_url = 'https://www.auto-data.net' + car_url
                    
                # Fetch the specific car page
                resp = self.session.get(car_url, timeout=10)
                if resp.status_code == 200:
                    car_soup = BeautifulSoup(resp.text, 'html.parser')
                    
                    # Extract spec tables
                    spec_tables = car_soup.find_all('table', class_='cardetail')
                    
                    for table in spec_tables:
                        rows = table.find_all('tr')
                        for row in rows:
                            cells = row.find_all('td')
                            if len(cells) >= 2:
                                label = cells[0].text.strip().lower()
                                value = cells[1].text.strip()
                                
                                if 'power' in label:
                                    hp = self._extract_number(value)
                                    if hp:
                                        specs['horsepower'] = hp
                                elif 'engine code' in label:
                                    specs['engine_code'] = value
                                    
        return specs if specs else None
    
    def _extract_number(self, text: str) -> Optional[float]:
        """Extract numeric value from text"""
        numbers = re.findall(r'[\d,]+\.?\d*', text.replace(',', ''))
        if numbers:
            try:
                return float(numbers[0])
            except ValueError:
                return None
        return None


class EngineHealthAnalyzer:
    """Compares user input against real car data to determine engine health"""
    
    def __init__(self):
        self.scraper = CarDataScraper()
        # Cache for scraped data
        self.cache = {}
        
    def analyze_engine_health(self, car_data: Dict) -> Dict:
        """
        Analyze engine health by comparing user input with real specifications
        
        Args:
            car_data: Dict with brand, model, year, and current sensor readings
            
        Returns:
            Dict with health status, confidence, and detailed analysis
        """
        brand = car_data.get('brand')
        model = car_data.get('model')
        year = int(car_data.get('year', 2020))
        
        # Get real specifications for this car
        cache_key = f"{brand}_{model}_{year}"
        if cache_key not in self.cache:
            self.cache[cache_key] = self.scraper.get_car_specs(brand, model, year)
        
        real_specs = self.cache[cache_key]
        
        if not real_specs:
            # Fallback to heuristic analysis if no real data found
            return self._heuristic_analysis(car_data)
        
        # Compare user's readings against real specifications
        score = 0
        issues = []
        
        # 1. Horsepower comparison
        user_hp = float(car_data.get('horsepower', 0))
        real_hp = real_specs.get('horsepower', 0)
        
        if real_hp > 0 and user_hp > 0:
            hp_diff_percent = abs(user_hp - real_hp) / real_hp * 100
            if hp_diff_percent > 20:
                score += 3
                issues.append(f"Horsepower is {hp_diff_percent:.0f}% {'above' if user_hp > real_hp else 'below'} specification")
            elif hp_diff_percent > 10:
                score += 1
                issues.append(f"Horsepower slightly {'high' if user_hp > real_hp else 'low'}")
        
        # 2. Engine temperature (normal operating temp: 85-95°C)
        temp = float(car_data.get('engine_temp', 0))
        if temp > 110:
            score += 3
            issues.append(f"Engine temperature critical ({temp}°C)")
        elif temp > 100:
            score += 2
            issues.append(f"Engine temperature high ({temp}°C)")
        elif temp > 95:
            score += 1
            issues.append(f"Engine temperature elevated ({temp}°C)")
        
        # 3. Oil pressure (normal: 2.5-4.5 bar at idle, 4-6 bar at higher RPM)
        oil_pressure = float(car_data.get('oil_pressure', 0))
        rpm = float(car_data.get('rpm', 800))
        
        if oil_pressure > 0:
            if rpm < 1200:  # Idle or low RPM
                if oil_pressure < 1.5:
                    score += 3
                    issues.append(f"Oil pressure dangerously low ({oil_pressure} bar)")
                elif oil_pressure < 2.0:
                    score += 2
                    issues.append(f"Oil pressure low ({oil_pressure} bar)")
                elif oil_pressure > 6.0:
                    score += 1
                    issues.append(f"Oil pressure high ({oil_pressure} bar)")
            else:  # Higher RPM
                if oil_pressure < 2.5:
                    score += 3
                    issues.append(f"Oil pressure low at {int(rpm)} RPM ({oil_pressure} bar)")
                elif oil_pressure < 3.5:
                    score += 1
                    issues.append(f"Oil pressure slightly low ({oil_pressure} bar)")
        
        # 4. Coolant temperature (normal: 80-95°C)
        coolant = float(car_data.get('coolant_temp', 0))
        if coolant > 105:
            score += 2
            issues.append(f"Coolant temperature high ({coolant}°C)")
        elif coolant > 95:
            score += 1
        
        # 5. Fuel pressure (normal: 3-5 bar for most cars)
        fuel_pressure = float(car_data.get('fuel_pressure', 0))
        if fuel_pressure > 0:
            if fuel_pressure < 2.5:
                score += 2
                issues.append(f"Fuel pressure low ({fuel_pressure} bar)")
            elif fuel_pressure > 6:
                score += 1
                issues.append(f"Fuel pressure high ({fuel_pressure} bar)")
        
        # 6. Battery voltage (normal: 13.5-14.5V when running)
        voltage = float(car_data.get('battery_voltage', 0))
        if voltage > 0:
            if voltage < 12.0:
                score += 2
                issues.append(f"Battery voltage low ({voltage}V)")
            elif voltage < 13.0:
                score += 1
            elif voltage > 15.0:
                score += 1
                issues.append(f"Battery voltage high ({voltage}V)")
        
        # 7. RPM (compare to real engine specs if available)
        if rpm > 6000:
            score += 1
            issues.append(f"RPM very high ({int(rpm)})")
        elif rpm > 5000 and rpm <= 6000:
            score += 0.5
        
        # 8. Mileage-based wear (higher mileage = more wear)
        mileage = float(car_data.get('mileage', 0))
        if mileage > 200000:
            score += 2
            issues.append(f"High mileage ({int(mileage/1000)}k km - expected wear)")
        elif mileage > 150000:
            score += 1
        elif mileage > 100000:
            score += 0.5
        
        # Determine health status
        if score >= 8:
            status = "Poor"
            confidence = min(98, 70 + (score - 8) * 3)
        elif score >= 4:
            status = "Fair"
            confidence = 65 + (score - 4) * 3
        else:
            status = "Good"
            confidence = 85 + (4 - score) * 2
        
        # Prepare detailed result
        result = {
            'prediction': status,
            'confidence': round(min(99, confidence), 1),
            'score': round(score, 1),
            'issues': issues[:5],  # Limit to top 5 issues
            'real_specs': real_specs if real_specs else None
        }
        
        logger.info(f"Engine analysis for {brand} {model}: {status} (score={score})")
        return result
    
    def _heuristic_analysis(self, car_data: Dict) -> Dict:
        """Fallback heuristic analysis when no real specs available"""
        score = 0
        issues = []
        
        # Basic threshold checks
        temp = float(car_data.get('engine_temp', 0))
        if temp > 110:
            score += 3
            issues.append(f"Engine overheating ({temp}°C)")
        elif temp > 100:
            score += 2
        
        oil = float(car_data.get('oil_pressure', 0))
        if oil < 1.5:
            score += 3
            issues.append(f"Oil pressure critical ({oil} bar)")
        elif oil < 2.0:
            score += 2
        
        coolant = float(car_data.get('coolant_temp', 0))
        if coolant > 105:
            score += 2
        
        voltage = float(car_data.get('battery_voltage', 0))
        if voltage < 12.0:
            score += 2
        elif voltage < 13.0:
            score += 1
        
        mileage = float(car_data.get('mileage', 0))
        if mileage > 200000:
            score += 2
        elif mileage > 150000:
            score += 1
        
        if score >= 7:
            status = "Poor"
            confidence = 75
        elif score >= 3:
            status = "Fair"
            confidence = 70
        else:
            status = "Good"
            confidence = 85
        
        return {
            'prediction': status,
            'confidence': confidence,
            'score': score,
            'issues': issues,
            'real_specs': None
        }