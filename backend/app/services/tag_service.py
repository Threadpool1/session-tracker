"""标签自动生成 Service"""
from app.models.session import Session as SessionModel


def generate_tags(session: SessionModel, turns: list) -> list[str]:
    tags = []
    model = session.model or ""

    if "opus" in model.lower():
        tags.append("model:opus")
    elif "sonnet" in model.lower():
        tags.append("model:sonnet")
    elif "haiku" in model.lower():
        tags.append("model:haiku")

    tags.append(f"source:{session.source or 'startup'}")
    tags.append(f"type:{session.session_type or 'other'}")

    has_thinking = any(t.thinking_enabled for t in turns) if turns else False
    tags.append(f"thinking:{'on' if has_thinking else 'off'}")

    tags.append(f"cache:{'hit' if (session.cache_read_tokens or 0) > 0 else 'miss'}")

    tags.append(f"interrupt:{'yes' if (session.interrupt_count or 0) > 0 else 'no'}")

    tc = session.turn_count or 0
    scale = "S" if tc <= 3 else ("M" if tc <= 10 else "L")
    tags.append(f"scale:{scale}")

    cost = session.estimated_cost_usd or 0
    level = "low" if cost < 0.5 else ("mid" if cost <= 3 else "high")
    tags.append(f"cost:{level}")

    return tags
