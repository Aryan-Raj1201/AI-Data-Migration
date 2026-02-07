def generate_executive_summary(run_id, counts, validation, risks, failures):
    lines = []
    lines.append(f"Migration Run: {run_id}\n")

    lines.append("Summary:")
    lines.append(f"- Customers migrated: {counts['customers']}")
    lines.append(f"- Orders migrated: {counts['orders']}")
    lines.append(f"- Items migrated: {counts['items']}")
    lines.append(f"- Records quarantined: {failures}\n")

    lines.append("Data Quality:")
    lines.append(f"- Validation status: {validation['status']}")
    if validation.get("fk_orphans"):
        lines.append("- Referential integrity issues detected:")
        for k, v in validation["fk_orphans"].items():
            lines.append(f"  • {k}: {v} orphan records")
    else:
        lines.append("- No referential integrity issues detected")

    if risks:
        lines.append("\nKey Risks:")
        for r in risks[:5]:
            lines.append(f"- {r}")
    else:
        lines.append("\nNo high-risk mappings detected")

    lines.append("\nRecommendation:")
    lines.append("- Review quarantined records")
    lines.append("- Address unmapped fields with business input")
    lines.append("- Re-run migration after fixes")

    return "\n".join(lines)
