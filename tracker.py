import streamlit as st
import pandas as pd
from datetime import datetime
import matplotlib.pyplot as plt
import time
import re

from database import PriceDatabase
from scraper import AliExpressScraper

st.set_page_config(page_title="AliExpress Price Tracker", page_icon="🛒", layout="wide")

db = PriceDatabase()
scraper = AliExpressScraper()

if 'fetched_options' not in st.session_state:
    st.session_state.fetched_options = None
if 'product_name' not in st.session_state:
    st.session_state.product_name = ""
if 'product_url' not in st.session_state:
    st.session_state.product_url = ""

st.title("🛒 AliExpress Price Tracker")

tab1, tab2, tab3 = st.tabs(["Add Product", "Tracked Products", "Price Charts"])

with tab1:
    st.header("Add New Product")
    st.info("Paste an AliExpress URL, fetch available options, then select which variant to track.")
    
    url = st.text_input("AliExpress Product URL", placeholder="https://www.aliexpress.com/item/...", key="url_input")
    
    if st.button("🔍 Fetch Available Options", type="secondary", use_container_width=True):
        if url and 'aliexpress.com' in url:
            with st.spinner("Fetching product and options..."):
                try:
                    info = scraper.get_product_info(url)
                    if 'error' not in info:
                        st.session_state.fetched_options = info.get('options', {'colors': [], 'sizes': []})
                        st.session_state.product_name = info['name']
                        st.session_state.product_url = url
                        st.success(f"✅ Found: {info['name']}")
                    else:
                        st.error(f"❌ Error: {info.get('error', 'Failed to fetch')}")
                except Exception as e:
                    st.error(f"❌ Error: {str(e)}")
        else:
            st.warning("Please enter a valid AliExpress URL")
    
    if st.session_state.fetched_options:
        st.divider()
        st.subheader("Select Options to Track")
        
        cols = st.columns(2)
        
        with cols[0]:
            colors = st.session_state.fetched_options.get('colors', [])
            if colors:
                selected_color = st.selectbox("Select Color", ["None"] + colors)
            else:
                selected_color = "None"
        
        with cols[1]:
            sizes = st.session_state.fetched_options.get('sizes', [])
            if sizes:
                selected_size = st.selectbox("Select Size", ["None"] + sizes)
            else:
                selected_size = "None"
        
        option_parts = []
        if selected_color and selected_color != "None":
            option_parts.append(f"Color: {selected_color}")
        if selected_size and selected_size != "None":
            option_parts.append(f"Size: {selected_size}")
        
        final_name = st.session_state.product_name
        if option_parts:
            final_name = f"{st.session_state.product_name} - {', '.join(option_parts)}"
        
        st.markdown(f"**Product:** {final_name}")
        
        color_param = selected_color if selected_color != "None" else None
        size_param = selected_size if selected_size != "None" else None
        
        if st.button("🔄 Get Price for Selected Variant", type="secondary", use_container_width=True):
            with st.spinner("Clicking variant options and getting price..."):
                price = scraper.get_variant_price(st.session_state.product_url, color_param, size_param)
                if price > 0:
                    st.session_state.product_price = price
                    st.success(f"Price for selected variant: £{price:.2f}")
                else:
                    st.warning("Could not get variant price, using default price")
                    st.session_state.product_price = 0.0
        
        if 'product_price' not in st.session_state:
            st.session_state.product_price = 0.0
        
        if st.session_state.product_price > 0:
            st.markdown(f"**Price:** £{st.session_state.product_price:.2f}")
        else:
            st.markdown("**Price:** Click 'Get Price for Selected Variant' above")
        
        if st.button("➕ Add to Tracker", type="primary", use_container_width=True):
            if st.session_state.product_price > 0:
                date = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                db.add_product(st.session_state.product_url, final_name, st.session_state.product_price, "GBP", date)
                st.success("✅ Added to tracker!")
                
                st.session_state.fetched_options = None
                st.session_state.product_name = ""
                st.session_state.product_price = 0.0
                st.session_state.product_url = ""
                time.sleep(1)
                st.rerun()
            else:
                st.warning("Please get the price for the selected variant first")

with tab2:
    st.header("Tracked Products")
    
    if st.button("🔄 Refresh All Prices", use_container_width=True):
        with st.spinner("Refreshing prices automatically (clicking variants on page)..."):
            products = db.get_products()
            progress = st.progress(0)
            for i, product in enumerate(products):
                try:
                    name = product[2]
                    url = product[1]
                    
                    color = None
                    size = None
                    color_match = re.search(r'Color:\s*([^,]+)', name)
                    size_match = re.search(r'Size:\s*([^,]+)', name)
                    if color_match:
                        color = color_match.group(1).strip()
                    if size_match:
                        size = size_match.group(1).strip()
                    
                    if color or size:
                        price = scraper.get_variant_price(url, color, size)
                    else:
                        info = scraper.get_product_info(url)
                        price = info['price'] if 'error' not in info else 0
                    
                    if price > 0:
                        db.update_price(product[0], price, 'GBP', datetime.now().strftime('%Y-%m-%d %H:%M:%S'))
                except:
                    pass
                progress.progress((i + 1) / len(products))
            st.success("✅ Prices refreshed!")
            time.sleep(1)
            st.rerun()
    
    products = db.get_products()
    
    if products:
        for product in products:
            with st.container():
                col1, col2, col3, col4, col5 = st.columns([3, 1, 1, 1, 1])
                with col1:
                    st.markdown(f"**[{product[2]}]({product[1]})**")
                    st.caption(f"ID: {product[0]}")
                with col2:
                    st.markdown(f"£{product[3]:.2f}")
                with col3:
                    st.text(product[4])
                with col4:
                    st.caption(product[6])
                with col5:
                    if st.button("🗑️", key=f"delete_{product[0]}", help="Delete"):
                        db.delete_product(product[0])
                        st.rerun()
                st.divider()
    else:
        st.info("No products tracked yet. Add one in the 'Add Product' tab!")

with tab3:
    st.header("Price History Chart")
    
    products = db.get_products()
    if products:
        product_dict = {f"{p[2]} (ID: {p[0]})": p[0] for p in products}
        selected = st.selectbox("Select Product", list(product_dict.keys()))
        
        if selected:
            product_id = product_dict[selected]
            history = db.get_price_history(product_id)
            
            if history and len(history) > 1:
                dates = [h[1] for h in history]
                prices = [h[0] for h in history]
                
                fig, ax = plt.subplots(figsize=(10, 6))
                ax.plot(dates, prices, marker='o', linewidth=2, markersize=8)
                ax.set_xlabel('Date')
                ax.set_ylabel('Price (GBP)')
                ax.set_title(f'Price History')
                plt.xticks(rotation=45)
                plt.tight_layout()
                
                st.pyplot(fig)
                
                st.subheader("Price History")
                hist_df = pd.DataFrame(history, columns=['Price', 'Date'])
                st.dataframe(hist_df, use_container_width=True)
            elif history:
                st.info("Only one price point recorded. Refresh prices to add more data.")
                hist_df = pd.DataFrame(history, columns=['Price', 'Date'])
                st.dataframe(hist_df, use_container_width=True)
            else:
                st.warning("No price history found")
    else:
        st.info("No products to display")
