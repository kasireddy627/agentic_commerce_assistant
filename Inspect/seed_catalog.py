import json
from pathlib import Path
from backend.core.config import settings
from backend.core.database import init_db
from backend.services.product_catalog import seed_inventory

# 1. Load existing 9 products (or keep empty list if missing)
catalog_path = Path(settings.PRODUCTS_CATALOG_PATH)
existing = json.loads(catalog_path.read_text(encoding="utf-8")) if catalog_path.exists() else []
existing_ids = {p["product_id"] for p in existing}

def make_items(prefix, category, rows):
    items = []
    for i, (name, brand, price, desc, specs, rating, reviews, summary) in enumerate(rows, start=1):
        pid = f"{prefix}{i:02d}"
        if pid in existing_ids:
            continue
        items.append({
            "product_id": pid,
            "name": name,
            "category": category,
            "brand": brand,
            "price": price,
            "currency": "INR",
            "description": desc,
            "specs": specs,
            "rating": rating,
            "review_count": reviews,
            "review_summary": summary,
        })
    return items

electronics_gadgets = make_items("ELG4", "electronics_gadgets", [
    ("PulseFit AMOLED Smartwatch", "FitPulse", 4999, "1.43-inch AMOLED smartwatch with Bluetooth calling and SpO2.", {"display_inch": 1.43, "battery_days": 10, "water_resistant": "IP68", "connectivity": "Bluetooth 5.3"}, 4.5, 1120, "Bright screen and accurate step tracking."),
    ("TabPro 11 Wi-Fi Tablet", "Nova", 24999, "11-inch 2K display tablet with 8GB RAM and stylus support.", {"ram_gb": 8, "storage_gb": 128, "display_inch": 11.0, "battery_mah": 8000}, 4.6, 640, "Smooth media streaming and note-taking."),
    ("VoltMax 20000mAh Power Bank", "VoltMax", 2199, "22.5W fast-charging dual USB-C power bank.", {"capacity_mah": 20000, "wattage": 22.5, "ports": 3, "fast_charge": True}, 4.4, 2310, "Charges phones multiple times on trips."),
    ("BoomBox Mini Bluetooth Speaker", "SoundPulse", 3499, "20W portable waterproof speaker with 16-hour playtime.", {"wattage": 20, "battery_hours": 16, "water_resistant": "IPX7", "bluetooth": "5.3"}, 4.5, 890, "Punchy bass for outdoor use."),
    ("ViewSharp 27 4K Monitor", "ViewSharp", 26500, "27-inch IPS 4K UHD monitor with USB-C 65W power delivery.", {"display_inch": 27.0, "resolution": "4K UHD", "panel": "IPS", "refresh_hz": 60}, 4.7, 430, "Sharp text and accurate colors for work."),
    ("KeyCraft Mechanical Keyboard", "KeyCraft", 4599, "Hot-swappable 75% wireless mechanical keyboard with tactile switches.", {"layout": "75%", "connectivity": "Tri-mode", "backlit": True, "switch_type": "Tactile"}, 4.6, 520, "Great typing feel and solid build."),
    ("GlidePro Ergonomic Wireless Mouse", "GlidePro", 2499, "Silent multi-device wireless mouse with 4000 DPI sensor.", {"dpi": 4000, "connectivity": "Bluetooth + 2.4GHz", "rechargeable": True, "buttons": 6}, 4.5, 780, "Comfortable grip for all-day coding."),
    ("SwiftDrive 1TB Portable SSD", "SwiftStore", 7999, "USB 3.2 Gen 2 rugged external SSD up to 1050 MB/s.", {"storage_gb": 1000, "interface": "USB-C 3.2", "read_mbps": 1050, "shock_resistant": True}, 4.8, 950, "Super fast file transfers and compact."),
    ("StreamCam Full HD Webcam", "OptiLens", 3299, "1080p 60fps webcam with dual noise-reducing mics and privacy cover.", {"resolution": "1080p", "fps": 60, "mic": "Dual stereo", "mount": "Clip + Tripod"}, 4.3, 410, "Clear video in low light for meetings."),
    ("NetMesh AX3000 Wi-Fi 6 Router", "NetWave", 5499, "Dual-band gigabit Wi-Fi 6 router covering up to 2500 sq ft.", {"wifi_standard": "Wi-Fi 6", "speed_mbps": 3000, "bands": "Dual-band", "lan_ports": 4}, 4.5, 670, "Stable speeds across multiple rooms."),
    ("PaperLight E-Reader 6.8", "ReadEase", 13999, "Glare-free 300 PPI e-reader with adjustable warm front light.", {"display_inch": 6.8, "storage_gb": 16, "water_resistant": "IPX8", "backlight": "Warm + Cool"}, 4.7, 1050, "Easy on the eyes and weeks of battery."),
    ("CastStick 4K Streaming Dongle", "StreamBox", 4299, "4K HDR streaming stick with Dolby Atmos and voice remote.", {"resolution": "4K HDR", "storage_gb": 16, "wifi": "Wi-Fi 6", "voice_remote": True}, 4.4, 1520, "Fast UI and crisp 4K playback."),
    ("SnapGimbal 3-Axis Stabilizer", "SteadyCam", 8499, "Foldable smartphone gimbal with AI subject tracking.", {"axes": 3, "battery_hours": 12, "payload_g": 280, "foldable": True}, 4.5, 320, "Smooth cinematic walking shots."),
    ("ChargeDock 3-in-1 Wireless Pad", "VoltMax", 2999, "15W magnetic wireless charger for phone, watch, and earbuds.", {"wattage": 15, "devices": 3, "connector": "USB-C", "foldable": True}, 4.3, 480, "Declutters bedside charging cables."),
    ("SoundBar 120W Home Audio", "SoundPulse", 9999, "2.1 channel Bluetooth soundbar with wired subwoofer.", {"wattage": 120, "channels": "2.1", "hdmi_arc": True, "bluetooth": "5.2"}, 4.4, 610, "Big upgrade over built-in TV speakers."),
    ("DashCam Pro 2K Car Camera", "RoadEye", 5999, "1440p dashcam with night vision, GPS logger, and loop recording.", {"resolution": "2K QHD", "gps": True, "night_vision": True, "max_sd_gb": 256}, 4.5, 390, "Sharp license-plate capture at night."),
    ("SmartPlug 16A Energy Monitor", "HomeSync", 999, "Wi-Fi smart plug for heavy appliances with real-time power tracking.", {"max_amp": 16, "wifi": "2.4GHz", "voice_control": True, "energy_monitor": True}, 4.4, 1840, "Reliable scheduling for geysers and ACs."),
    ("VRPlay Standalone Headset", "VisionX", 34999, "128GB standalone VR headset with dual 4K+ pancake lenses.", {"storage_gb": 128, "refresh_hz": 90, "controllers": 2, "wireless": True}, 4.6, 275, "Immersive gaming with sharp optics."),
    ("PrintJet Wireless InkTank", "PrintEase", 14499, "All-in-one Wi-Fi color ink tank printer, scanner, and copier.", {"functions": "Print/Scan/Copy", "connectivity": "Wi-Fi + USB", "duplex": True, "ink_type": "Refillable Tank"}, 4.3, 730, "Very low per-page printing cost."),
    ("HubPro 7-in-1 USB-C Adapter", "SwiftStore", 1899, "Aluminum USB-C hub with 4K HDMI, 100W PD, SD/TF, and USB 3.0.", {"ports": 7, "hdmi": "4K@60Hz", "pd_wattage": 100, "material": "Aluminum"}, 4.6, 1340, "Essential companion for ultrabooks."),
])

