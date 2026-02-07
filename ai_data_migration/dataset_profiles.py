# ai_data_migration/dataset_profiles.py

DATASET_PROFILES = {
    # Your current dataset (example: adjust to your actual table names)
    "enterprise_v1": {
    "source": {
        # --- Source tables ---
        "customers_table": "cust_master",
        "orders_table": "orders_hdr",
        "items_table": "order_lines",

        # --- Source keys ---
        "customer_pk": "cust_id",
        "order_pk": "order_id",
        "order_fk_to_customer": "cust_id",
        "item_fk_to_order": "order_id",

        # --- Customer columns ---
        "customer_name_col": "full_name",
        "customer_dob_col": "dob_txt",
        "customer_email_col": "email_addr",
        "customer_phone_col": "phone_raw",
        "customer_addr_col": "addr_line",
        "customer_city_col": "city",
        "customer_state_col": "state",
        "customer_zip_col": "zip_txt",

        # --- Order columns ---
        "order_ts_col": "order_ts",
        "order_total_col": "total_amt_txt",
        "order_status_col": "status_txt",

        # --- Order item columns ---
        "item_sku_col": "sku_code",
        "item_qty_col": "qty_txt",
        "item_price_col": "unit_price_txt",
    },
    "target": {
        # --- Target tables ---
        "customers_table": "customers",
        "addresses_table": "addresses",
        "orders_table": "orders",
        "items_table": "order_items",

        # --- Target keys ---
        "customer_pk": "customer_uuid",
        "order_pk": "order_uuid",
        "order_fk_to_customer": "customer_uuid",
        "item_fk_to_order": "order_uuid",
    }
},


    # New dataset generator v2 (customer_profile/sales_orders/sales_order_items)
    "enterprise_v2": {
    "source": {
        "customers_table": "customer_profile",
        "orders_table": "sales_orders",
        "items_table": "sales_order_items",

        "customer_pk": "customer_id",
        "order_pk": "sales_order_id",
        "order_fk_to_customer": "customer_id",
        "item_fk_to_order": "sales_order_id",

        "customer_name_col": "name_full",
        "customer_dob_col": "dob",
        "customer_email_col": "email",
        "customer_phone_col": "phone",
        "customer_addr_col": "addr1",
        "customer_city_col": "city",
        "customer_state_col": "state",
        "customer_zip_col": "postal",

        "order_ts_col": "order_time",
        "order_total_col": "amount_text",
        "order_status_col": "order_status",

        "item_sku_col": "sku",
        "item_qty_col": "qty",
        "item_price_col": "unit_price",
    },
    "target": {
        "customers_table": "customers",
        "addresses_table": "addresses",
        "orders_table": "orders",
        "items_table": "order_items",

        "customer_pk": "customer_uuid",
        "order_pk": "order_uuid",
        "order_fk_to_customer": "customer_uuid",
        "item_fk_to_order": "order_uuid",
    }
    },

}
