import sqlite3
import os

class PriceDatabase:
    def __init__(self, db_path="price_tracker.db"):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS products (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE,
                name TEXT,
                current_price REAL,
                currency TEXT,
                date_added TEXT,
                last_updated TEXT
            )
        ''')
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                product_id INTEGER,
                price REAL,
                currency TEXT,
                date TEXT,
                FOREIGN KEY (product_id) REFERENCES products (id)
            )
        ''')
        
        conn.commit()
        conn.close()
    
    def add_product(self, url, name, price, currency, date):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute(
                'INSERT INTO products (url, name, current_price, currency, date_added, last_updated) VALUES (?, ?, ?, ?, ?, ?)',
                (url, name, price, currency, date, date)
            )
            product_id = cursor.lastrowid
            cursor.execute(
                'INSERT INTO price_history (product_id, price, currency, date) VALUES (?, ?, ?, ?)',
                (product_id, price, currency, date)
            )
            conn.commit()
            return product_id
        except sqlite3.IntegrityError:
            cursor.execute('SELECT id FROM products WHERE url = ?', (url,))
            product_id = cursor.fetchone()[0]
            self.update_price(product_id, price, currency, date)
            return product_id
        finally:
            conn.close()
    
    def update_price(self, product_id, price, currency, date):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            'UPDATE products SET current_price = ?, currency = ?, last_updated = ? WHERE id = ?',
            (price, currency, date, product_id)
        )
        cursor.execute(
            'INSERT INTO price_history (product_id, price, currency, date) VALUES (?, ?, ?, ?)',
            (product_id, price, currency, date)
        )
        
        conn.commit()
        conn.close()
    
    def get_products(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('SELECT * FROM products')
        products = cursor.fetchall()
        
        conn.close()
        return products
    
    def get_price_history(self, product_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute(
            'SELECT price, date FROM price_history WHERE product_id = ? ORDER BY date',
            (product_id,)
        )
        history = cursor.fetchall()
        
        conn.close()
        return history
    
    def delete_product(self, product_id):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        cursor.execute('DELETE FROM price_history WHERE product_id = ?', (product_id,))
        cursor.execute('DELETE FROM products WHERE id = ?', (product_id,))
        
        conn.commit()
        conn.close()