household_appliances = make_items("HHA5", "household_appliances", [
    ("FrostGuard 260L Double Door Refrigerator", "CoolHome", 26490, "Frost-free 260L inverter refrigerator with convertible freezer.", {"appliance_type": "refrigerator", "capacity_liters": 260, "energy_rating": "3 Star", "inverter": True}, 4.5, 920, "Quiet compressor and spacious vegetable box."),
    ("ArcticCool 340L Smart Refrigerator", "CoolHome", 36990, "340L frost-free double door fridge with digital temperature panel.", {"appliance_type": "refrigerator", "capacity_liters": 340, "energy_rating": "4 Star", "inverter": True}, 4.6, 540, "Uniform cooling and sleek brushed steel finish."),
    ("FreshMini 190L Single Door Refrigerator", "ChillAir", 15990, "Compact 190L direct-cool refrigerator with base drawer.", {"appliance_type": "refrigerator", "capacity_liters": 190, "energy_rating": "4 Star", "inverter": True}, 4.4, 1180, "Ideal for singles and small families."),
    ("MegaSide 580L Side-by-Side Refrigerator", "ArcticPro", 62990, "580L side-by-side refrigerator with water dispenser and twin cooling.", {"appliance_type": "refrigerator", "capacity_liters": 580, "energy_rating": "3 Star", "inverter": True}, 4.7, 290, "Massive storage and fast ice making."),
    ("SpinCare 7kg Front Load Washing Machine", "WashPro", 29990, "7kg 1200 RPM front-load washer with steam hygiene and heater.", {"appliance_type": "washing_machine", "capacity_kg": 7.0, "load_type": "front_load", "rpm": 1200}, 4.6, 860, "Gentle on clothes and low water usage."),
    ("AquaWash 8kg Front Load Washing Machine", "WashPro", 35490, "8kg AI direct-drive front-load washer with 14 wash programs.", {"appliance_type": "washing_machine", "capacity_kg": 8.0, "load_type": "front_load", "rpm": 1400}, 4.7, 610, "Very quiet spin cycle and thorough cleaning."),
    ("QuickSpin 6.5kg Top Load Washing Machine", "SpinTech", 16490, "6.5kg fully automatic top-load washer with magic lint filter.", {"appliance_type": "washing_machine", "capacity_kg": 6.5, "load_type": "top_load", "rpm": 720}, 4.4, 1420, "Simple one-touch wash for daily laundry."),
    ("TwinTub 7.5kg Semi-Automatic Washer", "SpinTech", 11990, "7.5kg rust-proof semi-automatic washing machine with air dryer.", {"appliance_type": "washing_machine", "capacity_kg": 7.5, "load_type": "semi_automatic", "rpm": 1300}, 4.3, 980, "Fast wash cycles and low electricity use."),
    ("ConvectChef 28L Convection Microwave", "KitchenCraft", 12490, "28L convection microwave oven with rotisserie and 101 auto menus.", {"appliance_type": "microwave", "capacity_liters": 28, "wattage": 900, "convection": True}, 4.5, 740, "Great for baking, grilling, and reheating."),
    ("SoloHeat 20L Microwave Oven", "KitchenCraft", 6490, "Compact 20L solo microwave with mechanical dials.", {"appliance_type": "microwave", "capacity_liters": 20, "wattage": 700, "convection": False}, 4.3, 1100, "Reliable everyday reheating."),
    ("PureBreeze HEPA Air Purifier", "CleanAir", 11499, "True H13 HEPA air purifier covering 450 sq ft with AQI display.", {"appliance_type": "air_purifier", "coverage_sqft": 450, "filter": "H13 HEPA", "cadr_m3h": 380}, 4.6, 670, "Noticeably reduces dust and allergens."),
    ("RoboSweep Wi-Fi Robot Vacuum", "CleanBot", 21999, "2-in-1 LiDAR robot vacuum and mop with 4000Pa suction.", {"appliance_type": "vacuum_cleaner", "suction_pa": 4000, "mop": True, "battery_min": 150}, 4.5, 510, "Maps rooms accurately and handles pet hair."),
    ("CycloneStick Cordless Vacuum", "CleanBot", 13999, "Lightweight cordless stick vacuum with HEPA filtration.", {"appliance_type": "vacuum_cleaner", "wattage": 350, "cordless": True, "battery_min": 45}, 4.4, 380, "Easy to maneuver on stairs and sofas."),
    ("BreezeMax 1.5 Ton 5-Star Split AC", "ChillAir", 41990, "1.5 Ton 5-Star inverter split AC with 100% copper condenser.", {"appliance_type": "air_conditioner", "tonnage": 1.5, "energy_rating": "5 Star", "inverter": True}, 4.6, 830, "Cools fast even in 45C summers."),
    ("DishSpark 13-Place Dishwasher", "WashPro", 34990, "13-place setting freestanding dishwasher with intensive kadhai mode.", {"appliance_type": "dishwasher", "place_settings": 13, "programs": 7, "water_liters": 10}, 4.5, 460, "Handles oily Indian cookware cleanly."),
    ("HydroPure RO+UV Water Purifier", "AquaSafe", 12990, "8L RO+UV+UF water purifier with mineral booster.", {"appliance_type": "water_purifier", "capacity_liters": 8, "stages": 7, "technology": "RO+UV+UF"}, 4.5, 1590, "Clean taste and easy filter alerts."),
    ("InductCook 2100W Induction Stove", "KitchenCraft", 2899, "2100W touch-control induction cooktop with 8 Indian presets.", {"appliance_type": "induction_cooktop", "wattage": 2100, "presets": 8, "auto_shutoff": True}, 4.4, 2100, "Boils water quickly and easy to wipe."),
    ("GrindPro 750W Mixer Grinder", "SpiceMill", 3999, "750W copper-motor mixer grinder with 3 stainless steel jars.", {"appliance_type": "mixer_grinder", "wattage": 750, "jars": 3, "overload_protector": True}, 4.5, 2450, "Handles tough turmeric and dosa batter."),
    ("AirCrisp 5.5L Digital Air Fryer", "KitchenCraft", 6999, "5.5L stainless-basket air fryer with 10 presets and viewing window.", {"appliance_type": "air_fryer", "capacity_liters": 5.5, "wattage": 1700, "digital": True}, 4.6, 890, "Crispy snacks with minimal oil."),
    ("WarmStream 25L Storage Geyser", "ThermoFlow", 8990, "25L 5-Star vertical water heater with glass-lined tank.", {"appliance_type": "water_heater", "capacity_liters": 25, "energy_rating": "5 Star", "pressure_bar": 8}, 4.5, 760, "Retains heat well for back-to-back showers."),
])

