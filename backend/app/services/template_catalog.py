from html import escape
from typing import Any

from sqlalchemy.orm import Session

from app.models.creative_studio import DesignTemplate


def build_fabric_document(
    *,
    width: int,
    height: int,
    bg_color: str,
    accent_color: str,
    layout_type: str,
    badge: str,
    headline: str,
    subtext: str,
    cta: str,
    company_name: str,
    website: str = "www.yourbrand.com",
    contact: str = "+91 98765 43210",
) -> dict[str, Any]:
    """Build an editable Fabric.js v6 JSON document with distinct layout compositions."""
    objects: list[dict[str, Any]] = []

    if layout_type == "centered_luxury":
        objects.extend([
            {
                "type": "Rect",
                "left": 56,
                "top": 56,
                "width": width - 112,
                "height": height - 112,
                "fill": "transparent",
                "stroke": accent_color,
                "strokeWidth": 3,
                "rx": 24,
                "ry": 24,
                "name": "border_frame",
            },
            {
                "type": "Circle",
                "left": width // 2 - 140,
                "top": 110,
                "radius": 140,
                "fill": accent_color,
                "opacity": 0.14,
                "name": "glow_orb",
            },
            {
                "type": "Textbox",
                "left": 100,
                "top": 110,
                "width": width - 200,
                "text": company_name.upper(),
                "fontSize": 28,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": accent_color,
                "textAlign": "center",
                "name": "company_name",
            },
            {
                "type": "Textbox",
                "left": 100,
                "top": 220,
                "width": width - 200,
                "text": badge.upper(),
                "fontSize": 20,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#E2E8F0",
                "textAlign": "center",
                "name": "badge_text",
            },
            {
                "type": "Textbox",
                "left": 90,
                "top": 310,
                "width": width - 180,
                "text": headline,
                "fontSize": 64,
                "fontWeight": "bold",
                "fontFamily": "Georgia",
                "fill": "#FFFFFF",
                "textAlign": "center",
                "name": "headline",
            },
            {
                "type": "Textbox",
                "left": 120,
                "top": 520,
                "width": width - 240,
                "text": subtext,
                "fontSize": 28,
                "fontFamily": "Inter",
                "fill": "#CBD5E1",
                "textAlign": "center",
                "name": "subtext",
            },
            {
                "type": "Rect",
                "left": width // 2 - 150,
                "top": 670,
                "width": 300,
                "height": 68,
                "fill": accent_color,
                "rx": 34,
                "ry": 34,
                "name": "cta_bg",
            },
            {
                "type": "Textbox",
                "left": width // 2 - 140,
                "top": 688,
                "width": 280,
                "text": cta,
                "fontSize": 24,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#0F172A",
                "textAlign": "center",
                "name": "cta_text",
            },
        ])
    elif layout_type == "hero_split":
        objects.extend([
            {
                "type": "Rect",
                "left": 0,
                "top": 0,
                "width": width // 2,
                "height": height,
                "fill": accent_color,
                "opacity": 0.16,
                "name": "split_panel",
            },
            {
                "type": "Textbox",
                "left": 72,
                "top": 90,
                "width": width - 144,
                "text": company_name,
                "fontSize": 32,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": accent_color,
                "textAlign": "left",
                "name": "company_name",
            },
            {
                "type": "Rect",
                "left": 72,
                "top": 180,
                "width": 260,
                "height": 42,
                "fill": accent_color,
                "rx": 8,
                "ry": 8,
                "name": "badge_bg",
            },
            {
                "type": "Textbox",
                "left": 86,
                "top": 189,
                "width": 232,
                "text": badge.upper(),
                "fontSize": 18,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#0F172A",
                "textAlign": "center",
                "name": "badge_text",
            },
            {
                "type": "Textbox",
                "left": 72,
                "top": 270,
                "width": width - 144,
                "text": headline,
                "fontSize": 68,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#FFFFFF",
                "textAlign": "left",
                "name": "headline",
            },
            {
                "type": "Textbox",
                "left": 72,
                "top": 520,
                "width": width - 160,
                "text": subtext,
                "fontSize": 28,
                "fontFamily": "Inter",
                "fill": "#E2E8F0",
                "textAlign": "left",
                "name": "subtext",
            },
            {
                "type": "Rect",
                "left": 72,
                "top": 680,
                "width": 280,
                "height": 64,
                "fill": "#FFFFFF",
                "rx": 12,
                "ry": 12,
                "name": "cta_bg",
            },
            {
                "type": "Textbox",
                "left": 84,
                "top": 698,
                "width": 256,
                "text": cta,
                "fontSize": 24,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": bg_color,
                "textAlign": "center",
                "name": "cta_text",
            },
        ])
    else:  # bold_promo_grid
        objects.extend([
            {
                "type": "Triangle",
                "left": width - 320,
                "top": -40,
                "width": 360,
                "height": 360,
                "fill": accent_color,
                "opacity": 0.22,
                "name": "corner_triangle",
            },
            {
                "type": "Textbox",
                "left": 72,
                "top": 80,
                "width": 520,
                "text": company_name,
                "fontSize": 30,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#FFFFFF",
                "textAlign": "left",
                "name": "company_name",
            },
            {
                "type": "Textbox",
                "left": 72,
                "top": 170,
                "width": width - 144,
                "text": badge.upper(),
                "fontSize": 24,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": accent_color,
                "textAlign": "left",
                "name": "badge_text",
            },
            {
                "type": "Rect",
                "left": 72,
                "top": 230,
                "width": width - 144,
                "height": 260,
                "fill": "#FFFFFF",
                "opacity": 0.08,
                "rx": 20,
                "ry": 20,
                "name": "promo_card",
            },
            {
                "type": "Textbox",
                "left": 100,
                "top": 265,
                "width": width - 200,
                "text": headline,
                "fontSize": 60,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#FFFFFF",
                "textAlign": "left",
                "name": "headline",
            },
            {
                "type": "Textbox",
                "left": 72,
                "top": 530,
                "width": width - 144,
                "text": subtext,
                "fontSize": 28,
                "fontFamily": "Inter",
                "fill": "#CBD5E1",
                "textAlign": "left",
                "name": "subtext",
            },
            {
                "type": "Rect",
                "left": 72,
                "top": 675,
                "width": 300,
                "height": 64,
                "fill": accent_color,
                "rx": 10,
                "ry": 10,
                "name": "cta_bg",
            },
            {
                "type": "Textbox",
                "left": 86,
                "top": 693,
                "width": 272,
                "text": cta,
                "fontSize": 24,
                "fontWeight": "bold",
                "fontFamily": "Inter",
                "fill": "#0F172A",
                "textAlign": "center",
                "name": "cta_text",
            },
        ])

    # Company info footer on all templates
    objects.extend([
        {
            "type": "Rect",
            "left": 0,
            "top": height - 110,
            "width": width,
            "height": 110,
            "fill": "#000000",
            "opacity": 0.35,
            "name": "footer_bar",
        },
        {
            "type": "Textbox",
            "left": 64,
            "top": height - 72,
            "width": width - 128,
            "text": f"{website}   |   {contact}",
            "fontSize": 22,
            "fontFamily": "Inter",
            "fill": "#F8FAFC",
            "textAlign": "center",
            "name": "company_info_footer",
        },
    ])

    for obj in objects:
        obj.setdefault("originX", "left")
        obj.setdefault("originY", "top")

    return {"version": "6.0.0", "background": bg_color, "objects": objects}


