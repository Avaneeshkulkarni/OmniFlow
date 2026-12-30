import { ChangeEvent, useCallback, useEffect, useRef, useState } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import * as fabric from "fabric";
import { jsPDF } from "jspdf";
import {
  AlignCenter,
  AlignLeft,
  AlignRight,
  ArrowDown,
  ArrowUp,
  Copy,
  Download,
  FileImage,
  ImagePlus,
  Layers,
  LayoutTemplate,
  Lock,
  Palette,
  Plus,
  Redo2,
  Save,
  Shapes,
  Share2,
  Sparkles,
  Star,
  Trash2,
  Type,
  Undo2,
  Unlock,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { api } from "@/lib/api";
import { useAppStore } from "@/stores/useAppStore";
import type { AIConcept, DesignPage, DesignTemplate, SocialVariant } from "@/types/domain";

type SidebarTab =
  | "templates"
  | "ai"
  | "elements"
  | "text"
  | "brand"
  | "uploads"
  | "backgrounds"
  | "layers";

const DIMENSION_PRESETS = [
  { label: "Instagram Post (1080×1080)", width: 1080, height: 1080 },
  { label: "Instagram Story (1080×1920)", width: 1080, height: 1920 },
  { label: "LinkedIn Post (1200×627)", width: 1200, height: 627 },
  { label: "X / Twitter (1600×900)", width: 1600, height: 900 },
  { label: "YouTube Thumb (1280×720)", width: 1280, height: 720 },
];

const BG_SWATCHES = [
  "#0B132B",
  "#0F172A",
  "#1E1B4B",
  "#3B0764",
  "#450A0A",
  "#064E3B",
  "#18181B",
  "#FFFFFF",
];

export function CreativeStudioPage() {
  const queryClient = useQueryClient();
  const activeBusinessId = useAppStore((s) => s.activeBusinessId);
  const { data: businesses = [] } = useQuery({
    queryKey: ["businesses"],
    queryFn: api.listBusinesses,
  });
  const businessId = activeBusinessId || businesses[0]?.id || null;

  const canvasElRef = useRef<HTMLCanvasElement | null>(null);
  const fabricRef = useRef<fabric.Canvas | null>(null);
  const historyRef = useRef<string[]>([]);
  const historyIdxRef = useRef<number>(-1);
  const skipHistoryRef = useRef<boolean>(false);

  const [activeTab, setActiveTab] = useState<SidebarTab>("templates");
  const [designId, setDesignId] = useState<string | null>(null);
  const [designTitle, setDesignTitle] = useState("Untitled Poster");
  const [pages, setPages] = useState<DesignPage[]>([
    {
      page_order: 0,
      name: "Page 1",
      width: 1080,
      height: 1080,
      background: "#0F172A",
      document_json: { version: "6.0.0", background: "#0F172A", objects: [] },
    },
  ]);
  const [activePageIdx, setActivePageIdx] = useState(0);
  const [zoom, setZoom] = useState(0.45);
  const [selectedObj, setSelectedObj] = useState<fabric.FabricObject | null>(null);
  const [layerObjects, setLayerObjects] = useState<fabric.FabricObject[]>([]);
  const [, setTick] = useState(0);
  const [saveNotice, setSaveNotice] = useState<string | null>(null);

  // Template filters
  const [tplSearch, setTplSearch] = useState("");
  const [tplCategory, setTplCategory] = useState("");

  // AI Poster Generator state
  const [aiPrompt, setAiPrompt] = useState(
    "Create a premium Diwali promotional poster with festive offer, logo, phone number and website"
  );
  const [aiOccasion, setAiOccasion] = useState("Diwali");
  const [aiOffer, setAiOffer] = useState("Flat 25% Off Festive Sale");
  const [aiStyle, setAiStyle] = useState("modern luxury");
  const [aiLanguage, setAiLanguage] = useState("en");
  const [aiConcepts, setAiConcepts] = useState<AIConcept[]>([]);
  const [adaptedVariants, setAdaptedVariants] = useState<SocialVariant[]>([]);

  const { data: brandKit } = useQuery({
    queryKey: ["brand-kit", businessId],
    queryFn: () => api.getBrandKit(businessId!),
    enabled: Boolean(businessId),
  });

  const { data: brandAssets = [] } = useQuery({
    queryKey: ["brand-assets", businessId],
    queryFn: () => api.listBrandAssets(businessId!),
    enabled: Boolean(businessId),
  });

  const { data: templates = [] } = useQuery({
    queryKey: ["creative-templates", tplCategory, tplSearch],
    queryFn: () => api.listTemplates(tplCategory || undefined, tplSearch || undefined),
    enabled: Boolean(businessId),
  });

  const { data: savedDesigns = [] } = useQuery({
    queryKey: ["creative-designs", businessId],
    queryFn: () => api.listDesigns(businessId!),
    enabled: Boolean(businessId),
  });

  const currentPage = pages[activePageIdx] || pages[0];

  const syncLayerList = useCallback(() => {
    const c = fabricRef.current;
    if (!c) return;
    setLayerObjects([...c.getObjects()].reverse());
  }, []);

  const pushHistory = useCallback(() => {
    const c = fabricRef.current;
    if (!c || skipHistoryRef.current) return;
    const json = JSON.stringify(c.toJSON());
    const next = historyRef.current.slice(0, historyIdxRef.current + 1);
    next.push(json);
    historyRef.current = next.slice(-40);
    historyIdxRef.current = historyRef.current.length - 1;
  }, []);

  // Initialize Fabric.js canvas
  useEffect(() => {
    if (!canvasElRef.current) return;
    const canvas = new fabric.Canvas(canvasElRef.current, {
      width: currentPage.width,
      height: currentPage.height,
      backgroundColor: currentPage.background || "#0F172A",
      preserveObjectStacking: true,
    });
    fabricRef.current = canvas;

    const onSelect = () => {
      setSelectedObj(canvas.getActiveObject() || null);
      setTick((t) => t + 1);
    };
    const onMutate = () => {
      pushHistory();
      syncLayerList();
      setTick((t) => t + 1);
    };

    canvas.on("selection:created", onSelect);
    canvas.on("selection:updated", onSelect);
    canvas.on("selection:cleared", () => setSelectedObj(null));
    canvas.on("object:added", onMutate);
    canvas.on("object:modified", onMutate);
    canvas.on("object:removed", onMutate);

    return () => {
      canvas.dispose();
      fabricRef.current = null;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [businessId]);

  const loadDocumentIntoCanvas = useCallback(
    async (doc: Record<string, unknown>, width: number, height: number) => {
      const c = fabricRef.current;
      if (!c) return;
      const normalized = {
        ...doc,
        objects: Array.isArray(doc.objects)
          ? (doc.objects as Array<Record<string, unknown>>).map((obj) => ({
              originX: "left",
              originY: "top",
              ...obj,
            }))
          : [],
      };
      skipHistoryRef.current = true;
      c.setDimensions({ width, height });
      await c.loadFromJSON(normalized);
      c.renderAll();
      skipHistoryRef.current = false;
      pushHistory();
      syncLayerList();
      setSelectedObj(null);
    },
    [pushHistory, syncLayerList]
  );

  // Keyboard shortcuts
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      const c = fabricRef.current;
      if (!c) return;

      if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "z") {
        e.preventDefault();
        handleUndo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "y") {
        e.preventDefault();
        handleRedo();
      } else if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "d") {
        e.preventDefault();
        handleDuplicateSelected();
      } else if (e.key === "Delete" || e.key === "Backspace") {
        const active = c.getActiveObject();
        if (active && !(active as fabric.Textbox).isEditing) {
          c.remove(active);
          c.discardActiveObject();
          c.renderAll();
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  });

  function snapshotCurrentPage(): DesignPage[] {
    const c = fabricRef.current;
    if (!c) return pages;
    const doc = c.toJSON() as Record<string, unknown>;
    return pages.map((p, i) =>
      i === activePageIdx
        ? { ...p, document_json: doc, background: String(c.backgroundColor || p.background) }
        : p
    );
  }

  async function switchPage(idx: number) {
    const updated = snapshotCurrentPage();
    setPages(updated);
    setActivePageIdx(idx);
    const target = updated[idx];
    if (target) {
      await loadDocumentIntoCanvas(target.document_json, target.width, target.height);
    }
  }

  async function handleUndo() {
    if (historyIdxRef.current <= 0 || !fabricRef.current) return;
    historyIdxRef.current -= 1;
    skipHistoryRef.current = true;
    await fabricRef.current.loadFromJSON(JSON.parse(historyRef.current[historyIdxRef.current]));
    fabricRef.current.renderAll();
    skipHistoryRef.current = false;
    syncLayerList();
  }

  async function handleRedo() {
    if (historyIdxRef.current >= historyRef.current.length - 1 || !fabricRef.current) return;
    historyIdxRef.current += 1;
    skipHistoryRef.current = true;
    await fabricRef.current.loadFromJSON(JSON.parse(historyRef.current[historyIdxRef.current]));
    fabricRef.current.renderAll();
    skipHistoryRef.current = false;
    syncLayerList();
  }

  function applyBrandPlaceholders(doc: Record<string, unknown>): Record<string, unknown> {
    const raw = JSON.stringify(doc);
    const company = brandKit?.company_name || "Your Brand";
    const web = brandKit?.website || "www.yourbrand.com";
    const contactParts = brandKit?.contact_info
      ? Object.values(brandKit.contact_info).filter(Boolean)
      : [];
    const contact = contactParts.length > 0 ? contactParts.join(" · ") : "+91 98765 43210";
    const replaced = raw
      .replace(/\{\{company_name\}\}/g, company)
      .replace(/\{\{website\}\}/g, web)
      .replace(/\{\{contact\}\}/g, contact);
    return JSON.parse(replaced) as Record<string, unknown>;
  }

  async function handleUseTemplate(tpl: DesignTemplate) {
    const doc = applyBrandPlaceholders(tpl.document_json);
    const nextPages = pages.map((p, i) =>
      i === activePageIdx
        ? { ...p, width: tpl.width, height: tpl.height, document_json: doc }
        : p
    );
    setPages(nextPages);
    setDesignTitle(tpl.name);
    await loadDocumentIntoCanvas(doc, tpl.width, tpl.height);
  }

  async function handleUseConcept(concept: AIConcept) {
    const nextPages = pages.map((p, i) =>
      i === activePageIdx ? { ...p, document_json: concept.document_json } : p
    );
    setPages(nextPages);
    setDesignTitle(concept.concept_name);
    await loadDocumentIntoCanvas(concept.document_json, currentPage.width, currentPage.height);
  }

  function addText(text: string, fontSize: number, fontWeight: "normal" | "bold" = "normal") {
    const c = fabricRef.current;
    if (!c) return;
    const tb = new fabric.Textbox(text, {
      left: 120,
      top: 160,
      width: 520,
      fontSize,
      fontWeight,
      fontFamily: "Inter",
      fill: "#FFFFFF",
      originX: "left",
      originY: "top",
    });
    c.add(tb);
    c.setActiveObject(tb);
    c.renderAll();
  }

  function addShape(kind: "rect" | "circle" | "triangle" | "cta") {
    const c = fabricRef.current;
    if (!c) return;
    const fill = brandKit?.brand_colors?.[1] || "#6366F1";
    let obj: fabric.FabricObject;
    if (kind === "circle") {
      obj = new fabric.Circle({ left: 200, top: 200, radius: 90, fill, originX: "left", originY: "top" });
    } else if (kind === "triangle") {
      obj = new fabric.Triangle({ left: 200, top: 200, width: 180, height: 160, fill, originX: "left", originY: "top" });
    } else if (kind === "cta") {
      obj = new fabric.Rect({ left: 200, top: 200, width: 280, height: 64, rx: 32, ry: 32, fill, originX: "left", originY: "top" });
    } else {
      obj = new fabric.Rect({ left: 200, top: 200, width: 240, height: 160, rx: 12, ry: 12, fill, originX: "left", originY: "top" });
    }
    c.add(obj);
    c.setActiveObject(obj);
    c.renderAll();
  }

  async function addImageFromUrl(dataUrl: string) {
    const c = fabricRef.current;
    if (!c) return;
    const img = await fabric.FabricImage.fromURL(dataUrl);
    img.scaleToWidth(260);
    img.set({ left: 100, top: 100, originX: "left", originY: "top" });
    c.add(img);
    c.setActiveObject(img);
    c.renderAll();
  }

  function setCanvasBackground(color: string) {
    const c = fabricRef.current;
    if (!c) return;
    c.backgroundColor = color;
    c.renderAll();
    pushHistory();
  }

  async function handleDuplicateSelected() {
    const c = fabricRef.current;
    const active = c?.getActiveObject();
    if (!c || !active) return;
    const cloned = await active.clone();
    cloned.set({ left: (active.left || 0) + 28, top: (active.top || 0) + 28 });
    c.add(cloned);
    c.setActiveObject(cloned);
    c.renderAll();
  }

  function updateSelectedProp(key: string, value: unknown) {
    const c = fabricRef.current;
    if (!c || !selectedObj) return;
    selectedObj.set(key as keyof fabric.FabricObject, value as never);
    c.renderAll();
    setTick((t) => t + 1);
  }

  function toggleLockSelected() {
    if (!selectedObj || !fabricRef.current) return;
    const nextLocked = !selectedObj.lockMovementX;
    selectedObj.set({
      lockMovementX: nextLocked,
      lockMovementY: nextLocked,
      lockScalingX: nextLocked,
      lockScalingY: nextLocked,
      lockRotation: nextLocked,
    });
    fabricRef.current.renderAll();
    setTick((t) => t + 1);
  }

  const saveMutation = useMutation({
    mutationFn: async () => {
      const updatedPages = snapshotCurrentPage();
      setPages(updatedPages);
      if (designId) {
        return api.updateDesign(businessId!, designId, {
          title: designTitle,
          pages: updatedPages,
        });
      }
      return api.createDesign(businessId!, { title: designTitle, pages: updatedPages });
    },
    onSuccess: (saved) => {
      setDesignId(saved.id);
      setSaveNotice(`Saved at ${new Date().toLocaleTimeString()}`);
      queryClient.invalidateQueries({ queryKey: ["creative-designs", businessId] });
    },
  });

  const aiMutation = useMutation({
    mutationFn: () =>
      api.generateAIConcepts(businessId!, {
        prompt: aiPrompt,
        occasion: aiOccasion || undefined,
        offer: aiOffer || undefined,
        language: aiLanguage,
        design_style: aiStyle,
        width: currentPage.width,
        height: currentPage.height,
      }),
    onSuccess: async (res) => {
      setAiConcepts(res.concepts);
      if (res.concepts[0]) {
        await handleUseConcept(res.concepts[0]);
      }
    },
  });

  const adaptMutation = useMutation({
    mutationFn: async () => {
      let id = designId;
      if (!id) {
        const saved = await saveMutation.mutateAsync();
        id = saved.id;
      }
      return api.adaptDesignPlatforms(businessId!, id!, [
        "instagram_post",
        "instagram_story",
        "linkedin_post",
        "x_post",
      ]);
    },
    onSuccess: (variants) => setAdaptedVariants(variants),
  });

  const uploadMutation = useMutation({
    mutationFn: (body: { asset_type: string; name: string; data_url: string; mime_type: string }) =>
      api.uploadBrandAsset(businessId!, body),
    onSuccess: async (asset) => {
      queryClient.invalidateQueries({ queryKey: ["brand-assets", businessId] });
      await addImageFromUrl(asset.data_url);
    },
  });

  function handleFileUpload(e: ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    const reader = new FileReader();
    reader.onload = () => {
      if (typeof reader.result === "string") {
        uploadMutation.mutate({
          asset_type: "logo",
          name: file.name,
          data_url: reader.result,
          mime_type: file.type || "image/png",
        });
      }
    };
    reader.readAsDataURL(file);
    e.target.value = "";
  }

  function exportImage(format: "png" | "jpeg") {
    const c = fabricRef.current;
    if (!c) return;
    const dataUrl = c.toDataURL({ format, quality: 0.95, multiplier: 1 });
    const a = document.createElement("a");
    a.href = dataUrl;
    a.download = `${designTitle.replace(/\s+/g, "_")}.${format}`;
    a.click();
  }

  async function exportMultiPagePdf() {
    const c = fabricRef.current;
    if (!c) return;
    const allPages = snapshotCurrentPage();
    const pdf = new jsPDF({
      orientation: currentPage.width >= currentPage.height ? "l" : "p",
      unit: "px",
      format: [currentPage.width, currentPage.height],
    });
    for (let i = 0; i < allPages.length; i++) {
      if (i > 0) pdf.addPage([allPages[i].width, allPages[i].height]);
      await loadDocumentIntoCanvas(allPages[i].document_json, allPages[i].width, allPages[i].height);
      const imgData = c.toDataURL({ format: "png", multiplier: 1 });
      pdf.addImage(imgData, "PNG", 0, 0, allPages[i].width, allPages[i].height);
    }
    pdf.save(`${designTitle.replace(/\s+/g, "_")}.pdf`);
    await loadDocumentIntoCanvas(
      allPages[activePageIdx].document_json,
      allPages[activePageIdx].width,
      allPages[activePageIdx].height
    );
  }

  if (!businessId) {
    return <p className="text-sm text-slate-400">Create a business workspace in Settings first.</p>;
  }

  const sidebarTabs: Array<{ id: SidebarTab; label: string; icon: typeof LayoutTemplate }> = [
    { id: "templates", label: "Templates", icon: LayoutTemplate },
    { id: "ai", label: "AI Poster", icon: Sparkles },
    { id: "elements", label: "Elements", icon: Shapes },
    { id: "text", label: "Text", icon: Type },
    { id: "brand", label: "Brand Kit", icon: Palette },
    { id: "uploads", label: "Uploads", icon: ImagePlus },
    { id: "backgrounds", label: "Background", icon: FileImage },
    { id: "layers", label: "Layers", icon: Layers },
  ];

  const isTextbox = selectedObj?.type === "textbox" || selectedObj?.type === "Textbox";

  return (
    <div className="flex flex-col h-screen -m-6 bg-slate-950 text-slate-100">
      {/* Top Toolbar */}
      <div className="h-13 px-4 py-2 border-b border-slate-800 bg-slate-900/90 flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <input
            value={designTitle}
            onChange={(e) => setDesignTitle(e.target.value)}
            className="bg-slate-950 border border-slate-700 rounded-md px-2.5 py-1 text-sm font-semibold w-48"
          />
          <button type="button" onClick={handleUndo} title="Undo (Ctrl+Z)" className="p-1.5 rounded hover:bg-slate-800">
            <Undo2 className="h-4 w-4" />
          </button>
          <button type="button" onClick={handleRedo} title="Redo (Ctrl+Y)" className="p-1.5 rounded hover:bg-slate-800">
            <Redo2 className="h-4 w-4" />
          </button>
          <select
            value={`${currentPage.width}x${currentPage.height}`}
            onChange={async (e) => {
              const [w, h] = e.target.value.split("x").map(Number);
              const next = pages.map((p, i) => (i === activePageIdx ? { ...p, width: w, height: h } : p));
              setPages(next);
              fabricRef.current?.setDimensions({ width: w, height: h });
              fabricRef.current?.renderAll();
            }}
            className="bg-slate-950 border border-slate-700 rounded-md px-2 py-1 text-xs"
          >
            {DIMENSION_PRESETS.map((d) => (
              <option key={d.label} value={`${d.width}x${d.height}`}>
                {d.label}
              </option>
            ))}
          </select>
        </div>

        <div className="flex items-center gap-2 text-xs">
          {saveNotice && <span className="text-emerald-400">{saveNotice}</span>}
          <button type="button" onClick={() => setZoom((z) => Math.max(0.25, z - 0.1))} className="p-1.5 rounded hover:bg-slate-800">
            <ZoomOut className="h-4 w-4" />
          </button>
          <span className="w-10 text-center">{Math.round(zoom * 100)}%</span>
          <button type="button" onClick={() => setZoom((z) => Math.min(1.5, z + 0.1))} className="p-1.5 rounded hover:bg-slate-800">
            <ZoomIn className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => saveMutation.mutate()}
            className="inline-flex items-center gap-1 rounded-md bg-indigo-600 hover:bg-indigo-500 px-3 py-1.5 font-medium"
          >
            <Save className="h-3.5 w-3.5" /> Save
          </button>
          <button
            type="button"
            onClick={() => adaptMutation.mutate()}
            className="inline-flex items-center gap-1 rounded-md bg-slate-800 hover:bg-slate-700 px-2.5 py-1.5"
          >
            <Share2 className="h-3.5 w-3.5" /> Adapt Social
          </button>
          <button type="button" onClick={() => exportImage("png")} className="inline-flex items-center gap-1 rounded-md border border-slate-700 px-2.5 py-1.5 hover:bg-slate-800">
            <Download className="h-3.5 w-3.5" /> PNG
          </button>
          <button type="button" onClick={() => exportImage("jpeg")} className="rounded-md border border-slate-700 px-2.5 py-1.5 hover:bg-slate-800">
            JPEG
          </button>
          <button type="button" onClick={exportMultiPagePdf} className="rounded-md border border-slate-700 px-2.5 py-1.5 hover:bg-slate-800">
            PDF
          </button>
        </div>
      </div>

      {/* Main Workspace */}
      <div className="flex-1 flex min-h-0">
        {/* Left Icon Rail */}
        <div className="w-16 border-r border-slate-800 bg-slate-900 flex flex-col items-center py-2 gap-1">
          {sidebarTabs.map((t) => {
            const Icon = t.icon;
            return (
              <button
                key={t.id}
                type="button"
                onClick={() => setActiveTab(t.id)}
                className={`w-14 py-2 rounded-lg flex flex-col items-center gap-1 text-[10px] ${
                  activeTab === t.id ? "bg-indigo-600 text-white" : "text-slate-400 hover:bg-slate-800"
                }`}
              >
                <Icon className="h-4 w-4" />
                {t.label}
              </button>
            );
          })}
        </div>

        {/* Left Drawer */}
        <div className="w-64 shrink-0 border-r border-slate-800 bg-slate-900/60 p-3 overflow-y-auto space-y-3 text-xs">
          {activeTab === "templates" && (
            <>
              <input
                value={tplSearch}
                onChange={(e) => setTplSearch(e.target.value)}
                placeholder="Search 32+ templates..."
                className="w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5"
              />
              <div className="flex gap-1 flex-wrap">
                {["", "festival", "business", "industry"].map((cat) => (
                  <button
                    key={cat || "all"}
                    type="button"
                    onClick={() => setTplCategory(cat)}
                    className={`px-2 py-0.5 rounded capitalize ${
                      tplCategory === cat ? "bg-indigo-600 text-white" : "bg-slate-800 text-slate-300"
                    }`}
                  >
                    {cat || "All"}
                  </button>
                ))}
              </div>
              <div className="grid grid-cols-2 gap-2">
                {templates.map((tpl) => (
                  <div key={tpl.id} className="rounded-lg border border-slate-800 bg-slate-950 p-1.5 space-y-1">
                    <div
                      onClick={() => handleUseTemplate(tpl)}
                      className="cursor-pointer rounded overflow-hidden aspect-square"
                      dangerouslySetInnerHTML={{ __html: tpl.thumbnail_svg }}
                    />
                    <div className="flex items-center justify-between gap-1">
                      <span className="truncate font-medium text-[11px]">{tpl.name}</span>
                      <button
                        type="button"
                        onClick={() =>
                          api.toggleFavoriteTemplate(tpl.id).then(() =>
                            queryClient.invalidateQueries({ queryKey: ["creative-templates"] })
                          )
                        }
                      >
                        <Star className={`h-3 w-3 ${tpl.is_favorite ? "fill-amber-400 text-amber-400" : "text-slate-500"}`} />
                      </button>
                    </div>
                  </div>
                ))}
              </div>
            </>
          )}

          {activeTab === "ai" && (
            <div className="space-y-3">
              <div className="font-semibold text-sm">AI Poster Generator (3 Concepts)</div>
              <textarea
                rows={3}
                value={aiPrompt}
                onChange={(e) => setAiPrompt(e.target.value)}
                className="w-full rounded-md border border-slate-700 bg-slate-950 p-2"
              />
              <input value={aiOccasion} onChange={(e) => setAiOccasion(e.target.value)} placeholder="Occasion (e.g. Diwali)" className="w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5" />
              <input value={aiOffer} onChange={(e) => setAiOffer(e.target.value)} placeholder="Offer / Headline" className="w-full rounded-md border border-slate-700 bg-slate-950 px-2.5 py-1.5" />
              <div className="grid grid-cols-2 gap-2">
                <input value={aiStyle} onChange={(e) => setAiStyle(e.target.value)} placeholder="Style" className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1.5" />
                <select value={aiLanguage} onChange={(e) => setAiLanguage(e.target.value)} className="rounded-md border border-slate-700 bg-slate-950 px-2 py-1.5">
                  <option value="en">English</option>
                  <option value="hi">Hindi</option>
                  <option value="mr">Marathi</option>
                </select>
              </div>
              <button
                type="button"
                onClick={() => aiMutation.mutate()}
                disabled={aiMutation.isPending}
                className="w-full rounded-md bg-indigo-600 hover:bg-indigo-500 py-2 font-medium text-white"
              >
                {aiMutation.isPending ? "Generating 3 Concepts..." : "Generate Editable Concepts"}
              </button>
              {aiMutation.isError && (
                <p className="text-rose-400 text-[11px]">
                  {aiMutation.error instanceof Error ? aiMutation.error.message : "Failed to generate poster"}
                </p>
              )}
              {aiConcepts.map((c) => (
                <div key={c.concept_name} className="rounded-lg border border-slate-800 bg-slate-950 p-2.5 space-y-1">
                  <div className="font-semibold text-indigo-400">{c.concept_name}</div>
                  <div className="text-slate-400">{c.rationale}</div>
                  <button
                    type="button"
                    onClick={() => handleUseConcept(c)}
                    className="mt-1 w-full rounded bg-slate-800 hover:bg-slate-700 py-1 font-medium"
                  >
                    Load into Editor
                  </button>
                </div>
              ))}
            </div>
          )}

          {activeTab === "elements" && (
            <div className="grid grid-cols-2 gap-2">
              <button type="button" onClick={() => addShape("rect")} className="rounded-lg border border-slate-700 p-3 hover:bg-slate-800">Rectangle</button>
              <button type="button" onClick={() => addShape("circle")} className="rounded-lg border border-slate-700 p-3 hover:bg-slate-800">Circle</button>
              <button type="button" onClick={() => addShape("triangle")} className="rounded-lg border border-slate-700 p-3 hover:bg-slate-800">Triangle</button>
              <button type="button" onClick={() => addShape("cta")} className="rounded-lg border border-slate-700 p-3 hover:bg-slate-800">CTA Pill</button>
            </div>
          )}

          {activeTab === "text" && (
            <div className="space-y-2">
              <button type="button" onClick={() => addText("Add a Bold Heading", 56, "bold")} className="w-full text-left rounded-lg border border-slate-700 p-3 text-base font-bold hover:bg-slate-800">Add Heading</button>
              <button type="button" onClick={() => addText("Add a Subheading", 32, "bold")} className="w-full text-left rounded-lg border border-slate-700 p-2.5 text-sm font-semibold hover:bg-slate-800">Add Subheading</button>
              <button type="button" onClick={() => addText("Add supporting body copy here.", 22, "normal")} className="w-full text-left rounded-lg border border-slate-700 p-2 hover:bg-slate-800">Add Body Text</button>
            </div>
          )}

          {activeTab === "brand" && (
            <div className="space-y-3">
              <div className="font-semibold text-sm">{brandKit?.company_name || "Brand Kit"}</div>
              <button type="button" onClick={() => addText(brandKit?.company_name || "Brand Name", 36, "bold")} className="w-full rounded border border-slate-700 p-2 hover:bg-slate-800 text-left">
                + Insert Company Name
              </button>
              <button type="button" onClick={() => addText(brandKit?.website || "www.yourbrand.com", 22, "normal")} className="w-full rounded border border-slate-700 p-2 hover:bg-slate-800 text-left">
                + Insert Website
              </button>
              <button
                type="button"
                onClick={() => {
                  const info = brandKit?.contact_info ? Object.values(brandKit.contact_info).filter(Boolean).join(" | ") : "+91 98765 43210";
                  addText(info || "+91 98765 43210", 20, "normal");
                }}
                className="w-full rounded border border-slate-700 p-2 hover:bg-slate-800 text-left"
              >
                + Insert Contact Info
              </button>
              <div className="text-slate-400 pt-1">Brand Colors (click to set BG)</div>
              <div className="flex gap-2 flex-wrap">
                {(brandKit?.brand_colors || ["#0F172A", "#6366F1", "#F59E0B"]).map((col) => (
                  <button
                    key={col}
                    type="button"
                    onClick={() => setCanvasBackground(col)}
                    className="h-8 w-8 rounded-full border border-slate-600"
                    style={{ backgroundColor: col }}
                  />
                ))}
              </div>
            </div>
          )}

          {activeTab === "uploads" && (
            <div className="space-y-3">
              <label className="block w-full text-center rounded-lg border border-dashed border-slate-600 p-3 cursor-pointer hover:bg-slate-800">
                {uploadMutation.isPending ? "Uploading..." : "Upload Logo / Product Image"}
                <input type="file" accept="image/*" onChange={handleFileUpload} className="hidden" />
              </label>
              {uploadMutation.isError && (
                <p className="text-rose-400 text-[11px]">
                  {uploadMutation.error instanceof Error ? uploadMutation.error.message : "Upload failed"}
                </p>
              )}
              <div className="grid grid-cols-2 gap-2">
                {brandAssets.map((a) => (
                  <button
                    key={a.id}
                    type="button"
                    onClick={() => addImageFromUrl(a.data_url)}
                    className="rounded border border-slate-800 bg-slate-950 p-1 hover:border-indigo-500"
                  >
                    <img src={a.data_url} alt={a.name} className="h-20 w-full object-contain" />
                  </button>
                ))}
              </div>
            </div>
          )}

          {activeTab === "backgrounds" && (
            <div className="space-y-3">
              <input
                type="color"
                value={String(fabricRef.current?.backgroundColor || "#0F172A")}
                onChange={(e) => setCanvasBackground(e.target.value)}
                className="w-full h-10 rounded cursor-pointer bg-transparent"
              />
              <div className="grid grid-cols-4 gap-2">
                {BG_SWATCHES.map((col) => (
                  <button
                    key={col}
                    type="button"
                    onClick={() => setCanvasBackground(col)}
                    className="h-10 rounded border border-slate-700"
                    style={{ backgroundColor: col }}
                  />
                ))}
              </div>
            </div>
          )}

          {activeTab === "layers" && (
            <div className="space-y-1.5">
              {layerObjects.map((obj, idx) => (
                <div
                  key={idx}
                  onClick={() => {
                    fabricRef.current?.setActiveObject(obj);
                    fabricRef.current?.renderAll();
                    setSelectedObj(obj);
                  }}
                  className={`flex items-center justify-between px-2 py-1.5 rounded cursor-pointer ${
                    selectedObj === obj ? "bg-indigo-600/30 border border-indigo-500" : "bg-slate-950 border border-slate-800"
                  }`}
                >
                  <span className="truncate">{(obj as { name?: string }).name || obj.type}</span>
                  <span className="text-[10px] text-slate-400">{obj.lockMovementX ? "Locked" : ""}</span>
                </div>
              ))}
              {savedDesigns.length > 0 && (
                <div className="pt-4 border-t border-slate-800 space-y-1.5">
                  <div className="font-semibold text-slate-400">Saved Designs</div>
                  {savedDesigns.map((d) => (
                    <button
                      key={d.id}
                      type="button"
                      onClick={async () => {
                        setDesignId(d.id);
                        setDesignTitle(d.title);
                        setPages(d.pages);
                        setActivePageIdx(0);
                        if (d.pages[0]) {
                          await loadDocumentIntoCanvas(d.pages[0].document_json, d.pages[0].width, d.pages[0].height);
                        }
                      }}
                      className="w-full text-left px-2 py-1 rounded bg-slate-950 hover:bg-slate-800 truncate"
                    >
                      {d.title}
                    </button>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Central Canvas Viewport */}
        <div className="flex-1 min-w-0 bg-slate-950 overflow-auto flex flex-col items-center p-6">
          <div
            style={{
              width: currentPage.width * zoom,
              height: currentPage.height * zoom,
            }}
            className="relative shrink-0 my-auto shadow-2xl ring-1 ring-slate-800"
          >
            <div
              style={{
                width: currentPage.width,
                height: currentPage.height,
                transform: `scale(${zoom})`,
                transformOrigin: "top left",
              }}
            >
              <canvas ref={canvasElRef} />
            </div>
          </div>

          {adaptedVariants.length > 0 && (
            <div className="mt-6 w-full max-w-3xl rounded-xl border border-slate-800 bg-slate-900 p-4 space-y-2 text-xs">
              <div className="font-semibold text-sm">Platform-Adapted Variants</div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-2">
                {adaptedVariants.map((v) => (
                  <div key={v.id} className="rounded-lg border border-slate-800 bg-slate-950 p-2.5 space-y-1">
                    <div className="flex justify-between font-semibold text-indigo-400">
                      <span>{v.platform} ({v.width}×{v.height})</span>
                      {v.has_overflow_warning && <span className="text-amber-400">Overflow Check</span>}
                    </div>
                    <p className="text-slate-400">{v.caption}</p>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Properties Panel */}
        <div className="w-56 shrink-0 border-l border-slate-800 bg-slate-900/60 p-3 overflow-y-auto space-y-3 text-xs">
          <div className="font-semibold text-sm">Properties</div>
          {!selectedObj ? (
            <p className="text-slate-500">Select an object on the canvas to edit its properties.</p>
          ) : (
            <div className="space-y-3">
              <div className="flex gap-1 flex-wrap">
                <button type="button" onClick={handleDuplicateSelected} title="Duplicate" className="p-1.5 rounded border border-slate-700 hover:bg-slate-800"><Copy className="h-3.5 w-3.5" /></button>
                <button type="button" onClick={toggleLockSelected} title="Lock/Unlock" className="p-1.5 rounded border border-slate-700 hover:bg-slate-800">
                  {selectedObj.lockMovementX ? <Lock className="h-3.5 w-3.5 text-amber-400" /> : <Unlock className="h-3.5 w-3.5" />}
                </button>
                <button type="button" onClick={() => { fabricRef.current?.bringObjectForward(selectedObj); syncLayerList(); }} title="Bring Forward" className="p-1.5 rounded border border-slate-700 hover:bg-slate-800"><ArrowUp className="h-3.5 w-3.5" /></button>
                <button type="button" onClick={() => { fabricRef.current?.sendObjectBackwards(selectedObj); syncLayerList(); }} title="Send Backward" className="p-1.5 rounded border border-slate-700 hover:bg-slate-800"><ArrowDown className="h-3.5 w-3.5" /></button>
                <button type="button" onClick={() => { fabricRef.current?.remove(selectedObj); setSelectedObj(null); }} title="Delete" className="p-1.5 rounded border border-rose-800 text-rose-400 hover:bg-rose-950"><Trash2 className="h-3.5 w-3.5" /></button>
              </div>

              <div>
                <label className="text-slate-400">Fill Color</label>
                <input
                  type="color"
                  value={String(selectedObj.fill || "#FFFFFF")}
                  onChange={(e) => updateSelectedProp("fill", e.target.value)}
                  className="w-full h-8 rounded bg-transparent cursor-pointer"
                />
              </div>

              <div>
                <label className="text-slate-400">Opacity ({Math.round((selectedObj.opacity ?? 1) * 100)}%)</label>
                <input
                  type="range"
                  min={0.1}
                  max={1}
                  step={0.05}
                  value={selectedObj.opacity ?? 1}
                  onChange={(e) => updateSelectedProp("opacity", Number(e.target.value))}
                  className="w-full"
                />
              </div>

              <div>
                <label className="text-slate-400">Rotation ({Math.round(selectedObj.angle || 0)}°)</label>
                <input
                  type="range"
                  min={0}
                  max={360}
                  value={selectedObj.angle || 0}
                  onChange={(e) => updateSelectedProp("angle", Number(e.target.value))}
                  className="w-full"
                />
              </div>

              {isTextbox && (
                <>
                  <div>
                    <label className="text-slate-400">Font Family</label>
                    <select
                      value={(selectedObj as fabric.Textbox).fontFamily || "Inter"}
                      onChange={(e) => updateSelectedProp("fontFamily", e.target.value)}
                      className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1 mt-1"
                    >
                      <option value="Inter">Inter</option>
                      <option value="Georgia">Georgia</option>
                      <option value="Arial">Arial</option>
                      <option value="Verdana">Verdana</option>
                      <option value="Courier New">Courier New</option>
                    </select>
                  </div>
                  <div className="grid grid-cols-2 gap-2">
                    <div>
                      <label className="text-slate-400">Size</label>
                      <input
                        type="number"
                        min={10}
                        max={200}
                        value={(selectedObj as fabric.Textbox).fontSize || 24}
                        onChange={(e) => updateSelectedProp("fontSize", Number(e.target.value))}
                        className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1 mt-1"
                      />
                    </div>
                    <div>
                      <label className="text-slate-400">Weight</label>
                      <select
                        value={String((selectedObj as fabric.Textbox).fontWeight || "normal")}
                        onChange={(e) => updateSelectedProp("fontWeight", e.target.value)}
                        className="w-full rounded border border-slate-700 bg-slate-950 px-2 py-1 mt-1"
                      >
                        <option value="normal">Normal</option>
                        <option value="bold">Bold</option>
                      </select>
                    </div>
                  </div>
                  <div className="flex gap-1">
                    <button type="button" onClick={() => updateSelectedProp("textAlign", "left")} className="flex-1 p-1.5 rounded border border-slate-700 flex justify-center"><AlignLeft className="h-3.5 w-3.5" /></button>
                    <button type="button" onClick={() => updateSelectedProp("textAlign", "center")} className="flex-1 p-1.5 rounded border border-slate-700 flex justify-center"><AlignCenter className="h-3.5 w-3.5" /></button>
                    <button type="button" onClick={() => updateSelectedProp("textAlign", "right")} className="flex-1 p-1.5 rounded border border-slate-700 flex justify-center"><AlignRight className="h-3.5 w-3.5" /></button>
                  </div>
                </>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Bottom Multi-Page Bar */}
      <div className="h-11 px-4 border-t border-slate-800 bg-slate-900 flex items-center gap-2 text-xs overflow-x-auto">
        {pages.map((p, idx) => (
          <button
            key={idx}
            type="button"
            onClick={() => switchPage(idx)}
            className={`px-3 py-1 rounded-md border ${
              idx === activePageIdx
                ? "border-indigo-500 bg-indigo-600/20 text-indigo-300 font-medium"
                : "border-slate-700 text-slate-400 hover:bg-slate-800"
            }`}
          >
            {p.name}
          </button>
        ))}
        <button
          type="button"
          onClick={async () => {
            const updated = snapshotCurrentPage();
            const newPage: DesignPage = {
              page_order: updated.length,
              name: `Page ${updated.length + 1}`,
              width: currentPage.width,
              height: currentPage.height,
              background: "#0F172A",
              document_json: { version: "6.0.0", background: "#0F172A", objects: [] },
            };
            const next = [...updated, newPage];
            setPages(next);
            setActivePageIdx(next.length - 1);
            await loadDocumentIntoCanvas(newPage.document_json, newPage.width, newPage.height);
          }}
          className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-slate-700 hover:bg-slate-800"
        >
          <Plus className="h-3.5 w-3.5" /> Add Page
        </button>
        {pages.length > 1 && (
          <button
            type="button"
            onClick={async () => {
              const filtered = pages.filter((_, i) => i !== activePageIdx);
              const nextIdx = Math.max(0, activePageIdx - 1);
              setPages(filtered);
              setActivePageIdx(nextIdx);
              await loadDocumentIntoCanvas(
                filtered[nextIdx].document_json,
                filtered[nextIdx].width,
                filtered[nextIdx].height
              );
            }}
            className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md border border-rose-800/60 text-rose-400 hover:bg-rose-950/40"
          >
            <Trash2 className="h-3.5 w-3.5" /> Delete Page
          </button>
        )}
      </div>
    </div>
  );
}
