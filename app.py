# ============================================================
# CARRY-ON CURATOR - app.py
# ============================================================
# HOW TO RUN:
#   1. Open your terminal (Command Prompt or PowerShell)
#   2. Run: pip install streamlit
#   3. Run: streamlit run app.py
#   4. The app will open automatically in your browser
# ============================================================

import streamlit as st
import random
import json
from datetime import datetime, timedelta

# ── Page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="Carry-On Curator",
    page_icon="🧳",
    layout="wide",
)

# ── Custom CSS for a cleaner look ────────────────────────────
st.markdown("""
<style>
    .main-title {
        font-size: 2.8rem;
        font-weight: 800;
        color: #1a1a2e;
        margin-bottom: 0.2rem;
    }
    .sub-title {
        font-size: 1.1rem;
        color: #555;
        margin-bottom: 2rem;
    }
    .section-header {
        font-size: 1.4rem;
        font-weight: 700;
        color: #16213e;
        border-left: 4px solid #e94560;
        padding-left: 10px;
        margin: 1.5rem 0 1rem 0;
    }
    .item-card {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 12px 16px;
        margin-bottom: 8px;
        border: 1px solid #e0e0e0;
    }
    .suitcase-grid {
        font-family: monospace;
        font-size: 0.85rem;
        background: #1a1a2e;
        color: #00d4aa;
        padding: 16px;
        border-radius: 8px;
        line-height: 1.6;
    }
    .badge-wear { background:#2ecc71; color:white; padding:2px 8px; border-radius:12px; font-size:0.75rem; }
    .badge-pack { background:#3498db; color:white; padding:2px 8px; border-radius:12px; font-size:0.75rem; }
    .badge-swap { background:#e74c3c; color:white; padding:2px 8px; border-radius:12px; font-size:0.75rem; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# MOCK VISION CLASSIFIER
# Simulates detecting clothing items from an uploaded image
# ============================================================
CLOTHING_CATALOG = [
    "Chunky Knit Sweater", "Denim Jacket", "Rain Jacket",
    "Merino Wool Top", "Linen Shirt", "Button-Down Oxford",
    "Black Jeans", "Chino Trousers", "Jogger Pants",
    "Little Black Dress", "Midi Skirt", "Blazer",
    "Ankle Boots", "White Sneakers", "Loafers",
    "Puffer Vest", "Cardigan", "Turtleneck",
    "Graphic Tee", "Tank Top", "Scarf",
]

CATEGORIES = ["Top", "Bottom", "Outerwear", "Shoes", "Dress/Skirt", "Accessory"]

def mock_vision_classify(seed: int):
    """
    Simulates a Vision AI scanning an uploaded image.
    Returns a list of 8-12 detected clothing items with attributes.
    """
    random.seed(seed)
    items = random.sample(CLOTHING_CATALOG, random.randint(8, 12))
    classified = []
    for name in items:
        # Infer category heuristically from name
        if any(w in name for w in ["Jacket", "Vest", "Puffer", "Blazer", "Cardigan"]):
            cat = "Outerwear"
        elif any(w in name for w in ["Jeans", "Trousers", "Pants", "Skirt"]):
            cat = "Bottom"
        elif any(w in name for w in ["Boots", "Sneakers", "Loafers"]):
            cat = "Shoes"
        elif any(w in name for w in ["Dress", "Midi"]):
            cat = "Dress/Skirt"
        elif any(w in name for w in ["Scarf"]):
            cat = "Accessory"
        else:
            cat = "Top"

        classified.append({
            "name": name,
            "category": cat,
            "bulk_score": round(random.uniform(1.0, 10.0), 1),      # 1=tiny, 10=huge
            "formality_level": random.choice(["Casual", "Smart Casual", "Formal"]),
            "rain_suitability": random.choice([True, False]),
            "versatility_score": round(random.uniform(1.0, 10.0), 1), # 1=one-use, 10=multi-use
        })
    return classified

# ============================================================
# MOCK WEATHER TOOL
# Simulates a weather API response for the destination
# ============================================================
def mock_weather(location: str, days: int):
    """
    Returns simulated weather data.
    Hard-coded to a Seattle-style forecast (mild, rainy).
    """
    base_date = datetime.today()
    forecast = []
    conditions = [
        "Light mist expected in the morning",
        "Overcast with chance of drizzle",
        "Partly cloudy, cool breeze",
        "Scattered showers in the afternoon",
        "Clear morning, rain by evening",
        "Heavy rain, stay prepared",
        "Mild and dry — a rare treat",
    ]
    for i in range(min(days, 7)):
        forecast.append({
            "date": (base_date + timedelta(days=i)).strftime("%a %b %d"),
            "condition": conditions[i % len(conditions)],
            "rain_probability": random.randint(40, 80),
            "high_f": random.randint(48, 58),
            "low_f": random.randint(38, 47),
        })
    return {
        "location": location or "Seattle, WA",
        "summary": "Expect cool, damp weather with frequent light rain. Layering is key.",
        "avg_rain_probability": 60,
        "forecast": forecast,
    }

# ============================================================
# OPTIMIZER ENGINE
# Scores each item and decides: wear / pack / swap
# ============================================================
def optimize_items(items: list, weather: dict, events: str, days: int):
    """
    Scores each clothing item against weather, events, bulk, and versatility.
    Returns enriched items with scores and recommendations.
    """
    # Determine formality need from event description
    events_lower = (events or "").lower()
    if any(w in events_lower for w in ["dinner", "meeting", "business", "conference", "formal", "gala"]):
        needed_formality = "Formal"
    elif any(w in events_lower for w in ["casual", "hiking", "beach", "tour", "sightseeing"]):
        needed_formality = "Casual"
    else:
        needed_formality = "Smart Casual"

    rain_prob = weather["avg_rain_probability"]
    scored = []

    for item in items:
        score = 0.0
        reasons = []

        # ── Weather match (0–30 pts) ──────────────────────────
        if rain_prob >= 50 and item["rain_suitability"]:
            score += 30
            reasons.append("Rain-ready ✓")
        elif rain_prob >= 50 and not item["rain_suitability"]:
            score += 5
            reasons.append("Not rain-friendly ✗")
        else:
            score += 15
            reasons.append("Weather neutral")

        # ── Formality match (0–25 pts) ────────────────────────
        formality_map = {"Casual": 0, "Smart Casual": 1, "Formal": 2}
        item_f = formality_map.get(item["formality_level"], 1)
        need_f = formality_map.get(needed_formality, 1)
        diff = abs(item_f - need_f)
        formality_pts = max(0, 25 - diff * 10)
        score += formality_pts
        if diff == 0:
            reasons.append(f"Perfect formality match ({needed_formality})")
        else:
            reasons.append(f"Formality mismatch ({item['formality_level']} vs {needed_formality})")

        # ── Bulk efficiency (0–25 pts) ────────────────────────
        # Lower bulk = higher score for packing
        bulk_pts = round((10 - item["bulk_score"]) / 10 * 25, 1)
        score += bulk_pts
        reasons.append(f"Bulk score: {item['bulk_score']}/10")

        # ── Versatility (0–20 pts) ────────────────────────────
        vers_pts = round(item["versatility_score"] / 10 * 20, 1)
        score += vers_pts
        reasons.append(f"Versatility: {item['versatility_score']}/10")

        score = round(score, 1)

        # ── Decision logic ────────────────────────────────────
        if item["category"] == "Outerwear" and item["bulk_score"] >= 7:
            decision = "Wear on Plane"
            decision_reason = "Bulky outerwear — better worn than packed."
        elif score >= 60:
            decision = "Pack"
            decision_reason = "High utility for this trip."
        elif score >= 40:
            decision = "Pack"
            decision_reason = "Decent fit — worth bringing."
        else:
            decision = "Swap"
            decision_reason = "Low score for this destination. Consider a replacement."

        scored.append({**item, "score": score, "decision": decision,
                       "reasons": reasons, "decision_reason": decision_reason})

    # Sort: Wear first, then Pack, then Swap; within group by score desc
    order = {"Wear on Plane": 0, "Pack": 1, "Swap": 2}
    scored.sort(key=lambda x: (order[x["decision"]], -x["score"]))
    return scored, needed_formality

# ============================================================
# SWAP SUGGESTIONS
# ============================================================
SWAP_MAP = {
    "Top":        ("Merino Wool Long-Sleeve", "Lightweight, warm, odor-resistant — ideal for travel"),
    "Bottom":     ("Dark Slim-Fit Jeans", "Dress up or down; hides wear on long travel days"),
    "Outerwear":  ("Packable Rain Jacket", "Compresses to fist-size; perfect for rainy destinations"),
    "Shoes":      ("Waterproof Chelsea Boots", "Stylish and rain-proof for city exploration"),
    "Dress/Skirt":("Jersey Wrap Dress", "Wrinkle-resistant, packs flat, works for any occasion"),
    "Accessory":  ("Lightweight Merino Scarf", "Doubles as a blanket on the plane"),
}

def generate_swaps(scored_items: list):
    swaps = []
    for item in scored_items:
        if item["decision"] == "Swap":
            replacement, reason = SWAP_MAP.get(item["category"], ("Versatile Alternative", "Better overall utility"))
            swaps.append({
                "remove": item["name"],
                "replace_with": replacement,
                "reason": reason,
                "score_was": item["score"],
            })
    return swaps

# ============================================================
# ASCII SUITCASE GRID (6×6)
# ============================================================
EMOJI_MAP = {
    "Outerwear":  "🧥",
    "Top":        "👕",
    "Bottom":     "👖",
    "Shoes":      "👟",
    "Dress/Skirt":"👗",
    "Accessory":  "🧣",
}

def build_suitcase_grid(packed_items: list):
    """
    Creates a simple 6×6 ASCII art suitcase layout.
    Each cell represents a packed item.
    """
    lines = []
    lines.append("┌─────────────────────────────────────┐")
    lines.append("│         YOUR CARRY-ON SUITCASE      │")
    lines.append("│   ┌───────────────────────────────┐  │")

    # Fill grid slots
    symbols = []
    for item in packed_items:
        emoji = EMOJI_MAP.get(item["category"], "📦")
        short = item["name"][:8].ljust(8)
        symbols.append(f"{emoji} {short}")

    # Pad to 12 slots (6 cols × 2 rows visible)
    while len(symbols) < 12:
        symbols.append("  ------  ")

    # Build rows of 3 items each
    rows = [symbols[i:i+3] for i in range(0, min(len(symbols), 12), 3)]
    for row in rows[:4]:  # max 4 rows
        cells = "  │  ".join(f"{c:<10}" for c in row)
        lines.append(f"   │  {cells}  │")
        lines.append("   │                               │")

    lines.append("   └───────────────────────────────┘")
    lines.append("└─────────────────────────────────────┘")
    lines.append(f"   Packed: {len(packed_items)} items")
    return "\n".join(lines)

# ============================================================
# STREAMLIT UI
# ============================================================

st.markdown('<div class="main-title">🧳 Carry-On Curator</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Pack smarter. Travel lighter. Never check a bag again.</div>', unsafe_allow_html=True)
st.divider()

# ── Sidebar: Trip Details ────────────────────────────────────
with st.sidebar:
    st.header("✈️ Trip Details")
    location   = st.text_input("Destination", placeholder="e.g. Seattle, WA")
    days       = st.number_input("Trip Length (days)", min_value=1, max_value=30, value=5)
    temperature= st.text_input("Expected Temperature", placeholder="e.g. 45–55°F / Cool")
    events     = st.text_area("Planned Events / Activities",
                              placeholder="e.g. business meetings Monday, hiking Tuesday, casual dinners",
                              height=120)
    st.divider()
    st.caption("📸 Upload your clothing image on the main panel →")

# ── Main Panel ───────────────────────────────────────────────
col_upload, col_preview = st.columns([1, 1])

with col_upload:
    st.markdown('<div class="section-header">📸 Upload Your Clothing Photo</div>', unsafe_allow_html=True)
    uploaded_file = st.file_uploader(
        "Snap a photo of your clothes laid out on your bed",
        type=["jpg", "jpeg", "png", "webp"],
        help="A flat-lay photo of everything you're considering packing works best."
    )

with col_preview:
    if uploaded_file:
        st.image(uploaded_file, caption="Your uploaded wardrobe", use_container_width=True)
    else:
        st.info("👆 Upload a clothing photo to get started.")

st.divider()

# ── CTA Button ───────────────────────────────────────────────
run_btn = st.button("✨ Optimize My Carry-On", type="primary", use_container_width=True)

# ── Results ──────────────────────────────────────────────────
if run_btn:
    if not uploaded_file:
        st.error("Please upload a clothing image first!")
        st.stop()

    with st.spinner("🔍 Scanning your wardrobe with AI vision..."):
        seed = hash(uploaded_file.name) % 10000
        raw_items = mock_vision_classify(seed)

    with st.spinner("🌦️ Fetching weather forecast..."):
        weather = mock_weather(location, int(days))

    with st.spinner("⚡ Running optimization engine..."):
        scored_items, needed_formality = optimize_items(raw_items, weather, events, int(days))
        swaps = generate_swaps(scored_items)

    packed_items = [i for i in scored_items if i["decision"] == "Pack"]
    wear_items   = [i for i in scored_items if i["decision"] == "Wear on Plane"]
    swap_items   = [i for i in scored_items if i["decision"] == "Swap"]

    st.success(f"✅ Analysis complete! Found {len(raw_items)} items. "
               f"{len(packed_items)} to pack · {len(wear_items)} to wear · {len(swap_items)} to swap.")

    # ────────────────────────────────────────────────────────
    # SECTION 1 — Clothing Inventory Table
    # ────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">👕 Clothing Inventory & Scores</div>', unsafe_allow_html=True)

    badge_html = {"Pack": "badge-pack", "Wear on Plane": "badge-wear", "Swap": "badge-swap"}

    table_data = []
    for item in scored_items:
        table_data.append({
            "Item": item["name"],
            "Category": item["category"],
            "Formality": item["formality_level"],
            "Bulk (1–10)": item["bulk_score"],
            "Versatility (1–10)": item["versatility_score"],
            "Rain OK?": "✅" if item["rain_suitability"] else "❌",
            "Score": item["score"],
            "Decision": item["decision"],
        })

    st.dataframe(
        table_data,
        use_container_width=True,
        column_config={
            "Score": st.column_config.ProgressColumn("Score", min_value=0, max_value=100, format="%.1f"),
            "Bulk (1–10)": st.column_config.NumberColumn(format="%.1f"),
            "Versatility (1–10)": st.column_config.NumberColumn(format="%.1f"),
        },
        hide_index=True,
    )

    # ────────────────────────────────────────────────────────
    # SECTION 2 — Weather Summary
    # ────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🌦️ Weather Forecast</div>', unsafe_allow_html=True)

    wcol1, wcol2 = st.columns([2, 3])
    with wcol1:
        st.info(f"**📍 {weather['location']}**\n\n{weather['summary']}\n\n"
                f"**Avg. Rain Probability:** {weather['avg_rain_probability']}%\n\n"
                f"**Your Trip:** {int(days)} days · {temperature or 'Cool temps expected'}\n\n"
                f"**Event Formality Needed:** {needed_formality}")
    with wcol2:
        for day in weather["forecast"]:
            rp = day["rain_probability"]
            bar = "🟦" * (rp // 20) + "⬜" * (5 - rp // 20)
            st.markdown(f"**{day['date']}** — {day['condition']}  \n"
                        f"🌡️ {day['high_f']}°F / {day['low_f']}°F  |  "
                        f"🌧️ Rain: {rp}%  {bar}")

    # ────────────────────────────────────────────────────────
    # SECTION 3 — Swap Suggestions
    # ────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🔄 Swap Suggestions</div>', unsafe_allow_html=True)

    if swaps:
        for s in swaps:
            with st.container():
                st.warning(
                    f"**Remove:** {s['remove']} *(score: {s['score_was']}/100)*\n\n"
                    f"**Replace with:** {s['replace_with']}\n\n"
                    f"**Why:** {s['reason']}"
                )
    else:
        st.success("Your wardrobe is already well-optimized for this trip — no swaps needed! 🎉")

    # ────────────────────────────────────────────────────────
    # SECTION 4 — Packing Plan
    # ────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">📋 Your Packing Plan</div>', unsafe_allow_html=True)

    pcol1, pcol2, pcol3 = st.columns(3)

    with pcol1:
        st.markdown("### 🛫 Wear on the Plane")
        if wear_items:
            for item in wear_items:
                st.success(f"**{item['name']}**\n\n_{item['decision_reason']}_")
        else:
            st.info("No items flagged to wear on the plane.")

    with pcol2:
        st.markdown("### 🧳 Pack in Bag")
        for item in packed_items:
            st.info(f"**{item['name']}** · Score: {item['score']}/100\n\n_{item['decision_reason']}_")

    with pcol3:
        st.markdown("### ❌ Leave at Home")
        for item in swap_items:
            st.error(f"**{item['name']}**\n\n_{item['decision_reason']}_")

    # JSON export
    packing_plan = {
        "trip": {
            "destination": location or "Not specified",
            "days": int(days),
            "temperature": temperature or "Not specified",
            "events": events or "Not specified",
            "formality_needed": needed_formality,
        },
        "wear_on_plane": [i["name"] for i in wear_items],
        "pack_in_bag": [{"item": i["name"], "score": i["score"]} for i in packed_items],
        "leave_at_home": [i["name"] for i in swap_items],
        "swap_suggestions": [{"remove": s["remove"], "replace_with": s["replace_with"]} for s in swaps],
        "generated": datetime.now().isoformat(),
    }

    st.markdown('<div class="section-header">📄 Packing Plan Export</div>', unsafe_allow_html=True)
    st.json(packing_plan)

    st.download_button(
        label="⬇️ Download Packing Plan (JSON)",
        data=json.dumps(packing_plan, indent=2),
        file_name="carry_on_curator_plan.json",
        mime="application/json",
    )

    # ────────────────────────────────────────────────────────
    # SECTION 5 — ASCII Suitcase Grid
    # ────────────────────────────────────────────────────────
    st.markdown('<div class="section-header">🗂️ Suitcase Layout Visualization</div>', unsafe_allow_html=True)

    all_packed = wear_items + packed_items
    grid_text = build_suitcase_grid(all_packed)

    gcol1, gcol2 = st.columns([1, 1])
    with gcol1:
        st.markdown('<div class="suitcase-grid"><pre>' + grid_text + '</pre></div>', unsafe_allow_html=True)

    with gcol2:
        st.markdown("**Legend:**")
        for cat, emoji in EMOJI_MAP.items():
            count = sum(1 for i in all_packed if i["category"] == cat)
            if count:
                st.markdown(f"{emoji} **{cat}** — {count} item{'s' if count > 1 else ''}")

        st.divider()
        total_bulk = sum(i["bulk_score"] for i in packed_items)
        max_bulk = len(packed_items) * 10 if packed_items else 1
        pct = round(total_bulk / max_bulk * 100)
        st.metric("Suitcase Fullness Estimate", f"{pct}%")
        if pct < 60:
            st.success("Plenty of room — you're a packing pro!")
        elif pct < 85:
            st.warning("Getting full — double-check bulky items.")
        else:
            st.error("⚠️ Risk of overpacking. Consider leaving 1–2 items behind.")

    st.divider()
    st.caption("🧳 Carry-On Curator · Powered by mock AI · No real data sent anywhere · Fully local")

# ── Empty state ──────────────────────────────────────────────
elif not run_btn:
    st.markdown("""
    ### How it works:
    1. **Fill in your trip details** in the left sidebar
    2. **Upload a photo** of your clothes laid out flat
    3. **Click "Optimize My Carry-On"** — our AI does the rest!

    #### What you'll get:
    - 📊 A scored inventory of every item detected
    - 🌦️ Weather-matched recommendations for your destination
    - 🔄 Smart swap suggestions to lighten your load
    - 📋 A complete packing plan you can download
    - 🗂️ A visual suitcase layout so you can pack with confidence
    """)
    st.image(
        "https://images.unsplash.com/photo-1553062407-98eeb64c6a62?w=900&q=80",
        caption="Pack light, travel far.",
        use_container_width=True,
    )
