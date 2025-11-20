#!/usr/bin/env python3
"""
modern.py - Fixed WhatsApp-style Tourism Chatbot UI (offline DB)

Features:
- Robust responsive two-column layout (sidebar + chat)
- Stable ScrollableFrame for messages (auto-resize + autoscroll)
- Left = bot bubbles, Right = user bubbles, timestamps
- Input bar attached to bottom of chat area
- Full offline DB generator (large-ish) recreated from user's provided data
- Settings: reload, regenerate, load DB from file
- Uses uploaded image if available: /mnt/data/4eca8c43-386c-463e-945d-557a229c4aaf.png
- Fallback to legacy Tk UI if CustomTkinter or Pillow missing
- Non-blocking message handling with threads
- Expanded DB with more detailed entries & sample itineraries
"""

from __future__ import annotations
import os
import json
import re
import threading
import time
import traceback
from datetime import date, datetime
from difflib import get_close_matches
from typing import Optional

# UI libs
try:
    import customtkinter as ctk
    from PIL import Image, ImageTk
    import tkinter as tk
    CTK_OK = True
except Exception:
    CTK_OK = False
    import tkinter as tk
    from tkinter import messagebox, filedialog

# -----------------------
# Constants
# -----------------------
DB_FILENAME = "india_tourism_data.json"
UPLOADED_FILE = "/mnt/data/4eca8c43-386c-463e-945d-557a229c4aaf.png"
APP_TITLE = "Tourism AI — Modern (WhatsApp-style)"
WINDOW_GEOMETRY = "1000x760"

# -----------------------
# Utilities
# -----------------------
def normalize(text: Optional[str]) -> str:
    if not text:
        return ""
    t = text.lower()
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t

def detect_days(text: str) -> int:
    t = text.lower()
    if "weekend" in t or re.search(r"\b2[\s-]*day\b", t) or "two day" in t or "2-day" in t:
        return 2
    m = re.search(r"(\d+)\s*[-]?\s*day", t)
    if m:
        try:
            v = int(m.group(1))
            return max(1, min(14, v))
        except Exception:
            pass
    if "3 day" in t or "three day" in t or re.search(r"\b3[\s-]*day\b", t):
        return 3
    return 2

def now_str() -> str:
    return datetime.now().strftime("%H:%M")