def _thumb(bg: str, accent: str, title: str, cat: str) -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 320 320">'
        f'<rect width="320" height="320" fill="{escape(bg)}"/>'
        f'<circle cx="260" cy="60" r="60" fill="{escape(accent)}" fill-opacity="0.25"/>'
        f'<rect x="20" y="20" width="280" height="280" rx="16" fill="none" stroke="{escape(accent)}" stroke-opacity="0.4" stroke-width="2"/>'
        f'<text x="32" y="72" fill="{escape(accent)}" font-family="Inter,sans-serif" font-size="12" font-weight="700">{escape(cat.upper())}</text>'
        f'<text x="32" y="160" fill="#FFFFFF" font-family="Inter,sans-serif" font-size="22" font-weight="700">{escape(title[:22])}</text>'
        f'<rect x="32" y="220" width="110" height="30" rx="15" fill="{escape(accent)}"/>'
        f"</svg>"
    )


STARTER_TEMPLATES = [
    # 8 Festival Templates
    ("Diwali Luxury Gold", "festival", "diwali", "luxury", "#0B132B", "#F59E0B", "centered_luxury", "Shubh Deepavali", "Illuminate Your Celebrations", "Festive offers across our flagship collection.", "Shop Festive Deals"),
    ("Holi Color Splash", "festival", "holi", "vibrant", "#3B0764", "#EC4899", "bold_promo_grid", "Happy Holi", "Celebrate Colors & Savings", "Flat 25% off on all seasonal favorites.", "Grab Offer"),
    ("Ganesh Chaturthi Blessings", "festival", "ganesh_chaturthi", "traditional", "#450A0A", "#FBBF24", "centered_luxury", "Ganpati Bappa Morya", "Auspicious Beginnings", "Special festive edition curated for your family.", "Explore Collection"),
    ("Eid Mubarak Elegance", "festival", "eid", "elegant", "#064E3B", "#FDE047", "centered_luxury", "Eid Mubarak", "Joy, Peace & Prosperity", "Exclusive Eid gifting & family bundles.", "Shop Eid Gifts"),
    ("Christmas Cheer", "festival", "christmas", "festive", "#7F1D1D", "#34D399", "hero_split", "Merry Christmas", "Unwrap Holiday Magic", "Limited-time holiday gifts & express delivery.", "Shop Holiday"),
    ("New Year 2027 Launch", "festival", "new_year", "modern", "#0F172A", "#38BDF8", "bold_promo_grid", "Happy New Year", "Step Into 2027 Strong", "Start the year with fresh upgrades & rewards.", "Claim New Year Offer"),
    ("Independence Day Pride", "festival", "independence_day", "patriotic", "#1E3A8A", "#FB923C", "hero_split", "15th August", "Proudly Serving India", "Freedom Sale — special prices all week.", "Celebrate & Save"),
    ("Republic Day Special", "festival", "republic_day", "patriotic", "#172554", "#22C55E", "centered_luxury", "26th January", "Saluting Progress", "Honoring our customers with exclusive benefits.", "View Offer"),
    # 10 Business Templates
    ("Product Launch Spotlight", "business", "product_launch", "minimal", "#111827", "#6366F1", "hero_split", "New Release", "Meet the Next Generation", "Engineered for performance, built for everyday life.", "Pre-Order Now"),
    ("New Arrivals Showcase", "business", "new_arrivals", "editorial", "#1E293B", "#F472B6", "centered_luxury", "Just Landed", "Fresh Season Arrivals", "Discover our newest curated designs today.", "Explore New"),
    ("Flash Sale 48 Hours", "business", "special_offers", "bold", "#4C0519", "#FB7185", "bold_promo_grid", "Limited Time", "Up To 40% Off Storewide", "Offer valid this weekend only while stocks last.", "Shop Sale"),
    ("Mega Discount Coupon", "business", "discounts", "high_contrast", "#09090B", "#FACC15", "bold_promo_grid", "Use Code: SAVE20", "Instant 20% Off Today", "Apply at checkout on orders above ₹1,499.", "Redeem Now"),
    ("Company Milestone", "business", "announcements", "corporate", "#0F172A", "#38BDF8", "hero_split", "Announcement", "10,000+ Happy Customers", "Thank you for trusting our team every step.", "Read Story"),
    ("We Are Hiring", "business", "hiring", "modern", "#1E1B4B", "#A78BFA", "hero_split", "Careers", "Join Our Growing Team", "Open roles in Engineering, Design & Growth.", "Apply Today"),
    ("Webinar & Event Invite", "business", "events", "tech", "#020617", "#2DD4BF", "bold_promo_grid", "Live Event", "Future of Growth 2027", "Reserve your free seat with industry leaders.", "Register Free"),
    ("Business Promotion", "business", "promotions", "clean", "#172554", "#60A5FA", "centered_luxury", "Partner With Us", "Scale Faster With Us", "Tailored solutions built for modern businesses.", "Book Demo"),
    ("Customer Testimonial", "business", "testimonials", "trust", "#064E3B", "#6EE7B7", "centered_luxury", "5-Star Review", "“Best decision this year!”", "Verified client feedback across 500+ deployments.", "See Case Study"),
    ("Service Spotlight", "business", "service_ads", "professional", "#1E293B", "#F59E0B", "hero_split", "Expert Service", "Reliable. Fast. Transparent.", "Schedule your consultation in under 60 seconds.", "Book Now"),
    # 14 Industry Templates
    ("Real Estate Luxury Villa", "industry", "real_estate", "luxury", "#1C1917", "#D97706", "centered_luxury", "Prime Property", "3 & 4 BHK Sky Residences", "Zero brokerage · Possession ready · Prime location.", "Schedule Visit"),
    ("Restaurant Chef Special", "industry", "restaurants", "warm", "#431407", "#FB923C", "bold_promo_grid", "Chef's Table", "Authentic Flavors, Fresh Daily", "Dine-in & express delivery · Family combos.", "Order Now"),
    ("EdTech Admission Open", "industry", "education", "academic", "#1E3A8A", "#FBBF24", "hero_split", "Admissions 2027", "Master In-Demand Skills", "Live mentorship, projects & placement support.", "Enroll Today"),
    ("Healthcare Wellness Check", "industry", "healthcare", "clean", "#042F2E", "#2DD4BF", "hero_split", "Preventive Care", "Full Body Health Checkup", "Same-day digital reports from certified labs.", "Book Checkup"),
    ("SaaS Cloud Launch", "industry", "technology", "futuristic", "#090D16", "#818CF8", "bold_promo_grid", "AI Platform", "Automate Your Workflow", "Start your 14-day free trial with zero setup.", "Start Free Trial"),
    ("Retail Boutique Edit", "industry", "retail", "chic", "#3F1D38", "#F9A8D4", "centered_luxury", "Weekend Edit", "Handcrafted Everyday Luxury", "Visit our flagship store or shop online.", "Shop Collection"),
    ("Fitness Transformation", "industry", "fitness", "energetic", "#18181B", "#22C55E", "bold_promo_grid", "Transform Now", "90-Day Strength & Conditioning", "Personal coaching + custom nutrition included.", "Join Club"),
    ("Finance Wealth Advisory", "industry", "finance", "executive", "#0F172A", "#94A3B8", "hero_split", "Wealth Planning", "Grow & Protect Your Capital", "SEBI-aligned portfolios with transparent fees.", "Consult Advisor"),
    ("Automotive EV Test Drive", "industry", "automotive", "sleek", "#09090B", "#38BDF8", "hero_split", "All-Electric", "500km Range. Zero Compromise.", "Book a complimentary doorstep test drive.", "Book Test Drive"),
    ("Travel Holiday Package", "industry", "travel", "scenic", "#0C4A6E", "#FDE047", "centered_luxury", "Summer Escapes", "Curated 5-Night Getaways", "Flights, boutique stays & guided tours included.", "Explore Packages"),
    ("Jewelry Bridal Heritage", "industry", "jewelry", "royal", "#450A0A", "#FCD34D", "centered_luxury", "Bridal Edit", "Timeless Gold & Diamond Craft", "BIS Hallmarked · Custom bridal appointments.", "Book Viewing"),
    ("Fashion Streetwear Drop", "industry", "fashion", "bold", "#18181B", "#F43F5E", "bold_promo_grid", "Limited Drop", "Oversized Essentials Vol. 4", "Heavyweight cotton · Ships worldwide.", "Cop Now"),
    ("Beauty Skincare Glow", "industry", "beauty", "minimal", "#4A044E", "#F0ABFC", "centered_luxury", "Clean Beauty", "Radiance Serum With Vitamin C", "Dermatologist tested · Cruelty-free formula.", "Shop Skincare"),
    ("B2B SaaS ROI", "industry", "saas", "modern", "#0F172A", "#10B981", "hero_split", "Enterprise Ready", "Cut Marketing Waste By 35%", "Unified analytics, AI agents & safety guardrails.", "Request Demo"),
]


