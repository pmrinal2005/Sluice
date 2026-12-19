def plan_budget(
    class_id: str, remaining_ms: int, cap_lpe: float, schema_min: int
) -> int:
    return max(
        0,
        min(
            schema_min,
            remaining_ms // 10,
            int(cap_lpe / {"T1": 0.05, "T2": 0.2, "T3": 2}[class_id]),
        ),
    )
