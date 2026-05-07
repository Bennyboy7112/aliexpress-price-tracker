import re
from datetime import datetime
from playwright.sync_api import sync_playwright
import time
import os
from openai import OpenAI
from bs4 import BeautifulSoup
import json

class AliExpressScraper:
    def __init__(self):
        self.user_agent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
        api_key = os.environ.get('OPENROUTER_API_KEY', '')
        self.client = OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key
        ) if api_key else None
    
    def get_product_info(self, url):
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1920, 'height': 1080},
                    locale='en-GB',
                    timezone_id='Europe/London'
                )
                page = context.new_page()
                
                page.goto(url, wait_until='domcontentloaded', timeout=60000)
                time.sleep(5)
                
                page.evaluate("window.scrollTo(0, 400)")
                time.sleep(2)
                
                all_options = self._extract_options_js(page)
                
                html_content = page.content()
                browser.close()
                
                return self.extract_info(html_content, url, all_options)
                
        except Exception as e:
            return {
                'name': 'Error fetching product',
                'price': 0.0,
                'currency': 'GBP',
                'url': url,
                'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                'error': str(e),
                'options': {'colors': [], 'sizes': []}
            }
    
    def get_variant_price(self, url, color=None, size=None):
        """Get the price for a specific variant by clicking the options on the page."""
        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(
                    user_agent=self.user_agent,
                    viewport={'width': 1920, 'height': 1080},
                    locale='en-GB',
                    timezone_id='Europe/London'
                )
                page = context.new_page()
                
                page.goto(url, wait_until='domcontentloaded', timeout=60000)
                time.sleep(3)
                
                page.evaluate("window.scrollTo(0, 400)")
                time.sleep(2)
                
                if color:
                    page.evaluate(f"""
                        () => {{
                            const colorText = '{color}';
                            document.querySelectorAll('[class*="color"], [class*="sku"]').forEach(container => {{
                                const items = container.querySelectorAll('li, div, span, button');
                                items.forEach(item => {{
                                    const text = (item.innerText || '').trim();
                                    const imgAlt = item.querySelector('img') ? item.querySelector('img').alt : '';
                                    if (text === colorText || imgAlt === colorText) {{
                                        item.click();
                                    }}
                                }});
                            }});
                        }}
                    """)
                    time.sleep(2)
                
                if size:
                    page.evaluate(f"""
                        () => {{
                            const sizeText = '{size}';
                            document.querySelectorAll('[class*="size"], [class*="sku"]').forEach(container => {{
                                const items = container.querySelectorAll('li, div, span, button');
                                items.forEach(item => {{
                                    const text = (item.innerText || '').trim();
                                    if (text === sizeText) {{
                                        item.click();
                                    }}
                                }});
                            }});
                        }}
                    """)
                    time.sleep(2)
                
                price = self._extract_price_from_page(page)
                browser.close()
                
                return price
                
        except Exception as e:
            return 0.0
    
    def _extract_price_from_page(self, page):
        try:
            price_text = page.evaluate("""
                () => {
                    const selectors = ['[class*="price"]', '.product-price', '[data-pl="product-price"]'];
                    for (let sel of selectors) {
                        const el = document.querySelector(sel);
                        if (el) return el.innerText;
                    }
                    return '';
                }
            """)
            
            if price_text:
                patterns = [r'[￡£](\d+\.?\d*)', r'(\d+\.?\d*)\s*[￡£]']
                for pattern in patterns:
                    match = re.search(pattern, price_text)
                    if match:
                        return float(match.group(1))
            return 0.0
        except:
            return 0.0
    
    def _extract_options_js(self, page):
        js_code = """
        function() {
            var results = {colors: [], sizes: []};
            try {
                var containers = document.querySelectorAll('[class*="sku"]');
                for (var i = 0; i < containers.length; i++) {
                    var container = containers[i];
                    var label = container.querySelector('[class*="label"], [class*="name"], span');
                    var labelText = label ? String(label.innerText).toLowerCase() : '';
                    
                    var items = container.querySelectorAll('li, div, span');
                    for (var j = 0; j < items.length; j++) {
                        var item = items[j];
                        var text = String(item.innerText || '').trim();
                        var imgAlt = item.querySelector('img') ? String(item.querySelector('img').alt || '') : '';
                        var finalText = imgAlt || text;
                        
                        if (finalText && finalText.length > 1 && finalText.length < 25) {
                            if (labelText.indexOf('color') > -1) {
                                if (results.colors.indexOf(finalText) === -1) results.colors.push(finalText);
                            } else if (labelText.indexOf('size') > -1) {
                                if (results.sizes.indexOf(finalText) === -1) results.sizes.push(finalText);
                            }
                        }
                    }
                }
            } catch(e) {}
            return results;
        }
        """
        try:
            return page.evaluate(js_code)
        except:
            return {'colors': [], 'sizes': []}
    
    def extract_info(self, html, url, all_options=None):
        soup = BeautifulSoup(html, 'html.parser')
        
        for script in soup(['script', 'style', 'noscript']):
            script.decompose()
        
        name = self.extract_name(soup)
        price = self.extract_price(soup)
        
        if all_options is None:
            all_options = {'colors': [], 'sizes': []}
        
        ai_result = self.extract_with_ai(soup.get_text(), url)
        
        if ai_result.get('options', {}).get('colors'):
            all_options['colors'] = ai_result['options']['colors']
        if ai_result.get('options', {}).get('sizes'):
            all_options['sizes'] = ai_result['options']['sizes']
        
        if price == 0:
            price = ai_result.get('price', 0)
        
        if name == 'Unknown Product' or name == 'Extraction failed':
            name = ai_result.get('name', 'Unknown Product')
        
        return {
            'name': name[:200],
            'price': price,
            'currency': 'GBP',
            'url': url,
            'date': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'options': all_options
        }
    
    def extract_name(self, soup):
        bad_texts = ['javascript', 'not support', 'enable javascript', 'browser does not']
        
        selectors = [
            'h1[data-pl="product-title"]',
            'h1.product-title',
            'h1[class*="title"]',
            '.product-title',
            'h1'
        ]
        
        for selector in selectors:
            elements = soup.select(selector)
            for elem in elements:
                text = elem.get_text(strip=True)
                if len(text) > 10 and not any(bad in text.lower() for bad in bad_texts):
                    return text
        
        title_tag = soup.find('meta', property='og:title')
        if title_tag:
            return title_tag.get('content', 'Unknown Product')
        
        return 'Unknown Product'
    
    def extract_price(self, soup):
        text = soup.get_text()
        
        patterns = [
            r'[￡£](\d+\.?\d*)',
            r'Price\s*[:\-]?\s*[￡£](\d+\.?\d*)',
            r'[￡£]\s*(\d+\.?\d*)',
        ]
        
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    return float(match.group(1))
                except:
                    pass
        
        return 0.0
    
    def extract_with_ai(self, text, url):
        if not self.client:
            return {'name': 'Unknown Product', 'price': 0.0, 'options': {'colors': [], 'sizes': []}}
        try:
            clean_text = re.sub(r'\s+', ' ', text)
            
            prompt = f"""
Extract product info from AliExpress UK page (prices in GBP/￡).

Return ONLY valid JSON with:
- "name": product title
- "colors": array of ALL colors 
- "sizes": array of ALL sizes
- "price": current price in GBP (number, no ￡ symbol)

Text (first 10000 chars):
{clean_text[:10000]}

JSON:
"""
            
            response = self.client.chat.completions.create(
                model="google/gemini-2.0-flash-001",
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                response_format={"type": "json_object"}
            )
            
            content = response.choices[0].message.content.strip()
            
            try:
                result = json.loads(content)
                if isinstance(result, dict):
                    colors = [str(c).strip() for c in result.get('colors', []) if str(c).strip() and len(str(c)) < 25]
                    sizes = [str(s).strip() for s in result.get('sizes', []) if str(s).strip() and len(str(s)) < 25]
                    name = str(result.get('name', 'Unknown Product'))
                    price = float(result.get('price', 0))
                    
                    bad_phrases = ['javascript', 'not support', 'enable', 'browser']
                    if any(phrase in name.lower() for phrase in bad_phrases):
                        name = 'Unknown Product'
                    
                    return {
                        'name': name[:200],
                        'price': price,
                        'options': {
                            'colors': list(set(colors))[:40],
                            'sizes': list(set(sizes))[:40]
                        }
                    }
            except:
                pass
            
            return {'name': 'Unknown Product', 'price': 0.0, 'options': {'colors': [], 'sizes': []}}
            
        except Exception as e:
            return {'name': 'Unknown Product', 'price': 0.0, 'options': {'colors': [], 'sizes': []}}
