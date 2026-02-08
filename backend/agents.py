import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Optional
from backend.schemas import BrandProfile, PostVariant, Critique, JudgeResult
from backend.prompts import (
    brand_inference_prompt,
    post_generation_prompt,
    critique_prompt,
    revise_prompt,
    judge_prompt,
)
from backend.providers.base import AIProvider


def infer_brand(intent: str, url_text: str, provider: AIProvider) -> BrandProfile:
    data = provider.generate_json(brand_inference_prompt(intent, url_text))
    return BrandProfile(**data)


def _generate_single_variant(intent, platform, event, brand_json, variant_id, provider):
    data = provider.generate_json(
        post_generation_prompt(intent, platform, event, brand_json, variant_id)
    )
    return PostVariant(
        platform=platform,
        caption=data["caption"].strip(),
        text_overlay=data["text_overlay"].strip(),
        image_prompt=data["image_prompt"].strip(),
    )


def generate_variants(intent, platform, event, brand, provider, n_variants=3):
    """Generate n variants in parallel."""
    brand_json = brand.model_dump_json(indent=2)
    with ThreadPoolExecutor(max_workers=n_variants) as pool:
        futures = {
            pool.submit(_generate_single_variant, intent, platform, event, brand_json, k, provider): k
            for k in range(1, n_variants + 1)
        }
        results = {}
        for fut in as_completed(futures):
            results[futures[fut]] = fut.result()
    return [results[k] for k in range(1, n_variants + 1)]


def _post_to_json(post: PostVariant) -> str:
    return json.dumps(
        {"caption": post.caption, "text_overlay": post.text_overlay, "image_prompt": post.image_prompt},
        ensure_ascii=False, indent=2,
    )


def critique_post(platform, event, brand, post, provider):
    data = provider.generate_json(
        critique_prompt(platform, event, brand.model_dump_json(indent=2), _post_to_json(post))
    )
    return Critique(**data)


def judge_post(platform, event, brand, post, provider):
    data = provider.generate_json(
        judge_prompt(platform, event, brand.model_dump_json(indent=2), _post_to_json(post))
    )
    return JudgeResult(**data)


def revise_post(event, platform, brand, post, critique, provider, human_feedback=None):
    data = provider.generate_json(
        revise_prompt(event, platform, brand.model_dump_json(indent=2), _post_to_json(post),
                      critique.model_dump_json(indent=2), human_feedback)
    )
    post.caption = data["caption"].strip()
    post.text_overlay = data["text_overlay"].strip()
    post.image_prompt = data["image_prompt"].strip()
    return post


def attach_background_image(post: PostVariant, provider: AIProvider) -> PostVariant:
    post.background_image_b64 = provider.generate_image_b64(post.image_prompt)
    return post


def agentic_self_feedback_loop(event, platform, brand, post, provider, n_iters=2):
    """Critique → revise loop (sequential per variant)."""
    for _ in range(n_iters):
        c = critique_post(platform, event, brand, post, provider)
        post.critiques.append(c)
        post = revise_post(event, platform, brand, post, c, provider)
    return post


def _improve_single_variant(event, platform, brand, variant, provider, n_iters):
    v = agentic_self_feedback_loop(event, platform, brand, variant, provider, n_iters)
    return attach_background_image(v, provider)


def improve_variants_parallel(event, platform, brand, variants, provider, n_iters=2):
    """Run feedback loops + image gen for all variants in parallel."""
    with ThreadPoolExecutor(max_workers=len(variants)) as pool:
        futures = {
            pool.submit(_improve_single_variant, event, platform, brand, v, provider, n_iters): i
            for i, v in enumerate(variants)
        }
        results = {}
        for fut in as_completed(futures):
            results[futures[fut]] = fut.result()
    return [results[i] for i in range(len(variants))]


def score_variants(event, platform, brand, variants, provider):
    """Score all variants in parallel."""
    with ThreadPoolExecutor(max_workers=len(variants)) as pool:
        futures = {
            pool.submit(judge_post, platform, event, brand, v, provider): i
            for i, v in enumerate(variants)
        }
        for fut in as_completed(futures):
            variants[futures[fut]].judge = fut.result()
    return variants