mens_clothing = make_items("MEN6", "mens_clothing", [
    ("Classic Oxford Cotton Shirt", "UrbanThread", 1499, "100% combed cotton button-down Oxford shirt in regular fit.", {"size": "M/L/XL", "fabric": "100% Cotton", "fit": "Regular", "color": "Sky Blue"}, 4.5, 620, "Breathable fabric for office and casual wear."),
    ("Slim Fit Stretch Chino Trousers", "UrbanThread", 1799, "Twill cotton-elastane chinos with tapered leg.", {"size": "30/32/34/36", "fabric": "Cotton Elastane", "fit": "Slim", "color": "Khaki"}, 4.4, 510, "Comfortable stretch and clean tailoring."),
    ("Essential Crewneck Supima Tee", "ThreadCraft", 799, "220 GSM ultra-soft Supima cotton crew-neck t-shirt.", {"size": "S/M/L/XL", "fabric": "Supima Cotton", "fit": "Regular", "color": "Charcoal"}, 4.6, 1340, "Holds shape after multiple washes."),
    ("Selvedge Indigo Slim Jeans", "DenimWorks", 2499, "Mid-rise dark indigo denim jeans with 2% stretch.", {"size": "30/32/34/36", "fabric": "Denim", "fit": "Slim", "color": "Dark Indigo"}, 4.5, 890, "Classic wash and durable stitching."),
    ("Tailored Linen Mandarin Shirt", "CoastalWeave", 1899, "Breathable linen-cotton blend shirt with mandarin collar.", {"size": "M/L/XL", "fabric": "Linen Cotton", "fit": "Regular", "color": "Ivory"}, 4.5, 340, "Ideal for humid summer days."),
    ("Pique Knit Polo T-Shirt", "ClubLine", 1099, "Breathable cotton pique polo with ribbed collar.", {"size": "S/M/L/XL", "fabric": "Cotton Pique", "fit": "Regular", "color": "Navy"}, 4.4, 770, "Smart casual staple."),
    ("Fleece Zip-Up Hoodie", "PeakWear", 1999, "320 GSM brushed fleece full-zip hoodie with kangaroo pockets.", {"size": "M/L/XL", "fabric": "Cotton Fleece", "fit": "Relaxed", "color": "Heather Grey"}, 4.6, 910, "Warm and cozy for winter evenings."),
    ("Quilted Lightweight Puffer Jacket", "PeakWear", 3499, "Water-repellent nylon puffer jacket with stand collar.", {"size": "M/L/XL", "fabric": "Nylon", "fit": "Regular", "color": "Olive"}, 4.5, 430, "Packs small and blocks wind well."),
    ("Festive Silk-Blend Kurta Set", "VastraHouse", 2799, "Embroidered straight kurta with matching churidar pyjama.", {"size": "M/L/XL", "fabric": "Silk Blend", "fit": "Regular", "color": "Maroon"}, 4.6, 560, "Rich festive sheen and comfortable cut."),
    ("Dry-Fit Training Joggers", "ActivePulse", 1299, "4-way stretch moisture-wicking joggers with zip pockets.", {"size": "S/M/L/XL", "fabric": "Polyester Spandex", "fit": "Tapered", "color": "Black"}, 4.5, 1120, "Great for gym and running."),
    ("Formal Single-Breasted Blazer", "RaymondStyle", 5499, "Two-button notch-lapel formal blazer in wool-poly blend.", {"size": "38/40/42/44", "fabric": "Poly Wool", "fit": "Tailored", "color": "Midnight Blue"}, 4.6, 280, "Sharp drape for interviews and events."),
    ("Checkered Flannel Overshirt", "DenimWorks", 1699, "Brushed cotton plaid flannel shirt for layering.", {"size": "M/L/XL", "fabric": "Brushed Cotton", "fit": "Relaxed", "color": "Red/Black"}, 4.4, 490, "Soft texture and sturdy buttons."),
    ("Cargo Utility Cotton Shorts", "TrailGear", 1199, "Knee-length 6-pocket cotton twill cargo shorts.", {"size": "30/32/34/36", "fabric": "Cotton Twill", "fit": "Relaxed", "color": "Sand"}, 4.3, 610, "Roomy pockets for weekend travel."),
    ("Merino Blend V-Neck Sweater", "PeakWear", 2299, "Fine-knit lightweight V-neck pullover sweater.", {"size": "M/L/XL", "fabric": "Merino Blend", "fit": "Regular", "color": "Burgundy"}, 4.5, 310, "Layers neatly over formal shirts."),
    ("Formal Wrinkle-Free Trouser", "RaymondStyle", 1999, "Flat-front wrinkle-resistant office trousers.", {"size": "30/32/34/36", "fabric": "Poly Viscose", "fit": "Regular", "color": "Charcoal"}, 4.4, 530, "Stays crisp through long workdays."),
    ("Graphic Oversized Drop-Shoulder Tee", "StreetVibe", 999, "240 GSM pure cotton oversized streetwear t-shirt.", {"size": "S/M/L/XL", "fabric": "100% Cotton", "fit": "Oversized", "color": "Off-White"}, 4.5, 840, "Heavyweight fabric with clean print."),
    ("Nehru Ethnic Waistcoat Jacket", "VastraHouse", 2199, "Sleeveless textured Nehru jacket with pocket square.", {"size": "M/L/XL", "fabric": "Jacquard", "fit": "Regular", "color": "Beige"}, 4.6, 410, "Elevates any plain kurta or shirt."),
    ("Performance Running Tank Top", "ActivePulse", 699, "Ultralight mesh-back sleeveless gym and running vest.", {"size": "S/M/L/XL", "fabric": "Micro Mesh", "fit": "Athletic", "color": "Cobalt"}, 4.3, 470, "Dries fast during intense workouts."),
    ("Classic Denim Trucker Jacket", "DenimWorks", 2999, "Washed cotton denim jacket with metal shank buttons.", {"size": "M/L/XL", "fabric": "100% Denim", "fit": "Regular", "color": "Vintage Blue"}, 4.6, 680, "Timeless layering piece."),
    ("Cotton Lounge Pyjama Set", "ThreadCraft", 1299, "Soft breathable cotton check pyjama and tee sleepwear set.", {"size": "M/L/XL", "fabric": "100% Cotton", "fit": "Relaxed", "color": "Navy Check"}, 4.5, 920, "Very comfortable for warm nights."),
])