def ensure_starter_templates(db: Session) -> list[DesignTemplate]:
    """Seed the 32 starter editable templates if not yet present."""
    existing_count = db.query(DesignTemplate).filter(DesignTemplate.is_system.is_(True)).count()
    if existing_count >= len(STARTER_TEMPLATES):
        return db.query(DesignTemplate).order_by(DesignTemplate.category, DesignTemplate.name).all()

    existing_names = {
        row[0] for row in db.query(DesignTemplate.name).filter(DesignTemplate.is_system.is_(True)).all()
    }
    for (
        name,
        cat,
        subcat,
        style,
        bg,
        accent,
        layout,
        badge,
        headline,
        subtext,
        cta,
    ) in STARTER_TEMPLATES:
        if name in existing_names:
            continue
        doc = build_fabric_document(
            width=1080,
            height=1080,
            bg_color=bg,
            accent_color=accent,
            layout_type=layout,
            badge=badge,
            headline=headline,
            subtext=subtext,
            cta=cta,
            company_name="{{company_name}}",
            website="{{website}}",
            contact="{{contact}}",
        )
        db.add(
            DesignTemplate(
                name=name,
                category=cat,
                subcategory=subcat,
                design_style=style,
                width=1080,
                height=1080,
                supported_platforms=["instagram", "facebook", "linkedin", "x"],
                thumbnail_svg=_thumb(bg, accent, name, subcat),
                document_json=doc,
                is_system=True,
            )
        )
    db.commit()
    return db.query(DesignTemplate).order_by(DesignTemplate.category, DesignTemplate.name).all()
