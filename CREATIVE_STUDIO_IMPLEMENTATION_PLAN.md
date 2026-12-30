# MetaOS AI Creative Studio — Implementation Plan

## 1. Existing Architecture Assessment
- **Backend**: FastAPI + SQLAlchemy + Alembic (`backend/app/`) with JWT auth, RBAC, multi-tenant `Organization` & `BusinessProfile` isolation, `BrandIdentityProfile`, `CreativeAsset`, `CreativeVariation`, `SocialPost`, `FestivalEvent`, and `LLMProvider` (Gemini `gemini-3.5-flash-lite`, OpenAI, Mock).
- **Frontend**: React 18 + TypeScript + Vite + Tailwind CSS + Zustand + TanStack Query + Lucide React (`frontend/src/`).
- **Existing Creative Studio**: Currently supports basic 4-template SVG poster generation (`CreativeStudioPage.tsx` + `BrandedTemplateImageProvider`) and social draft/calendar integration (`SocialMediaPage.tsx`). All existing endpoints (`/api/v1/businesses/{id}/creatives*`, `/social-posts*`, `/calendar`) will be preserved.

---

## 2. Design Engine Selection: Fabric.js (MIT License)
- **Polotno SDK**: Requires commercial licensing for watermark-free production use. Rejected to avoid licensing blockers.
- **React Konva**: Good for declarative shapes, but lacks built-in rich inline text editing (`IText`/`Textbox`) and native JSON serialization compared to Fabric.js.
- **Fabric.js (`fabric` v6, MIT)**: Selected as the single canvas engine. Provides native interactive selection, drag/resize/rotate, multi-selection, grouping, locking, z-ordering, inline editable `Textbox`, `Rect`/`Circle`/`Triangle`, `Image`, `loadFromJSON`/`toJSON` serialization, and high-resolution `toDataURL` PNG/JPEG export. Paired with **`jspdf`** (MIT) for client-side multi-page PDF export.

---

## 3. Data Model & API Architecture
New normalized tables in `backend/app/models/creative_studio.py` (all tenant-isolated via `organization_id` & `business_id`):
1. `brand_assets` — Uploaded logos, secondary logos, product images, illustrations.
2. `design_templates` — Editable design documents (versioned Fabric JSON) across Festival, Business, and Industry categories (32+ distinct starter templates).
3. `creative_designs` — Saved user designs (`schema_version`, `title`, `template_id`, `status`).
4. `design_pages` — Multi-page canvas documents (`page_order`, `width`, `height`, `background`, `document_json`).
5. `creative_versions` — Version history snapshots for designs.
6. `favourite_templates` — Per-user/business starred templates.
7. `creative_generation_jobs` & `generated_assets` — Tracked AI generation jobs & asset metadata.
8. `social_creative_variants` — Intelligently reflowed platform variants (Instagram, Stories, Reels, LinkedIn, X, Facebook, YouTube) with overflow detection and platform copy.

REST API mounted at `/api/v1/creative/*` (scoped by `business_id` query/header + authenticated `OrganizationMember` RBAC).

---

## 4. Editor & AI Workflow
- **AI Poster Generator**: Uses `LLMProvider` (Gemini) + `BrandIdentityProfile` + `DesignTemplate` to generate **3 genuinely distinct layout concepts** (`hero_split`, `centered_luxury`, `bold_promo_grid`) populated directly into editable Fabric.js objects. Critical business text (company name, phone, email, website, offer, CTA) is always rendered as editable `Textbox` objects, never baked into AI raster images.
- **Interactive Editor**: Top toolbar (Undo/Redo, Zoom, Save/Autosave, PNG/JPEG/PDF Export), 8-tab Left Sidebar (Templates, Elements, Text, Uploads, Brand Kit, AI Generation, Backgrounds, Layers), Central Fabric.js Canvas with keyboard shortcuts, Right Properties Panel, and Bottom Multi-Page Bar.
