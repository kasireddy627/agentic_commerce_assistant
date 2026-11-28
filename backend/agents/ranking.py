from typing import Any, Dict, List
from backend.schemas.agent import ExtractedIntent, RecommendationCard


def rank_top_products(
    candidates: List[Dict[str, Any]],
    intent: ExtractedIntent,
    top_k: int = 3,
) -> List[RecommendationCard]:
    if not candidates:
        return []

    max_reviews = max((c.get("review_count", 0) for c in candidates), default=1) or 1
    max_stock = max((c.get("available_quantity", 0) for c in candidates), default=1) or 1
    budget = intent.max_price or max(c["price"] for c in candidates)

    scored: List[RecommendationCard] = []

    for item in candidates:
        # 1. Spec match (40 pts)
        if intent.specs:
            matched_specs = sum(
                1 for k, v in intent.specs.items() if item.get("specs", {}).get(k) == v
            )
            spec_score = 40.0 * (matched_specs / len(intent.specs))
        else:
            spec_score = 40.0

        # 2. Price fit (25 pts) - better score when comfortably within budget
        price = float(item["price"])
        if budget > 0 and price <= budget:
            price_score = 25.0 * (1.0 - 0.3 * (price / budget))
        else:
            price_score = 10.0

        # 3. Rating (15 pts)
        rating = float(item.get("rating", 0.0))
        rating_score = 15.0 * min(rating / 5.0, 1.0)

        # 4. Reviews volume (10 pts)
        review_count = int(item.get("review_count", 0))
        reviews_score = 10.0 * (review_count / max_reviews)

        # 5. Stock availability (10 pts)
        stock = int(item.get("available_quantity", 0))
        stock_score = 10.0 * (stock / max_stock)

        total_score = round(spec_score + price_score + rating_score + reviews_score + stock_score, 2)
        breakdown = {
            "spec_match_40": round(spec_score, 2),
            "price_fit_25": round(price_score, 2),
            "rating_15": round(rating_score, 2),
            "reviews_10": round(reviews_score, 2),
            "stock_10": round(stock_score, 2),
        }

        explanation = (
            f"{item['name']} ({item['currency']} {int(price):,}) scored {total_score}/100: "
            f"rated {rating}/5 across {review_count} reviews, with {stock} unit(s) in stock. "
            f"{item.get('review_summary', '')}"
        ).strip()

        scored.append(
            RecommendationCard(
                product_id=item["product_id"],
                name=item["name"],
                category=item["category"],
                brand=item["brand"],
                price=price,
                currency=item["currency"],
                description=item["description"],
                specs=item["specs"],
                rating=rating,
                review_count=review_count,
                review_summary=item.get("review_summary", ""),
                available_quantity=stock,
                score=total_score,
                score_breakdown=breakdown,
                explanation=explanation,
            )
        )

    scored.sort(key=lambda x: x.score, reverse=True)
    return scored[:top_k]