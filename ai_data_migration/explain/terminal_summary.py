def print_terminal_summary(
    source_db,
    target_db,
    source_table,
    target_table,
    total_source_fields,
    mapped_fields,
    rule_based_fields,
    unmapped_fields,
    confidence_threshold,
    source_rows,
    migrated_rows,
    failed_rows,
    validation_result,
    used_llm,
    failed_log_path,
    mapping_report_path
):
    print("\n" + "=" * 48)
    print("            MIGRATION SUMMARY")
    print("=" * 48)

    print(f"\nSource Database      : {source_db}")
    print(f"Target Database      : {target_db}")

    print(f"\nTables Migrated      : {source_table} → {target_table}")

    print("\nAI Mapping Summary")
    print(f"- Total source fields         : {total_source_fields}")
    print(f"- Fields mapped automatically : {mapped_fields}")
    print(f"- Fields mapped by rules      : {rule_based_fields}")
    print(f"- Unmapped fields             : {unmapped_fields}")
    print(f"- Confidence threshold used   : {confidence_threshold}")

    print("\nData Migration Summary")
    print(f"- Source rows read            : {source_rows}")
    print(f"- Rows successfully migrated : {migrated_rows}")
    print(f"- Rows failed                 : {failed_rows}")

    print("\nValidation Summary")
    print(f"- Row count check             : {validation_result['status']}")
    print(f"- Source rows                 : {validation_result['source_rows']}")
    print(f"- Target rows                 : {validation_result['target_rows']}")

    print("\nExplainability")
    if used_llm:
        print("- Mapping decisions explained using local LLM (Ollama)")
    else:
        print("- Mapping decisions explained using embedding similarity")

    print(f"- Failed records logged to    : {failed_log_path}")
    print(f"- Mapping report saved to     : {mapping_report_path}")

    status = "SUCCESS" if validation_result["status"] == "PASS" else "ATTENTION REQUIRED"
    icon = "✅" if status == "SUCCESS" else "⚠️"

    print(f"\nMigration Status: {icon} {status}")
    print("\n" + "=" * 48)