# -----------------------
# DB generation (expanded)
# -----------------------
def generate_large_db() -> dict:
    """Generate a fairly comprehensive offline DB for India tourism with extra details."""
    gen_date = date.today().isoformat()
    cities = {}

    def hotel_sample(budget_examples, mid_examples, luxury_examples):
        return {"budget": budget_examples, "mid": mid_examples, "luxury": luxury_examples}

    def add_city(key, name, state, places, food, best_time, adventures, hotels, notes="", itineraries=None, transport=None, recommended_duration=None):
        cities[key] = {
            "name": name,
            "state": state,
            "places": places,
            "food": food,
            "best_time": best_time,
            "adventures": adventures,
            "hotels": hotels,
            "notes": notes,
            "sample_itineraries": itineraries or {},
            "transport": transport or "Train/Flight/Bus",
            "recommended_duration": recommended_duration or "2-3 days"
        }

    # Core cities (detailed)
    add_city(
        "mumbai", "Mumbai", "Maharashtra",
        ["Gateway of India", "Marine Drive", "Chhatrapati Shivaji Maharaj Terminus", "Elephanta Caves", "Juhu Beach", "Siddhivinayak Temple", "Colaba Causeway", "Haji Ali Dargah", "Bandra-Worli Sea Link"],
        ["Vada Pav", "Pav Bhaji", "Bombay Sandwich", "Bhel Puri", "Kebabs at Mohammed Ali Road", "Kala Ghoda cafés"],
        "November to February (pleasant). Monsoon Jun–Sep for heavy rains.",
        ["Heritage walking tours", "Sailing in the Arabian Sea (private charters)", "Street-food walks at Girgaum Chowpatty"],
        hotel_sample(["Hostels in Colaba (₹600–1200)", "Budget hotels in Dadar (₹1000–2000)"],
                     ["3★ near Airport (₹3000–5000)", "Mid-range hotels in Bandra (₹3500–6000)"],
                     ["Sea-facing 5★ hotels in South Mumbai (₹9000+)"]),
        notes="Financial capital; expect traffic; great nightlife and food.",
        itineraries={
            "1": "Day 1: Gateway of India, Colaba, CST, Marine Drive evening.",
            "2": "Day 1: Gateway of India, Colaba, Marine Drive\nDay 2: Juhu Beach, Siddhivinayak, Bandra promenade"
        },
        transport="Local trains + taxis; best to avoid peak hours",
        recommended_duration="2 days"
    )

    add_city(
        "delhi", "Delhi", "Delhi (NCT)",
        ["Red Fort", "India Gate", "Qutub Minar", "Lotus Temple", "Humayun's Tomb", "Chandni Chowk", "Akshardham", "Lodhi Gardens", "Connaught Place"],
        ["Butter Chicken", "Parathas at Chandni Chowk", "Chole Bhature", "Gol Gappe (chaat)", "Kebabs"],
        "October to March (cool and pleasant). Summers Apr–Jun are hot.",
        ["Heritage walks", "Street food tours in Old Delhi", "Cycle tours in central districts"],
        hotel_sample(["Budget hotels near Paharganj (₹700–1500)"],
                     ["Boutique hotels in Connaught Place (₹2500–5000)"],
                     ["Luxury hotels in Chanakyapuri and Aerocity (₹8000+)"]),
        notes="Large metro with excellent rail connectivity; plan for traffic and crowds.",
        itineraries={
            "1": "Day 1: Red Fort, Chandni Chowk (street food), Jama Masjid, evening at India Gate.",
            "2": "Day 1: Red Fort, Chandni Chowk\nDay 2: Qutub Minar, Humayun's Tomb, Lotus Temple/Connaught Place"
        },
        transport="Metro is efficient; auto-rickshaws for short hops",
        recommended_duration="2-3 days"
    )

    add_city(
        "goa", "Goa", "Goa",
        ["Baga Beach", "Calangute", "Candolim", "Fort Aguada", "Old Goa churches", "Palolem", "Dudhsagar Falls", "Anjuna Flea Market"],
        ["Goan Fish Curry", "Prawn Balchao", "Vindaloo", "Bebinca", "Sannas"],
        "November to February (peak). Monsoon Jun–Sep scenic but rough sea.",
        ["Scuba diving", "Parasailing", "Jet skiing", "Catamaran trips", "Beach parties (seasonal)"],
        hotel_sample(["Backpacker hostels ₹600–1200", "Guesthouses ₹1000–2000"],
                     ["Beach resorts ₹3000–5000"],
                     ["Luxury beachfront resorts ₹8000+"]),
        notes="Small state with distinct North & South Goa vibes; nightlife concentrated in the north.",
        itineraries={
            "2": "Day 1: North Goa beaches + Fort Aguada, night markets\nDay 2: Panjim + Old Goa (basilicas) and Dona Paula",
            "3": "Day 1: Baga & watersports\nDay 2: Panjim + Old Goa\nDay 3: South Goa beaches & relaxed day"
        },
        transport="Rent scooters or use taxis; ferries for some spots",
        recommended_duration="2-4 days"
    )

    add_city(
        "jaipur", "Jaipur", "Rajasthan",
        ["Amer Fort", "Hawa Mahal", "City Palace", "Nahargarh Fort", "Jantar Mantar", "Johari Bazaar"],
        ["Dal Baati Churma", "Laal Maas", "Ghevar", "Pyaz Kachori"],
        "October to February (best). Summers very hot.",
        ["Hot air ballooning (seasonal)", "Heritage palace tours", "Walking through bazaars"],
        hotel_sample(["Guesthouses near Old City (₹700–1500)"], ["Boutique havelis (₹2500–5000)"], ["Palace hotels (₹8000+)"]),
        notes="Pink city with forts and royal heritage; great for photographers.",
        itineraries={
            "1": "Day 1: Amer Fort (early), Hawa Mahal, City Palace, evening bazaar.",
            "2": "Day 1: Amer Fort, Jantar Mantar\nDay 2: Shopping & local cuisine experiences"
        },
        transport="Taxis & cycle-rickshaws in Old City",
        recommended_duration="1-2 days"
    )

    add_city(
        "manali", "Manali", "Himachal Pradesh",
        ["Hadimba Temple", "Solang Valley", "Old Manali", "Mall Road", "Rohtang Pass (seasonal)"],
        ["Siddu", "Thukpa", "Momos", "Tibetan breads"],
        "March–June for pleasant weather; Dec–Feb for snow in winter.",
        ["Paragliding", "Skiing (seasonal)", "Trekking", "River rafting", "Camping"],
        hotel_sample(["Backpacker hostels (₹800–1500)"], ["Resorts and guesthouses (₹2500–5000)"], ["Luxury hillside resorts (₹8000+)"]),
        notes="Gateway to high Himalaya; check Rohtang access; altitude considerations.",
        itineraries={
            "2": "Day 1: Local sightseeing – Hadimba, Mall Road\nDay 2: Solang Valley adventures / paragliding"
        },
        transport="Best accessed by bus/car from Kullu or flight to Bhuntar + drive",
        recommended_duration="2-4 days"
    )

    add_city(
        "kerala", "Kerala (state example)", "Kerala",
        ["Munnar", "Alleppey Backwaters", "Kochi (Fort Kochi)", "Thekkady", "Varkala Beach", "Kovalam"],
        ["Appam with stew", "Kerala fish curry", "Puttu and kadala", "Payasam", "Karimeen Pollichathu"],
        "October to March (best). Monsoon Jun–Aug for Ayurveda and greenery.",
        ["Houseboat stays", "Tea plantation walks", "Wildlife safaris in Periyar", "Ayurvedic treatments"],
        hotel_sample(["Homestays & backwater rooms (₹800–1800)"], ["Backwater resorts (₹3000–5000)"], ["Luxury houseboats & resorts (₹9000+)"]),
        notes="Green backwaters and Ayurvedic retreats; great for slow travel.",
        itineraries={
            "3": "Day 1: Kochi (Fort Kochi + Kathakali)\nDay 2: Munnar (tea plantations)\nDay 3: Alleppey houseboat"
        },
        transport="Road travel; ferries between backwater points",
        recommended_duration="3-5 days"
    )

    add_city(
        "ladakh", "Leh-Ladakh", "Ladakh",
        ["Pangong Lake", "Nubra Valley", "Leh Palace", "Magnetic Hill", "Tso Moriri"],
        ["Thukpa", "Momos", "Skyu (traditional)"],
        "June to September (best). Winters roads closed due to snow.",
        ["High-altitude trekking", "Bike trips (Leh-Manali highway)", "Camping by lakes"],
        hotel_sample(["Guesthouses in Leh (₹800–2000)"], ["Comfort lodges (₹3000–5000)"], ["Luxury camps & lodges (₹8000+)"]),
        notes="High altitude — acclimatize and check permits. Limited facilities in remote areas.",
        itineraries={
            "4": "Day 1: Acclimatize in Leh\nDay 2: Leh local\nDay 3: Pangong Lake (overnight)\nDay 4: Nubra Valley"
        },
        transport="Fly to Leh and use shared taxis / bike rentals",
        recommended_duration="3-5 days (plus acclimatization)"
    )

    add_city(
        "agra", "Agra", "Uttar Pradesh",
        ["Taj Mahal", "Agra Fort", "Mehtab Bagh", "Itmad-ud-Daulah"],
        ["Petha", "Mughlai kebabs", "Bedai"],
        "October to March (best).",
        ["Sunrise Taj photography tours"],
        hotel_sample(["Budget stays near Bus Stand (₹600–1500)"], ["Mid-range near Taj (₹2500–4500)"], ["Luxury hotels with Taj views (₹7000+)"]),
        notes="Taj Mahal city — plan sunrise visits early and expect crowds.",
        itineraries={
            "1": "Sunrise at Taj Mahal, Agra Fort, Mehtab Bagh in afternoon."
        },
        transport="Easily accessible by train from Delhi (1.5-3 hours)",
        recommended_duration="1 day"
    )

    add_city(
        "varanasi", "Varanasi", "Uttar Pradesh",
        ["Dashashwamedh Ghat", "Manikarnika Ghat", "Kashi Vishwanath", "Sarnath (nearby)"],
        ["Kachori sabzi", "Banarasi paan", "Malaiyo (seasonal)"],
        "October to March (pleasant).",
        ["Early morning Ganga aarti boat rides", "Temple walks"],
        hotel_sample(["Ghats guesthouses (₹500–1500)"], ["Comfort hotels near ghats (₹2000–4500)"], ["Riverside heritage hotels (₹6000+)"]),
        notes="Ancient living city with spiritual atmosphere; respectful dressing recommended.",
        itineraries={
            "2": "Day 1: Ganga aarti in evening, explore ghats\nDay 2: Early boat ride + Sarnath visit"
        },
        transport="Train/flight to Varanasi, local autos and walking near ghats",
        recommended_duration="1-2 days"
    )

    # More detailed entries added (previous quick_list entries expanded)
    add_city(
        "kolkata", "Kolkata", "West Bengal",
        ["Victoria Memorial", "Howrah Bridge", "Dakshineswar Kali Temple", "Indian Museum", "Park Street", "Kalighat Temple"],
        ["Rosogolla", "Mishti Doi", "Kathi Roll", "Street kathi shops"],
        "October to March (cool and festive season).",
        ["Cultural walks", "Boat rides on Hooghly", "Durga Puja (seasonal)"],
        hotel_sample(["Budget guesthouses near Sudder Street"], ["Boutique hotels in Park Street area"], ["Luxury hotels in Salt Lake & Esplanade"]),
        notes="Cultural capital with colonial architecture and rich Bengali food.",
        itineraries={"2": "Day 1: Victoria Memorial, Park Street, Indian Museum\nDay 2: Dakshineswar + Howrah Bridge stroll"},
        transport="Metro, trams (heritage), taxis",
        recommended_duration="2 days"
    )

    add_city(
        "hyderabad", "Hyderabad", "Telangana",
        ["Charminar", "Golconda Fort", "Ramoji Film City", "Hussain Sagar", "Nehru Zoological Park"],
        ["Hyderabadi Biryani", "Haleem (Ramzan)", "Irani chai and Osmania biscuits"],
        "October to March (pleasant).",
        ["Culinary trails", "Heritage walks", "Shopping at Laad Bazaar"],
        hotel_sample(["Budget hotels in Secunderabad"], ["Comfort hotels in Banjara Hills"], ["Luxury hotels in Jubilee Hills/Airport area"]),
        notes="Blend of Nizam heritage and modern IT hubs; great food and pearls shopping.",
        itineraries={"2": "Day 1: Charminar, Laad Bazaar, evening Hussain Sagar\nDay 2: Golconda Fort, Ramoji Film City (full day)"},
        transport="Metro + taxis; watch for traffic at peak times",
        recommended_duration="2-3 days"
    )

    add_city(
        "chennai", "Chennai", "Tamil Nadu",
        ["Marina Beach", "Kapaleeswarar Temple", "Fort St. George", "San Thome Basilica"],
        ["Idli", "Dosa", "Filter Coffee", "Chennai seafood specialties"],
        "Nov–Feb (best).",
        ["Surfing (seasonal)", "Cultural music & dance shows (seasonal)"],
        hotel_sample(["Budget stays near Egmore"], ["Comfort hotels in T Nagar / Mylapore"], ["Luxury by the coast"]),
        notes="Coastal city with classical arts scene and long sandy beaches.",
        itineraries={"2": "Day 1: Marina Beach, Kapaleeswarar, San Thome\nDay 2: Fort St. George and local markets"},
        transport="Auto-rickshaws, local trains, new metro lines",
        recommended_duration="1-2 days"
    )

    add_city(
        "udaipur", "Udaipur", "Rajasthan",
        ["Lake Pichola", "City Palace", "Jag Mandir", "Fateh Sagar Lake"],
        ["Dal Baati Churma", "Rabri", "Local Rajasthani sweets"],
        "Oct–Mar",
        ["Boating", "Heritage palace walks"],
        hotel_sample(["Budget guesthouses near Old City"], ["Boutique lake-view hotels"], ["Palace hotels and heritage stays"]),
        notes="Romantic lakeside city with palaces and lakeside promenades.",
        itineraries={"2": "Day 1: City Palace + Lake Pichola boat ride\nDay 2: Jag Mandir and local bazaars"},
        transport="Taxis; walkable Old City",
        recommended_duration="2 days"
    )

    add_city(
        "amritsar", "Amritsar", "Punjab",
        ["Golden Temple", "Jallianwala Bagh", "Wagah Border ceremony"],
        ["Amritsari Kulcha", "Lassi", "Chole Bhature"],
        "Oct–Mar",
        ["Heritage & food tours", "Evening ceremonies"],
        hotel_sample(["Budget homestays near Golden Temple"], ["Comfort hotels near Hall Bazaar"], ["Luxury hotels near city center"]),
        notes="Spiritual and culinary hub; respectful attire required at religious sites.",
        itineraries={"1": "Golden Temple early morning, Jallianwala Bagh, evening Wagah Border"},
        transport="By road/train; local cycle rickshaws",
        recommended_duration="1 day"
    )

    # Add many more templated entries for coverage (kept concise but present)
    more = [
        ("shimla","Shimla","Himachal Pradesh"),
        ("nainital","Nainital","Uttarakhand"),
        ("rishikesh","Rishikesh","Uttarakhand"),
        ("darjeeling","Darjeeling","West Bengal"),
        ("pondicherry","Pondicherry","Puducherry"),
        ("kochi","Kochi","Kerala"),
        ("mysore","Mysore","Karnataka"),
        ("pune","Pune","Maharashtra"),
        ("bengaluru","Bengaluru","Karnataka"),
        ("visakhapatnam","Visakhapatnam","Andhra Pradesh"),
        ("lucknow","Lucknow","Uttar Pradesh"),
        ("patna","Patna","Bihar"),
        ("surat","Surat","Gujarat"),
        ("ahmedabad","Ahmedabad","Gujarat"),
        ("guwahati","Guwahati","Assam"),
        ("shillong","Shillong","Meghalaya"),
        ("leh","Leh","Ladakh"),
        ("kohima","Kohima","Nagaland"),
        ("gangtok","Gangtok","Sikkim")
    ]
    for k, n, s in more:
        if k not in cities:
            add_city(k, n, s,
                     [f"{n} Main Sight {i+1}" for i in range(5)],
                     [f"{n} Dish {i+1}" for i in range(3)],
                     "Oct–Mar",
                     ["Local activities", "Day trips"],
                     hotel_sample([f"Budget in {n} (₹700–1500)"], [f"Mid in {n} (₹2500–4500)"], [f"Luxury in {n} (₹7000+)"]),
                     notes=f"General notes for {n}",
                     itineraries={"2": f"Day 1: Key sights of {n}\nDay 2: Nearby day trip"},
                     transport="Local transport",
                     recommended_duration="2 days")

    aliases = {
        "bom": "mumbai", "mum": "mumbai", "del": "delhi", "blr": "bengaluru", "hyd": "hyderabad",
        "chn": "chennai", "kol": "kolkata", "pune.city": "pune", "bglr": "bengaluru"
    }

    meta = {"generated": gen_date, "note": "Auto-generated expanded sample DB; edit india_tourism_data.json to tweak data."}
    db = {"cities": cities, "aliases": aliases, "meta": meta}
    return db

