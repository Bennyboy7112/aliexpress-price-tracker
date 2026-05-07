import customtkinter as ctk
import tkinter as tk
from tkinter import messagebox, ttk
from datetime import datetime
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import threading

from database import PriceDatabase
from scraper import AliExpressScraper

class PriceTrackerApp:
    def __init__(self):
        self.root = ctk.CTk()
        self.root.title("AliExpress Price Tracker")
        self.root.geometry("1000x700")
        
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        
        self.db = PriceDatabase()
        self.scraper = AliExpressScraper()
        
        self.setup_ui()
        self.load_products()
    
    def setup_ui(self):
        # Main container
        self.main_container = ctk.CTkFrame(self.root)
        self.main_container.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Top frame for adding products
        self.top_frame = ctk.CTkFrame(self.main_container)
        self.top_frame.pack(fill="x", padx=10, pady=10)
        
        self.url_label = ctk.CTkLabel(self.top_frame, text="Product URL:")
        self.url_label.pack(side="left", padx=5)
        
        self.url_entry = ctk.CTkEntry(self.top_frame, width=500)
        self.url_entry.pack(side="left", padx=5, fill="x", expand=True)
        
        self.add_button = ctk.CTkButton(self.top_frame, text="Add Product", command=self.add_product)
        self.add_button.pack(side="left", padx=5)
        
        self.refresh_button = ctk.CTkButton(self.top_frame, text="Refresh Prices", command=self.refresh_prices)
        self.refresh_button.pack(side="left", padx=5)
        
        # Products list frame
        self.list_frame = ctk.CTkFrame(self.main_container)
        self.list_frame.pack(fill="both", expand=True, padx=10, pady=10)
        
        # Treeview for products
        self.tree = ttk.Treeview(self.list_frame, columns=('Name', 'Price', 'Currency', 'Last Updated'), show='tree headings')
        self.tree.heading('#0', text='ID')
        self.tree.heading('Name', text='Product Name')
        self.tree.heading('Price', text='Current Price')
        self.tree.heading('Currency', text='Currency')
        self.tree.heading('Last Updated', text='Last Updated')
        
        self.tree.column('#0', width=50)
        self.tree.column('Name', width=400)
        self.tree.column('Price', width=100)
        self.tree.column('Currency', width=80)
        self.tree.column('Last Updated', width=150)
        
        self.tree.pack(fill="both", expand=True, padx=10, pady=10)
        self.tree.bind('<Double-1>', self.show_price_history)
        
        # Buttons frame
        self.button_frame = ctk.CTkFrame(self.main_container)
        self.button_frame.pack(fill="x", padx=10, pady=10)
        
        self.delete_button = ctk.CTkButton(self.button_frame, text="Delete Selected", command=self.delete_product)
        self.delete_button.pack(side="left", padx=5)
        
        self.history_button = ctk.CTkButton(self.button_frame, text="View Price History", command=self.show_price_history)
        self.history_button.pack(side="left", padx=5)
        
        self.chart_button = ctk.CTkButton(self.button_frame, text="Show Chart", command=self.show_chart)
        self.chart_button.pack(side="left", padx=5)
    
    def add_product(self):
        url = self.url_entry.get().strip()
        if not url:
            messagebox.showerror("Error", "Please enter a product URL")
            return
        
        self.add_button.configure(text="Adding...", state="disabled")
        
        def scrape_and_add():
            try:
                info = self.scraper.get_product_info(url)
                if 'error' in info:
                    self.root.after(0, lambda: messagebox.showerror("Error", f"Failed to fetch product: {info['error']}"))
                else:
                    self.db.add_product(info['url'], info['name'], info['price'], info['currency'], info['date'])
                    self.root.after(0, self.load_products)
                    self.root.after(0, lambda: self.url_entry.delete(0, 'end'))
                    self.root.after(0, lambda: messagebox.showinfo("Success", f"Added: {info['name']}"))
            except Exception as e:
                self.root.after(0, lambda: messagebox.showerror("Error", str(e)))
            finally:
                self.root.after(0, lambda: self.add_button.configure(text="Add Product", state="normal"))
        
        thread = threading.Thread(target=scrape_and_add)
        thread.daemon = True
        thread.start()
    
    def refresh_prices(self):
        self.refresh_button.configure(text="Refreshing...", state="disabled")
        
        def refresh():
            products = self.db.get_products()
            for product in products:
                try:
                    info = self.scraper.get_product_info(product[1])
                    if 'error' not in info:
                        self.db.update_price(product[0], info['price'], info['currency'], info['date'])
                except:
                    pass
            self.root.after(0, self.load_products)
            self.root.after(0, lambda: self.refresh_button.configure(text="Refresh Prices", state="normal"))
        
        thread = threading.Thread(target=refresh)
        thread.daemon = True
        thread.start()
    
    def load_products(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        
        products = self.db.get_products()
        for product in products:
            self.tree.insert('', 'end', text=str(product[0]), values=(product[2], f"{product[3]:.2f}", product[4], product[6]))
    
    def delete_product(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a product to delete")
            return
        
        if messagebox.askyesno("Confirm", "Delete selected product?"):
            for item in selected:
                product_id = int(self.tree.item(item)['text'])
                self.db.delete_product(product_id)
            self.load_products()
    
    def show_price_history(self, event=None):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a product")
            return
        
        product_id = int(self.tree.item(selected[0])['text'])
        history = self.db.get_price_history(product_id)
        
        if not history:
            messagebox.showinfo("Info", "No price history available")
            return
        
        history_window = ctk.CTkToplevel(self.root)
        history_window.title("Price History")
        history_window.geometry("500x400")
        
        text_widget = ctk.CTkTextbox(history_window, width=480, height=380)
        text_widget.pack(padx=10, pady=10, fill="both", expand=True)
        
        text_widget.insert("end", f"Price History for Product ID {product_id}\n\n")
        for price, date in history:
            text_widget.insert("end", f"{date}: ${price:.2f}\n")
        
        text_widget.configure(state="disabled")
    
    def show_chart(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showwarning("Warning", "Please select a product")
            return
        
        product_id = int(self.tree.item(selected[0])['text'])
        history = self.db.get_price_history(product_id)
        
        if not history or len(history) < 2:
            messagebox.showinfo("Info", "Need at least 2 price points to show chart")
            return
        
        chart_window = ctk.CTkToplevel(self.root)
        chart_window.title("Price Chart")
        chart_window.geometry("800x600")
        
        fig, ax = plt.subplots(figsize=(10, 6))
        dates = [h[1] for h in history]
        prices = [h[0] for h in history]
        
        ax.plot(dates, prices, marker='o')
        ax.set_xlabel('Date')
        ax.set_ylabel('Price (USD)')
        ax.set_title(f'Price History - Product ID {product_id}')
        plt.xticks(rotation=45)
        plt.tight_layout()
        
        canvas = FigureCanvasTkAgg(fig, master=chart_window)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=10, pady=10)
    
    def run(self):
        self.root.mainloop()

if __name__ == "__main__":
    app = PriceTrackerApp()
    app.run()
