def public_found_item(row) -> dict:
    from .taxonomy import display_category

    return {
        "id": row["id"],
        "category": display_category(row["category"]),
        "category_id": row["category"],
        "public_description": row["public_description"],
        "found_location": row["found_location"],
        "found_time": row["found_time"],
        "custody_status": row["custody_status"],
        "risk_level": row["risk_level"],
        "created_at": row["created_at"],
    }


def safe_error() -> dict:
    return {"detail": "We couldn't verify this right now. No match or status change was created. Please try again or contact Campus Security."}