def ensure_db_file(filename: str = DB_FILENAME) -> dict:
    if os.path.exists(filename):
        try:
            with open(filename, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    db = generate_large_db()
    try:
        with open(filename, "w", encoding="utf-8") as f:
            json.dump(db, f, indent=2, ensure_ascii=False)
    except Exception:
        pass
    return db

# -----------------------
# Tourism engine with fuzzy matching
# -----------------------
class TourismDB:
    def __init__(self, db_dict: dict):
        self.db = db_dict
        self.cities = db_dict.get("cities", {})
        self.aliases = db_dict.get("aliases", {})
        self.name_map = {}
        for k, v in self.cities.items():
            self.name_map[normalize(k)] = k
            self.name_map[normalize(v.get("name", ""))] = k
        for a, real in self.aliases.items():
            self.name_map[normalize(a)] = real
        self.all_keys = list(self.cities.keys()) + list(set(self.aliases.values()))

    def find_place_key(self, text: str) -> Optional[str]:
        t = normalize(text)
        # direct key/name match
        for key in self.cities.keys():
            if key in t:
                return key
            name = normalize(self.cities[key].get("name", ""))
            if name and name in t:
                return key
        # alias match
        for a, real in self.aliases.items():
            if a in t:
                return real
        # token scanning (n-grams up to length 4)
        tokens = t.split()
        for i in range(len(tokens)):
            for j in range(i + 1, min(i + 4, len(tokens)) + 1):
                cand = " ".join(tokens[i:j])
                nk = normalize(cand)
                if nk in self.name_map:
                    return self.name_map[nk]
        # fuzzy match
        possible = get_close_matches(t, [normalize(k) for k in self.name_map.keys()], n=1, cutoff=0.7)
        if possible:
            nk = possible[0]
            return self.name_map.get(nk)
        # word-in-name fallback
        for key, meta in self.cities.items():
            name = normalize(meta.get("name", ""))
            if any(word in t for word in name.split()):
                return key
        return None

    def answer_places(self, key: str) -> str:
        city = self.cities.get(key)
        if not city:
            return f"I don't have detailed places for {key} yet."
        places = city.get("places", [])
        if not places:
            return f"No places recorded for {city['name']}."
        return "Top places to visit in " + city["name"] + ":\n• " + "\n• ".join(places)

    def answer_food(self, key: str) -> str:
        city = self.cities.get(key)
        if not city:
            return f"I don't have food info for {key}."
        foods = city.get("food", [])
        if not foods:
            return f"{city['name']} has great local cuisine — try asking specifically."
        return "Famous foods to try in " + city["name"] + ":\n• " + "\n• ".join(foods)

    def answer_best_time(self, key: str) -> str:
        city = self.cities.get(key)
        if not city:
            return "General tip: October to March is comfortable for many parts of India."
        bt = city.get("best_time")
        if bt:
            return "Best time to visit " + city["name"] + ":\n" + bt
        return f"Generally, October to March is comfortable for {city['name']}."

    def answer_adventure(self, key: str) -> str:
        city = self.cities.get(key)
        if not city:
            return "I don't have adventure details for that place."
        adv = city.get("adventures", [])
        if not adv:
            return f"{city['name']} may have local hikes or walks."
        return "Popular adventure activities in " + city["name"] + ":\n• " + "\n• ".join(adv)

    def answer_hotels(self, key: str) -> str:
        city = self.cities.get(key)
        if not city:
            return "Try searching hotels on booking sites; I don't have live listings for that place."
        hotels = city.get("hotels", {})
        lines = []
        for cat in ["budget", "mid", "luxury"]:
            items = hotels.get(cat, [])
            if items:
                lines.append(cat.capitalize() + ":")
                for it in items:
                    lines.append("  • " + it)
        if not lines:
            return f"No hotel data for {city['name']}. Use booking platforms for live rates."
        return "Sample stay options in " + city["name"] + " (approx ranges):\n" + "\n".join(lines)

    def answer_itinerary(self, key: str, days: int) -> str:
        city = self.cities.get(key)
        if not city:
            return f"{days}-day trip plan (generic):\n• Day 1: Main landmarks\n• Day 2: Nearby nature/markets"
        itins = city.get("sample_itineraries", {})
        if str(days) in itins:
            return itins[str(days)]
        name = city.get("name", "").lower()
        # Some city-specific fallback templates
        if "goa" in name:
            if days == 2:
                return ("2-day Goa itinerary:\nDay 1: North Goa – Baga, Calangute, Fort Aguada; nightlife at Tito's.\n"
                        "Day 2: Panjim & Old Goa churches + Dona Paula.")
            return ("3-day Goa itinerary:\nDay 1: Baga & watersports\nDay 2: Panjim + Old Goa\nDay 3: South Goa beaches")
        if any(x in name for x in ["manali", "shimla", "leh", "ladakh", "shimla"]):
            if days == 2:
                return f"2-day {city['name']} itinerary:\nDay 1: Local sightseeing.\nDay 2: Nearby adventure / valley trip."
            return f"{days}-day {city['name']} idea: combine local sites and a day trip."
        return (f"{days}-day trip plan for {city['name']} (generic):\n"
                "• Day 1: Cover main landmarks and city centre.\n"
                "• Day 2: Explore nearby attractions and markets.\n"
                "• Extra days: Add day trips to nearby towns, waterfalls, or historical sites.")

    def answer_generic(self, text: str) -> str:
        if "budget" in text or "cheap" in text or "cost" in text:
            return ("For budget travel in India:\n"
                    "• Use trains or overnight buses.\n"
                    "• Stay in hostels/guest houses.\n"
                    "• Eat at local, well-rated eateries.\n"
                    "• Pre-book during peak seasons.")
        if "tips" in text or "safety" in text or "safe" in text:
            tips = [
                "Always keep a soft copy of ID proofs.",
                "Carry warm layers for hill stations even in summer.",
                "Pre-book trains/flights during peak seasons.",
                "Respect local culture and dress codes in religious places.",
                "Use UPI/phone payments but carry some cash for remote areas."
            ]
            return "General travel tips in India:\n• " + "\n• ".join(tips)
        if "how many days" in text or "how long" in text:
            return ("Most big cities (Delhi, Mumbai, Bangalore, Kolkata) can be covered in 2–3 days.\n"
                    "Hill stations & beach destinations are better with 3–5 days.")
        return ("I can help with:\n"
                "• Places to visit in a city/state\n"
                "• Famous foods to try\n"
                "• Best time to visit\n"
                "• 2–3 day itinerary ideas\n"
                "• Budget & safety tips\n"
                "Try: 'places to visit in Jaipur', 'famous food in Hyderabad', 'best time to visit Manali', '2 day itinerary for Goa'.")

    def greeting_reply(self, user_text: str) -> str:
        t = user_text.lower()
        if "good morning" in t:
            base = "Good morning! 🌞"
        elif "good evening" in t:
            base = "Good evening! 🌇"
        elif "good night" in t:
            base = "Good night! 🌙"
        elif "namaste" in t or "namaskar" in t:
            base = "Namaste! 🙏"
        else:
            base = "Hi there! 😊"
        return f"{base}\nHow can I help you today with your travel plans? Ask about places, food, hotels or itineraries."

    def answer(self, user_text: str) -> str:
        t = normalize(user_text)
        # greeting
        if re.search(r"\b(hi|hello|hey|hii|hiii|namaste|namaskar|good morning|good evening|good night|yo|sup)\b", t):
            return self.greeting_reply(user_text)

        # route/directions
        if any(k in t for k in ["route", "distance", "how to reach", "how to go", "directions"]):
            return ("For routes inside India, you can use trains, buses, or flights depending on distance.\n"
                    "Use IRCTC, state bus websites, or flight aggregators for live timings.")

        place_key = self.find_place_key(user_text)

        ask_places = any(k in t for k in ["place to visit", "places to visit", "places", "visit", "see", "must visit", "top places"])
        ask_food = any(k in t for k in ["food", "foods", "eat", "try", "dish", "cuisine", "street food", "famous food"])
        ask_best_time = any(k in t for k in ["best time", "when to visit", "which month", "good time"])
        ask_itinerary = any(k in t for k in ["itinerary", "plan", "trip plan", "day trip", "2 day", "3 day", "2-day", "3-day"])
        ask_adventure = any(k in t for k in ["adventure", "rafting", "paragliding", "diving", "trekking"])
        ask_hotel = any(k in t for k in ["hotel", "hotels", "stay", "resort", "accommodation"])
        ask_generic = any(k in t for k in ["tips", "budget", "safe", "how long", "cost", "transport", "duration"])

        if place_key:
            if ask_places:
                return self.answer_places(place_key)
            if ask_food:
                return self.answer_food(place_key)
            if ask_best_time:
                return self.answer_best_time(place_key)
            if ask_itinerary:
                days = detect_days(user_text)
                return self.answer_itinerary(place_key, days)
            if ask_adventure:
                return self.answer_adventure(place_key)
            if ask_hotel:
                return self.answer_hotels(place_key)
            # general city summary
            city = self.cities.get(place_key)
            if city:
                top = city.get("places", [])[:6]
                transport = city.get("transport", "")
                duration = city.get("recommended_duration", "")
                notes = city.get("notes", "")
                summary = f"{city['name']} ({city['state']}) — {notes}\nTop sights:\n• " + "\n• ".join(top)
                if transport:
                    summary += f"\nTransport: {transport}"
                if duration:
                    summary += f"\nRecommended duration: {duration}"
                return summary

        # generic guidance
        if ask_food:
            return "Ask like: 'famous food in Hyderabad' or 'what to eat in Mumbai'."
        if ask_places:
            return "Ask like: 'places to visit in Jaipur' or 'tourist places in Kerala'."
        if ask_itinerary:
            return "Ask like: '2 day itinerary for Goa' or '3 day trip plan for Manali'."
        if ask_best_time:
            return "Ask like: 'best time to visit Manali' or 'when to visit Kerala'."
        if ask_generic:
            return self.answer_generic(t)

        if len(t.split()) <= 2:
            return "Hi! Ask me about places, food, best time, hotels or itineraries. For example: 'places to visit in Goa'."

        return self.answer_generic(t)

# -----------------------
# Robust ScrollableFrame class (works well with CTk)
# -----------------------
if CTK_OK:
    class ScrollableFrame(ctk.CTkFrame):
        """A robust scrollable frame using Canvas but with correct resizing behavior."""
        def __init__(self, master=None, **kwargs):
            super().__init__(master, **kwargs)
            # canvas + vertical scrollbar
            self._canvas = tk.Canvas(self, borderwidth=0, highlightthickness=0, bg=self.cget("fg_color"))
            self._vscroll = ctk.CTkScrollbar(self, orientation="vertical", command=self._canvas.yview)
            self._canvas.configure(yscrollcommand=self._vscroll.set)

            self._vscroll.pack(side="right", fill="y")
            self._canvas.pack(side="left", fill="both", expand=True)

            # inner frame
            self.inner = ctk.CTkFrame(self._canvas, fg_color=self.cget("fg_color"))
            self._window = self._canvas.create_window((0, 0), window=self.inner, anchor="nw")

            # bind events
            self.inner.bind("<Configure>", self._on_frame_configure)
            self._canvas.bind("<Configure>", self._on_canvas_configure)
            self._canvas.bind_all("<MouseWheel>", self._on_mousewheel)

        def _on_frame_configure(self, event=None):
            # set scroll region
            self._canvas.configure(scrollregion=self._canvas.bbox("all"))
            # keep inner's width same as canvas width
            canvas_width = self._canvas.winfo_width()
            if canvas_width > 10:
                self._canvas.itemconfigure(self._window, width=canvas_width)

        def _on_canvas_configure(self, event):
            # ensure inner width matches canvas width
            if event.width > 10:
                self._canvas.itemconfigure(self._window, width=event.width)

        def _on_mousewheel(self, event):
            # Normalized scroll for windows/mac
            if os.name == "nt":
                delta = -1 * int(event.delta / 120)
            else:
                delta = -1 * int(event.delta)
            self._canvas.yview_scroll(delta, "units")

# -----------------------
# Modern WhatsApp-style UI
# -----------------------
class ModernWhatsAppUI:
    def __init__(self, db_obj: TourismDB, uploaded_image_path: Optional[str] = None):
        if not CTK_OK:
            # Show helpful message if trying to use modern UI without dependencies
            try:
                messagebox.showerror("Missing dependency", "customtkinter and pillow are required for the modern UI.\nInstall: pip install customtkinter pillow")
            except Exception:
                print("Missing dependency: customtkinter and pillow. Install: pip install customtkinter pillow")
            LegacyTkUI(db_obj)
            return

        self.db = db_obj
        self.uploaded_image_path = uploaded_image_path if uploaded_image_path and os.path.exists(uploaded_image_path) else None

        # appearance
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("dark-blue")

        # root window
        self.root = ctk.CTk()
        self.root.title(APP_TITLE)
        self.root.geometry(WINDOW_GEOMETRY)
        self.root.grid_rowconfigure(1, weight=1)
        self.root.grid_columnconfigure(1, weight=1)

        # build UI pieces
        self._build_header()
        self._build_sidebar()
        self._build_chat_area()
        self._bind_shortcuts()

        # initial welcome card
        self._add_welcome_card()

        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.mainloop()

    def _bind_shortcuts(self):
        self.root.bind("<Return>", lambda e: self.send_message())

    def _build_header(self):
        header = ctk.CTkFrame(self.root, height=80)
        header.grid(row=0, column=0, columnspan=2, sticky="nsew")
        header.grid_columnconfigure(1, weight=1)

        # logo
        if self.uploaded_image_path:
            try:
                img = Image.open(self.uploaded_image_path)
                img.thumbnail((56, 56))
                self.logo_img = ImageTk.PhotoImage(img)
                logo = ctk.CTkLabel(header, image=self.logo_img, text="")
                logo.grid(row=0, column=0, rowspan=2, padx=12, pady=10)
            except Exception:
                logo = ctk.CTkLabel(header, text="🏝️", font=("Helvetica", 26))
                logo.grid(row=0, column=0, rowspan=2, padx=12, pady=10)
        else:
            logo = ctk.CTkLabel(header, text="🏝️", font=("Helvetica", 26))
            logo.grid(row=0, column=0, rowspan=2, padx=12, pady=10)

        title = ctk.CTkLabel(header, text="Tourism Assistant", font=("Poppins", 22, "bold"), anchor="w")
        title.grid(row=0, column=1, sticky="w")
        subtitle = ctk.CTkLabel(header, text="Ask about places, food, hotels, itineraries", anchor="w")
        subtitle.grid(row=1, column=1, sticky="w")

        settings_btn = ctk.CTkButton(header, text="⚙ Settings", width=120, command=self.open_settings)
        settings_btn.grid(row=0, column=2, rowspan=2, padx=12, pady=10)

    def _build_sidebar(self):
        self.sidebar = ctk.CTkFrame(self.root, width=220)
        self.sidebar.grid(row=1, column=0, sticky="ns")
        self.sidebar.grid_propagate(False)
        self.sidebar.grid_rowconfigure(10, weight=1)

        label = ctk.CTkLabel(self.sidebar, text="Quick Actions", font=("Poppins", 12, "bold"))
        label.pack(pady=(12, 8))

        examples = [
            ("Places in Jaipur", lambda: self.insert_and_send("places to visit in jaipur")),
            ("Food in Hyderabad", lambda: self.insert_and_send("famous food in hyderabad")),
            ("2 day Goa", lambda: self.insert_and_send("2 day itinerary for goa")),
            ("Best time Manali", lambda: self.insert_and_send("best time to visit manali")),
            ("Hotels in Mumbai", lambda: self.insert_and_send("hotels in mumbai")),
            ("Itinerary Kolkata 2", lambda: self.insert_and_send("2 day itinerary for kolkata")),
        ]
        for txt, cmd in examples:
            btn = ctk.CTkButton(self.sidebar, text=txt, width=180, command=cmd)
            btn.pack(padx=12, pady=6)

        spacer = ctk.CTkLabel(self.sidebar, text="")
        spacer.pack(expand=True, fill="both")

        footer = ctk.CTkLabel(self.sidebar, text="Offline DB", font=("Poppins", 10))
        footer.pack(side="bottom", pady=12)

    def _build_chat_area(self):
        # chat container (right)
        self.chat_container = ctk.CTkFrame(self.root)
        self.chat_container.grid(row=1, column=1, sticky="nsew", padx=(8,12), pady=8)
        self.chat_container.grid_rowconfigure(0, weight=1)
        self.chat_container.grid_columnconfigure(0, weight=1)

        # scrollable frame for messages
        self.scrollable = ScrollableFrame(self.chat_container, fg_color="#071428")
        self.scrollable.grid(row=0, column=0, sticky="nsew", padx=6, pady=(6, 2))
        self.msg_frame = self.scrollable.inner

        # input area (bottom) inside chat_container so it always stays attached
        input_frame = ctk.CTkFrame(self.chat_container, height=90)
        input_frame.grid(row=1, column=0, sticky="ew", padx=6, pady=(6, 8))
        input_frame.grid_columnconfigure(0, weight=1)

        self.entry = ctk.CTkEntry(input_frame, placeholder_text="Type a message...", width=720, height=44, corner_radius=20)
        self.entry.grid(row=0, column=0, padx=(12,6), pady=12, sticky="ew")
        self.entry.bind("<Return>", lambda e: self.send_message())

        self.send_button = ctk.CTkButton(input_frame, text="Send", width=100, command=self.send_message)
        self.send_button.grid(row=0, column=1, padx=(6,12), pady=12)

        self.typing_lbl = ctk.CTkLabel(input_frame, text="", anchor="w", text_color="#9AA0A6")
        self.typing_lbl.grid(row=1, column=0, columnspan=2, padx=12, pady=(0,6), sticky="w")

        # message counter for grid placement
        self._msg_row = 0

    # -------------------------
    # Message helpers (WhatsApp style)
    # -------------------------
    def _add_bot_bubble(self, text: str):
        # outer frame for one message (to control width, padding)
        outer = ctk.CTkFrame(self.msg_frame, fg_color="#071428")
        outer.grid(row=self._msg_row, column=0, sticky="w", padx=(8,200), pady=(6,6))
        bubble = ctk.CTkFrame(outer, fg_color="#0B7285", corner_radius=12)
        bubble.pack(anchor="w")
        lbl = ctk.CTkLabel(bubble, text=text, wraplength=520, justify="left", text_color="#E6EEF8")
        lbl.pack(padx=10, pady=8)
        ts = ctk.CTkLabel(outer, text=now_str(), text_color="#9AA0A6", font=("Poppins", 8))
        ts.pack(anchor="w", padx=6, pady=(2,0))
        self._msg_row += 1
        self._autoscroll()

    def _add_user_bubble(self, text: str):
        outer = ctk.CTkFrame(self.msg_frame, fg_color="#071428")
        outer.grid(row=self._msg_row, column=0, sticky="e", padx=(200,8), pady=(6,6))
        bubble = ctk.CTkFrame(outer, fg_color="#0F9D58", corner_radius=12)
        bubble.pack(anchor="e")
        lbl = ctk.CTkLabel(bubble, text=text, wraplength=520, justify="right", text_color="#FFFFFF")
        lbl.pack(padx=10, pady=8)
        ts = ctk.CTkLabel(outer, text=now_str(), text_color="#9AA0A6", font=("Poppins", 8))
        ts.pack(anchor="e", padx=6, pady=(2,0))
        self._msg_row += 1
        self._autoscroll()

    def _autoscroll(self):
        # schedule scroll to bottom after a small delay so layout updates
        self.root.after(50, lambda: self.scrollable._canvas.yview_moveto(1.0))

    def _add_center_card(self, text: str):
        outer = ctk.CTkFrame(self.msg_frame, fg_color="#071428")
        outer.grid(row=self._msg_row, column=0, padx=40, pady=(8,8))
        card = ctk.CTkFrame(outer, fg_color="#04293A", corner_radius=12)
        card.pack(fill="x")
        lbl = ctk.CTkLabel(card, text=text, wraplength=700, justify="left", text_color="#E6EEF8")
        lbl.pack(padx=12, pady=12)
        self._msg_row += 1
        self._autoscroll()

    def _add_welcome_card(self):
        welcome = ("🌟 Namaste! I’m your India Tourism Assistant.\n\n"
                   "Ask me about places, famous foods, best time to visit, hotels, and 2–3 day itineraries.\n\n"
                   "Examples:\n• places to visit in Jaipur\n• famous food in Hyderabad\n• 2 day itinerary for Goa\n\n"
                   "Tips: try 'hotels in mumbai', 'best time leh', '3 day itinerary kerala'.")
        self._add_center_card(welcome)

    # -------------------------
    # Settings & DB actions
    # -------------------------
    def open_settings(self):
        win = ctk.CTkToplevel(self.root)
        win.title("Settings")
        win.geometry("520x320")
        lbl = ctk.CTkLabel(win, text="Database & Settings", font=("Poppins", 16, "bold"))
        lbl.pack(padx=16, pady=12)
        reload_btn = ctk.CTkButton(win, text="Reload DB (from file)", command=self.reload_db)
        reload_btn.pack(padx=16, pady=8, fill="x")
        regen_btn = ctk.CTkButton(win, text="Regenerate DB (overwrite JSON)", command=self.regenerate_db)
        regen_btn.pack(padx=16, pady=8, fill="x")
        load_btn = ctk.CTkButton(win, text="Load DB from file...", command=self.load_db_from_file)
        load_btn.pack(padx=16, pady=8, fill="x")
        info = ctk.CTkLabel(win, text=f"DB file: {DB_FILENAME}\nCities: {len(self.db.cities)}", anchor="w")
        info.pack(padx=16, pady=12)

    def reload_db(self):
        try:
            new_data = ensure_db_file(DB_FILENAME)
            self.db = TourismDB(new_data)
            self._add_bot_bubble("Database reloaded successfully.")
        except Exception as e:
            self._add_bot_bubble(f"Failed to reload DB: {e}")

    def regenerate_db(self):
        try:
            proceed = True
            try:
                proceed = messagebox.askyesno("Regenerate DB", "This will overwrite the existing JSON DB file. Continue?")
            except Exception:
                # fallback to console prompt if messagebox not available
                proceed = True
            if not proceed:
                return
            new_db = generate_large_db()
            with open(DB_FILENAME, "w", encoding="utf-8") as f:
                json.dump(new_db, f, indent=2, ensure_ascii=False)
            self.db = TourismDB(new_db)
            self._add_bot_bubble("Database regenerated and saved.")
        except Exception as e:
            self._add_bot_bubble(f"Failed to regenerate DB: {e}")

    def load_db_from_file(self):
        try:
            path = filedialog.askopenfilename(title="Select a JSON DB file", filetypes=[("JSON files","*.json"), ("All files","*.*")])
        except Exception:
            path = None
        if not path:
            return
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            self.db = TourismDB(data)
            self._add_bot_bubble("Loaded DB from file successfully.")
        except Exception as e:
            self._add_bot_bubble(f"Failed to load DB: {e}")

    # -------------------------
    # Send & processing
    # -------------------------
    def insert_and_send(self, text: str):
        self.entry.delete(0, tk.END)
        self.entry.insert(0, text)
        self.send_message()

    def send_message(self):
        user_text = self.entry.get().strip()
        if not user_text:
            return
        self._add_user_bubble(user_text)
        self.entry.delete(0, tk.END)
        self._show_typing(True)

        def worker():
            try:
                time.sleep(0.18)  # UX delay
                reply = self.db.answer(user_text)
            except Exception:
                reply = "Sorry — an error occurred while processing your request."
                print("Processing error:", traceback.format_exc())
            # update UI on main thread
            self.root.after(60, lambda: self._show_typing(False))
            self.root.after(120, lambda: self._add_bot_bubble(reply))

        threading.Thread(target=worker, daemon=True).start()

    def _show_typing(self, flag: bool):
        if flag:
            self._typing_on = True
            def anim(i=0):
                if not getattr(self, "_typing_on", False):
                    self.typing_lbl.configure(text="")
                    return
                dots = "." * ((i % 3) + 1)
                self.typing_lbl.configure(text=f"Bot typing{dots}")
                self.root.after(350, lambda: anim(i + 1))
            anim(0)
        else:
            self._typing_on = False
            self.typing_lbl.configure(text="")

    def _on_close(self):
        try:
            self.root.destroy()
        except Exception:
            pass

# -----------------------
# Legacy fallback UI
# -----------------------
class LegacyTkUI:
    def __init__(self, db_obj: TourismDB):
        self.db = db_obj
        self.root = tk.Tk()
        self.root.title(APP_TITLE + " (Legacy)")
        self.root.geometry("800x600")
        self.text = tk.Text(self.root, wrap="word")
        self.text.pack(fill="both", expand=True)
        bottom = tk.Frame(self.root)
        bottom.pack(fill="x")
        self.entry = tk.Entry(bottom)
        self.entry.pack(side="left", fill="x", expand=True, padx=(4,4), pady=6)
        btn = tk.Button(bottom, text="Ask", command=self.send)
        btn.pack(side="left", padx=4)
        self.text.insert(tk.END, "Legacy UI: Ask me about places, food, hotels, itineraries.\n")
        self.root.bind("<Return>", lambda e: self.send())
        self.root.mainloop()

    def send(self):
        m = self.entry.get().strip()
        if not m:
            return
        self.text.insert(tk.END, f"You: {m}\n")
        self.entry.delete(0, tk.END)
        def work():
            r = self.db.answer(m)
            self.text.insert(tk.END, f"Bot: {r}\n")
        threading.Thread(target=work, daemon=True).start()

# -----------------------
# Main entry
# -----------------------
def main():
    db_data = ensure_db_file(DB_FILENAME)
    db_obj = TourismDB(db_data)
    if CTK_OK:
        ModernWhatsAppUI(db_obj, uploaded_image_path=UPLOADED_FILE if os.path.exists(UPLOADED_FILE) else None)
    else:
        print("customtkinter or pillow not installed. Install with: pip install customtkinter pillow")
        LegacyTkUI(db_obj)

if __name__ == "__main__":
    main()
