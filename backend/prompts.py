import json

_SCHEMA_EXAMPLE = {
    "brand_voice": {
        "tone": "energetic, optimistic, builder-focused",
        "emoji_usage": "light",
        "cta_style": "direct, action-oriented",
    },
    "visual_identity": {
        "colors": ["black", "gold"],
        "style": "bold typography, high contrast",
        "imagery": "abstract sports energy",
    },
    "language_rules": {
        "sentence_length": "short",
        "avoid": ["corporate jargon", "long paragraphs"],
        "must_include": ["Hack-Nation", "AI", "call to action"],
    },
}


def brand_inference_prompt(intent: str, url_text: str) -> str:
    return f"""You are a brand-aware social media strategist.

TASK: From the brand reference text and user intent, infer a brand profile JSON.

USER INTENT: {intent}

BRAND REFERENCE (website text snippet):
{url_text}

OUTPUT REQUIREMENTS:
- Output ONLY valid JSON. No markdown, no commentary.
- Top-level keys: brand_voice, visual_identity, language_rules
  - brand_voice: tone, emoji_usage, cta_style
  - visual_identity: colors (array), style, imagery
  - language_rules: sentence_length, avoid (array), must_include (array)
- Keep values concise.

Example shape (do NOT copy values):
{json.dumps(_SCHEMA_EXAMPLE, ensure_ascii=False)}
"""


def post_generation_prompt(intent: str, platform: str, event: str, brand_json: str, variant_id: int) -> str:
    return f"""You are a social media manager creating on-brand post variants.

TASK: Create ONE distinct post variant (#{variant_id}).

Context:
- Event: {event}
- Platform: {platform}
- Intent: {intent}

Brand constraints:
{brand_json}

Output ONLY valid JSON with keys:
- caption: string
- text_overlay: string (max 8 words, no emojis)
- image_prompt: string (abstract energy, no faces, no logos, space for centered overlay)

Platform norms:
- LinkedIn: 2-3 short paragraphs, professional but energetic, CTA at end.
- Instagram: shorter, punchier, line breaks ok, 3-8 hashtags, CTA.
"""


def critique_prompt(platform: str, event: str, brand_json: str, post_json: str) -> str:
    return f"""You are a strict social media QA reviewer.

Evaluate the post and suggest ONE concrete improvement.

Platform: {platform} | Event: {event}

Brand constraints:
{brand_json}

Post:
{post_json}

Return ONLY valid JSON with keys:
- brand_consistency: integer 1-5
- clarity: integer 1-5
- cta_strength: integer 1-5
- image_text_readability: integer 1-5
- postability: "yes" or "no"
- improvements: string (one specific improvement)
"""


def revise_prompt(event: str, platform: str, brand_json: str, post_json: str, critique_json: str, human_feedback: str | None) -> str:
    feedback_block = f"\nHuman feedback: {human_feedback}\n" if human_feedback else ""
    return f"""Revise this social media post to improve quality while staying on-brand.

Event: {event} | Platform: {platform}

Brand constraints:
{brand_json}

Current post:
{post_json}

Critique:
{critique_json}
{feedback_block}
Return ONLY valid JSON with keys:
- caption: string
- text_overlay: string (max 8 words, no emojis)
- image_prompt: string
"""


def judge_prompt(platform: str, event: str, brand_json: str, post_json: str) -> str:
    return f"""Score this social media post (0-100). Be harsh but fair.

Platform: {platform} | Event: {event}

Brand constraints:
{brand_json}

Post:
{post_json}

Rubric:
- brand_fit (35%): matches tone/CTA/language rules
- clarity (30%): instantly understandable
- cta_effectiveness (20%): strong, specific CTA
- visual_readability (15%): overlay short, image prompt leaves space

overall_score = weighted average of the above.

Return ONLY valid JSON with keys:
- overall_score: int 0-100
- brand_fit: int 0-100
- clarity: int 0-100
- cta_effectiveness: int 0-100
- visual_readability: int 0-100
- rationale: string (2-3 sentences)
"""
