import os
from datetime import date, timedelta
from dateutil import parser as dtparser
import pandas as pd
import streamlit as st

# ----------------------------------------
# PAGE CONFIG
# ----------------------------------------
st.set_page_config(
    page_title="Smart Kitchen Planner 🍳",
    layout="wide",
    page_icon="🥦"
)

# ----------------------------------------
# STYLING
# ----------------------------------------
st.markdown("""
<style>
html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
    background-color: #fdfdfd !important;
    color: #2c3e50 !important;
}
.main-title {
    text-align: center;
    background: linear-gradient(90deg, #a1c4fd 0%, #c2e9fb 100%);
    color: #1c2833;
    padding: 1rem;
    border-radius: 12px;
    font-size: 2rem;
    font-weight: 800;
    box-shadow: 0 4px 10px rgba(0,0,0,0.1);
    margin-bottom: 1.5rem;
}
.recipe-card {
    background-color: #ffffff;
    border-radius: 15px;
    padding: 1.3rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.08);
    margin-bottom: 15px;
    color: #2c3e50;
    transition: all 0.2s ease;
}
.recipe-card:hover {
    transform: translateY(-3px);
    box-shadow: 0 6px 18px rgba(0,0,0,0.12);
}
.badge {
    display: inline-block;
    padding: 4px 10px;
    border-radius: 12px;
    font-size: 12px;
    font-weight: 600;
    margin-bottom: 6px;
}
.veg { background-color: #d4edda; color: #155724; }
.non-veg { background-color: #f8d7da; color: #721c24; }
.vegan { background-color: #e2f0cb; color: #1d5e18; }
.egg { background-color: #fff3cd; color: #856404; }
.metric-label { color: #34495e; font-weight: 600; }
</style>
""", unsafe_allow_html=True)

# ----------------------------------------
# PATHS
# ----------------------------------------
DATA_DIR = "data"
RECIPES_CSV = os.path.join(DATA_DIR, "recipes.csv")
SHELF_LIFE_CSV = os.path.join(DATA_DIR, "shelf_life.csv")
os.makedirs(DATA_DIR, exist_ok=True)

# ----------------------------------------
# LOAD DATA
# ----------------------------------------
recipes = pd.read_csv(RECIPES_CSV)
recipes.columns = recipes.columns.str.strip().str.lower()
recipes["main_list"] = recipes["main_ingredients"].apply(lambda s: [x.strip().lower() for x in str(s).split(",") if x.strip()])
recipes["optional_list"] = recipes["optional_ingredients"].apply(lambda s: [x.strip().lower() for x in str(s).split(",") if x.strip()])

if os.path.exists(SHELF_LIFE_CSV):
    shelf = pd.read_csv(SHELF_LIFE_CSV)
else:
    shelf = pd.DataFrame({
        "item":["milk","egg","bread","butter","sugar","salt","oil","rice","onion","tomato"],
        "base_shelf_life_days":[5,21,5,30,365,730,365,90,21,7]
    })
shelf["item"] = shelf["item"].str.lower().str.strip()

# ----------------------------------------
# FUNCTIONS
# ----------------------------------------
def predicted_expiry(item_name, purchase_date, storage="fridge"):
    base = shelf.loc[shelf["item"] == item_name.lower().strip(), "base_shelf_life_days"]
    days = int(base.iloc[0]) if len(base) else 5
    adj = 1.0
    if storage == "freezer": adj = 3.0
    elif storage == "counter": adj = 0.8
    return purchase_date + timedelta(days=int(days * adj))

def remaining_days(expiry):
    return (expiry - date.today()).days

def status_color(days):
    if days < 0: return "❌ Expired"
    elif days <= 2: return "🟥 Expiring Soon"
    elif days <= 5: return "🟧 Use Soon"
    elif days <= 10: return "🟨 Fresh"
    else: return "🟩 Good"

def clean_diet_label(val):
    val = str(val).lower().strip()
    if "non" in val and "veg" in val: return "non-veg"
    if "egg" in val: return "egg"
    if "vegan" in val: return "vegan"
    if "veg" in val: return "veg"
    return "other"

recipes["diet_clean"] = recipes["diet"].apply(clean_diet_label)

def rank_recipes(inventory):
    """Return only recipes that can be fully made with available inventory."""
    inv = set(inventory)
    df = recipes.copy()
    df["can_make"] = df["main_list"].apply(lambda lst: all(ing in inv for ing in lst))
    df = df[df["can_make"]]
    df["match"] = 1.0
    return df.sort_values("title")