womens_clothing = make_items("WMN7", "womens_clothing", [
    ("Floral Anarkali Cotton Kurti", "VastraHouse", 1399, "Block-printed pure cotton flared Anarkali kurti.", {"size": "S/M/L/XL", "fabric": "100% Cotton", "fit": "Flared", "color": "Teal"}, 4.6, 1150, "Vibrant print and breathable for daily wear."),
    ("High-Rise Straight Fit Jeans", "DenimWorks", 2299, "Ankle-length high-waisted straight denim jeans.", {"size": "26/28/30/32", "fabric": "Cotton Denim", "fit": "Straight", "color": "Light Wash"}, 4.5, 830, "Flattering high waist and soft denim."),
    ("Kanjivaram Art Silk Saree", "HeritageLoom", 4499, "Traditional woven art silk saree with zari border and blouse piece.", {"size": "Free Size", "fabric": "Art Silk", "fit": "Draped", "color": "Crimson Gold"}, 4.7, 690, "Rich border work for weddings and festivals."),
    ("Wrap Midi Summer Dress", "BloomWear", 1899, "V-neck floral wrap midi dress with flutter sleeves.", {"size": "S/M/L/XL", "fabric": "Viscose Rayon", "fit": "A-Line", "color": "Sage Green"}, 4.5, 740, "Flowy drape and adjustable waist tie."),
    ("Satin Button-Down Work Shirt", "UrbanThread", 1599, "Lustrous satin-finish collared blouse for office wear.", {"size": "S/M/L/XL", "fabric": "Poly Satin", "fit": "Regular", "color": "Champagne"}, 4.4, 420, "Polished look under blazers."),
    ("Chikankari Straight Kurta Set", "VastraHouse", 2499, "Lucknowi embroidered cotton kurta with palazzo pants.", {"size": "S/M/L/XL", "fabric": "Cotton Mulmul", "fit": "Straight", "color": "Pastel Pink"}, 4.7, 980, "Delicate embroidery and airy lining."),
    ("High-Waist Sculpt Yoga Leggings", "ActivePulse", 1399, "Squat-proof 4-way stretch high-rise leggings with side phone pocket.", {"size": "S/M/L/XL", "fabric": "Nylon Spandex", "fit": "Compression", "color": "Black"}, 4.6, 1460, "No-roll waistband and supportive fit."),
    ("Cable-Knit Open Cardigan", "PeakWear", 2199, "Cozy longline cable-knit cardigan with side pockets.", {"size": "S/M/L/XL", "fabric": "Acrylic Wool", "fit": "Relaxed", "color": "Oatmeal"}, 4.5, 510, "Warm layering for chilly mornings."),
    ("Tailored Double-Breasted Blazer", "UrbanThread", 3999, "Structured tailored blazer with satin lining.", {"size": "S/M/L/XL", "fabric": "Poly Viscose", "fit": "Tailored", "color": "Ivory"}, 4.6, 360, "Crisp shoulders for formal presentations."),
    ("Pleated Georgette Midi Skirt", "BloomWear", 1499, "Elasticated-waist accordion pleated midi skirt.", {"size": "S/M/L/XL", "fabric": "Georgette", "fit": "Flared", "color": "Emerald"}, 4.4, 470, "Holds pleats well and moves gracefully."),
    ("Ribbed Mock-Neck Crop Top", "StreetVibe", 799, "Stretchy ribbed cotton-blend mock-neck top.", {"size": "XS/S/M/L", "fabric": "Cotton Rib", "fit": "Fitted", "color": "Rust"}, 4.4, 890, "Pairs well with high-rise jeans."),
    ("Banarasi Organza Dupatta Suit", "HeritageLoom", 3299, "Three-piece ethnic suit with sheer Banarasi organza dupatta.", {"size": "S/M/L/XL", "fabric": "Chanderi + Organza", "fit": "Regular", "color": "Lavender"}, 4.6, 540, "Elegant festive ensemble."),
    ("Classic Belted Trench Coat", "PeakWear", 4999, "Water-resistant double-breasted mid-length trench coat.", {"size": "S/M/L/XL", "fabric": "Cotton Gabardine", "fit": "Regular", "color": "Camel"}, 4.7, 310, "Timeless silhouette and sturdy belt."),
    ("Relaxed Linen Wide-Leg Trousers", "CoastalWeave", 1999, "Breathable high-waist wide-leg linen trousers.", {"size": "S/M/L/XL", "fabric": "Linen Blend", "fit": "Wide-Leg", "color": "Sand"}, 4.5, 450, "Breezy comfort for travel and summer."),
    ("Sequin Evening Party Gown", "BloomWear", 3799, "Floor-length evening gown with subtle sequin bodice.", {"size": "S/M/L", "fabric": "Georgette", "fit": "A-Line", "color": "Midnight"}, 4.5, 290, "Comfortable lining and subtle sparkle."),
    ("Zip-Front Sports Bra", "ActivePulse", 999, "Medium-to-high impact front-zipper workout bra.", {"size": "S/M/L/XL", "fabric": "Polyester Elastane", "fit": "Fitted", "color": "Coral"}, 4.4, 710, "Easy to wear and remove post-workout."),
    ("Oversized Boyfriend Denim Shirt", "DenimWorks", 1699, "Soft enzyme-washed chambray denim shirt.", {"size": "S/M/L/XL", "fabric": "Cotton Chambray", "fit": "Oversized", "color": "Ice Blue"}, 4.5, 580, "Versatile as a shirt or light jacket."),
    ("Handloom Cotton Mulmul Saree", "HeritageLoom", 2199, "Featherlight handloom mulmul cotton saree with contrast pallu.", {"size": "Free Size", "fabric": "Mulmul Cotton", "fit": "Draped", "color": "Mustard"}, 4.6, 620, "Softest drape for all-day comfort."),
    ("Fleece Oversized Sweatshirt", "StreetVibe", 1499, "Soft fleece drop-shoulder pullover sweatshirt.", {"size": "S/M/L/XL", "fabric": "Cotton Fleece", "fit": "Oversized", "color": "Sage"}, 4.5, 810, "Cozy fleece inside with neat cuffs."),
    ("Modal Satin Pajama Co-ord Set", "ThreadCraft", 1599, "2-piece short-sleeve shirt and drawstring pajama set.", {"size": "S/M/L/XL", "fabric": "Modal Satin", "fit": "Relaxed", "color": "Dusty Rose"}, 4.6, 650, "Silky-soft and cool against skin."),
])

