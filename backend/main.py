from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.schemas import GenerateRequest, RefineRequest, PostVariant
from backend.scraper import fetch_url_text
from backend.providers.factory import get_provider
from backend.agents import (
    infer_brand, generate_variants, improve_variants_parallel,
    attach_background_image, critique_post, revise_post,
    score_variants, judge_post,
)

app = FastAPI(title="AI Social Media Agent")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_credentials=True, allow_methods=["*"], allow_headers=["*"])


@app.get("/health")
def health():
    return {"ok": True}


@app.post("/generate")
def generate(req: GenerateRequest):
    provider = get_provider(api_key=req.api_key)
    url_text = fetch_url_text(req.url)
    brand = infer_brand(req.intent, url_text, provider)

    variants = generate_variants(req.intent, req.platform, req.event, brand, provider, n_variants=3)
    improved = improve_variants_parallel(req.event, req.platform, brand, variants, provider, n_iters=2)
    scored = score_variants(req.event, req.platform, brand, improved, provider)
    scored.sort(key=lambda x: (x.judge.overall_score if x.judge else 0), reverse=True)

    return {
        "brand_profile": brand.model_dump(),
        "variants": [v.model_dump() for v in scored],
    }


@app.post("/refine")
def refine(req: RefineRequest):
    provider = get_provider(api_key=req.api_key)
    post_obj = req.selected_post

    event = post_obj.get("event", "")
    platform = post_obj.get("platform", "LinkedIn")
    url_text = post_obj.get("url_text", "")
    intent = post_obj.get("intent", "")

    brand = infer_brand(intent, url_text, provider)

    v = PostVariant(
        platform=platform,
        caption=post_obj["caption"],
        text_overlay=post_obj["text_overlay"],
        image_prompt=post_obj["image_prompt"],
        background_image_b64=post_obj.get("background_image_b64"),
        critiques=[],
    )

    c = critique_post(platform, event, brand, v, provider)
    v.critiques.append(c)
    v = revise_post(event, platform, brand, v, c, provider, human_feedback=req.feedback)
    v = attach_background_image(v, provider)
    v.judge = judge_post(platform, event, brand, v, provider)

    out = v.model_dump()
    out["event"] = event
    return {"brand_profile": brand.model_dump(), "variant": out}