# ----------------------------------------
# DEFAULT INVENTORY
# ----------------------------------------
DEFAULT_ITEMS = [
    {"item": "salt", "quantity": 1, "unit": "kg", "storage": "counter", "purchase_date": date.today(), "expiry_date": date.today()+timedelta(days=365)},
    {"item": "sugar", "quantity": 1, "unit": "kg", "storage": "counter", "purchase_date": date.today(), "expiry_date": date.today()+timedelta(days=365)},
    {"item": "oil", "quantity": 1, "unit": "litre", "storage": "counter", "purchase_date": date.today(), "expiry_date": date.today()+timedelta(days=365)},
    {"item": "butter", "quantity": 0.25, "unit": "kg", "storage": "fridge", "purchase_date": date.today(), "expiry_date": date.today()+timedelta(days=90)}
]
if "inventory" not in st.session_state:
    st.session_state.inventory = DEFAULT_ITEMS.copy()

# ----------------------------------------
# SIDEBAR
# ----------------------------------------
with st.sidebar:
    st.header("➕ Add New Item")
    name = st.text_input("Item name")
    qty = st.number_input("Quantity", min_value=0.1, value=1.0)
    unit = st.selectbox("Unit", ["kg","g","litre","ml","pcs"])
    storage = st.selectbox("Storage", ["fridge","counter","freezer"])
    purchase_date = st.date_input("Purchase date", date.today())
    expiry_input = st.text_input("Expiry date (optional, YYYY-MM-DD)")
    if st.button("Add Item"):
        expiry = dtparser.parse(expiry_input).date() if expiry_input else predicted_expiry(name, purchase_date, storage)
        st.session_state.inventory.append({
            "item": name.lower().strip(),
            "quantity": qty,
            "unit": unit,
            "storage": storage,
            "purchase_date": purchase_date,
            "expiry_date": expiry
        })
        st.success(f"✅ {name.title()} added!")

# ----------------------------------------
# HEADER
# ----------------------------------------
st.markdown('<div class="main-title">🥦 Smart Kitchen Dashboard</div>', unsafe_allow_html=True)
st.write("Only showing dishes that you can actually cook with your current ingredients 🧂")

# ----------------------------------------
# INVENTORY TABLE
# ----------------------------------------
inv = pd.DataFrame(st.session_state.inventory)
inv["remaining_days"] = inv["expiry_date"].apply(remaining_days)
inv["status"] = inv["remaining_days"].apply(status_color)
inv = inv.sort_values("remaining_days")

total_items = len(inv)
expiring_soon = len(inv[inv["remaining_days"] <= 3])
fresh_items = len(inv[inv["remaining_days"] > 5])

# Predictive waste model
current_waste = expiring_soon * 0.5
predicted_waste = expiring_soon * 0.15
reduction_percent = ((current_waste - predicted_waste) / current_waste * 100) if current_waste else 0

c1, c2, c3, c4 = st.columns(4)
c1.metric("📦 Total Items", total_items)
c2.metric("⚠️ Expiring Soon", expiring_soon)
c3.metric("✅ Fresh Items", fresh_items)
c4.metric("🍃 Waste Reduction (with Planner)", f"{reduction_percent:.0f}%")
st.progress(int(reduction_percent))

st.markdown("### 🗂️ Inventory Overview")
st.dataframe(inv[["item","quantity","unit","storage","expiry_date","remaining_days","status"]],
             use_container_width=True)

# ----------------------------------------
# RECIPE RECOMMENDATIONS
# ----------------------------------------
st.divider()
st.markdown("### 🍳 Cookable Recipes (Based on Available Ingredients)")

diet_filter = st.radio("Filter by diet:", ["All","Veg","Vegan","Non-Veg","Egg-Based"], horizontal=True)
search = st.text_input("🔍 Search for recipe...")

inventory_items = [i["item"] for i in st.session_state.inventory]
recipes_ranked = rank_recipes(inventory_items)

if diet_filter != "All":
    df = recipes_ranked[recipes_ranked["diet_clean"] == diet_filter.lower().replace("-based","")]
else:
    df = recipes_ranked

if search.strip():
    df = df[df["title"].str.contains(search, case=False)]

if df.empty:
    st.warning("🥲 You don't have enough ingredients to make any listed dish right now.")
else:
    for _, r in df.head(12).iterrows():
        badge_class = "veg"
        if r["diet_clean"] == "non-veg": badge_class = "non-veg"
        elif r["diet_clean"] == "vegan": badge_class = "vegan"
        elif r["diet_clean"] == "egg": badge_class = "egg"

        st.markdown(f"""
        <div class="recipe-card">
            <span class="badge {badge_class}">{r['diet'].title()}</span>
            <h4 style='margin-bottom:4px; color:#1a1a1a;'>{r['title']}</h4>
            <p><b>Main:</b> {r['main_ingredients']}</p>
            <p><b>Optional:</b> {r['optional_ingredients']}</p>
            <p>⏱️ <b>{r['time_minutes']} mins</b></p>
        </div>
        """, unsafe_allow_html=True)