kids_clothing = make_items("KID8", "kids_clothing", [
    ("Dino Print Organic Cotton Tee", "LittleSprout", 499, "100% organic cotton graphic t-shirt for boys and girls.", {"age_group": "4-10 Years", "fabric": "Organic Cotton", "fit": "Regular", "color": "Mint"}, 4.6, 840, "Soft tagless neck for sensitive skin."),
    ("Floral Smocked Cotton Frock", "LittleSprout", 999, "Sleeveless smocked bodice summer dress with cotton lining.", {"age_group": "2-8 Years", "fabric": "100% Cotton", "fit": "Flared", "color": "Yellow"}, 4.7, 670, "Bright cheerful print and airy fit."),
    ("Denim Bib Dungaree Set", "TinyTrends", 1399, "Soft stretch denim dungaree with striped cotton tee.", {"age_group": "2-7 Years", "fabric": "Cotton Denim", "fit": "Relaxed", "color": "Blue"}, 4.6, 590, "Adjustable straps grow with the child."),
    ("Fleece Character Zip Hoodie", "CozyCub", 1199, "Warm fleece zip-up jacket with ribbed hem and hood.", {"age_group": "4-12 Years", "fabric": "Cotton Fleece", "fit": "Regular", "color": "Navy"}, 4.5, 720, "Keeps kids warm without feeling bulky."),
    ("Boys Cotton Kurta Pyjama Set", "VastraJunior", 1299, "Festive printed cotton kurta with elasticated pyjama.", {"age_group": "3-12 Years", "fabric": "100% Cotton", "fit": "Regular", "color": "Royal Blue"}, 4.6, 510, "Comfortable for long family functions."),
    ("Girls Lehenga Choli Ethnic Set", "VastraJunior", 1899, "Ready-to-wear embroidered choli and flared lehenga.", {"age_group": "3-12 Years", "fabric": "Silk Cotton", "fit": "Flared", "color": "Magenta"}, 4.7, 480, "Easy drawstring waist and soft lining."),
    ("Active Mesh Sports Shorts Pack", "ActiveJunior", 799, "Pack of 2 quick-dry athletic shorts with elastic waist.", {"age_group": "6-14 Years", "fabric": "Polyester Mesh", "fit": "Athletic", "color": "Black/Grey"}, 4.4, 630, "Great for school sports and play."),
    ("Stretch Jogger Track Pants", "ActiveJunior", 899, "Soft French terry joggers with reinforced knees.", {"age_group": "4-12 Years", "fabric": "French Terry", "fit": "Tapered", "color": "Olive"}, 4.5, 790, "Holds up well to playground rough-and-tumble."),
    ("Hooded Waterproof Raincoat", "RainBuddy", 999, "Lightweight waterproof rain poncho jacket with reflective strip.", {"age_group": "4-12 Years", "fabric": "PVC-FreeEVA", "fit": "Relaxed", "color": "Bright Yellow"}, 4.5, 440, "Fits easily over school backpacks."),
    ("Polka Dot Tulle Party Dress", "TinyTrends", 1599, "Layered soft tulle party dress with satin sash.", {"age_group": "2-9 Years", "fabric": "Tulle + Cotton Lining", "fit": "A-Line", "color": "Blush Pink"}, 4.6, 520, "Non-itchy cotton inner lining."),
    ("Polo Collar School Uniform Tee", "CampusWear", 599, "Fade-resistant breathable cotton-poly polo shirt.", {"age_group": "5-14 Years", "fabric": "Cotton Blend", "fit": "Regular", "color": "White"}, 4.4, 910, "Stain-resistant and easy to iron."),
    ("Quilted Sleeveless Puffer Vest", "CozyCub", 1099, "Lightweight padded sleeveless gilet for layering.", {"age_group": "4-12 Years", "fabric": "Polyester", "fit": "Regular", "color": "Red"}, 4.5, 360, "Warm core layer over full-sleeve tees."),
    ("Cotton Sleepsuit Romper 2-Pack", "LittleSprout", 999, "Two-way zip organic cotton footed sleepsuits for toddlers.", {"age_group": "0-24 Months", "fabric": "Organic Cotton", "fit": "Snug", "color": "Pastel Star"}, 4.8, 1120, "Two-way zip makes diaper changes effortless."),
    ("Striped Knitted Pullover Sweater", "CozyCub", 1149, "Soft acrylic-cotton knit crewneck sweater.", {"age_group": "3-10 Years", "fabric": "Cotton Knit", "fit": "Regular", "color": "Navy/White"}, 4.5, 410, "Zero itchiness and machine washable."),
    ("Elastic-Waist Chino Shorts", "TinyTrends", 699, "Breathable cotton twill shorts with adjustable inner waist.", {"age_group": "4-12 Years", "fabric": "Cotton Twill", "fit": "Regular", "color": "Khaki"}, 4.4, 530, "Smart look for birthdays and outings."),
    ("Glow-in-Dark Space Pajama Set", "CozyCub", 849, "100% cotton full-sleeve tee and pajama nightwear set.", {"age_group": "3-11 Years", "fabric": "100% Cotton", "fit": "Snug", "color": "Space Blue"}, 4.7, 960, "Kids love the glowing planet print."),
    ("Checkered Cotton Casual Shirt", "TinyTrends", 799, "Roll-up sleeve yarn-dyed cotton check shirt.", {"age_group": "4-12 Years", "fabric": "100% Cotton", "fit": "Regular", "color": "Red Check"}, 4.5, 470, "Soft fabric and neat collar."),
    ("Soft Denim Jeggings", "LittleSprout", 749, "Pull-on stretch denim jeggings with faux front pockets.", {"age_group": "3-11 Years", "fabric": "Cotton Elastane", "fit": "Slim", "color": "Dark Blue"}, 4.5, 680, "Stretchy like leggings, looks like jeans."),
    ("Thermal Innerwear Top & Bottom", "CozyCub", 799, "Warm brushed cotton-rich thermal base layer set.", {"age_group": "3-12 Years", "fabric": "Cotton Thermal", "fit": "Fitted", "color": "Cream"}, 4.6, 820, "Thin enough to wear under uniforms."),
    ("Cartoon Print Hooded Bathrobe", "LittleSprout", 949, "100% terry cotton absorbent hooded bathrobe with belt.", {"age_group": "2-8 Years", "fabric": "Terry Cotton", "fit": "Relaxed", "color": "Aqua"}, 4.6, 490, "Plush and fast-drying after bath."),
])

all_products = existing + electronics_gadgets + household_appliances + mens_clothing + womens_clothing + kids_clothing
catalog_path.write_text(json.dumps(all_products, indent=2), encoding="utf-8")

init_db()
added = seed_inventory()
print(f"Total products in products.json: {len(all_products)}")
print(f"New inventory rows seeded in commerce.db: {added}")