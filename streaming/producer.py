import os
import json
import time
import uuid
import random
from datetime import datetime, timezone
import pandas as pd
from dotenv import load_dotenv
from azure.eventhub import EventHubProducerClient, EventData

# Load environment variables from .env file
load_dotenv()

CONNECTION_STR = os.getenv("EVENTHUB_CONNECTION_STR", "DRY_RUN")
EVENTHUB_NAME = os.getenv("EVENTHUB_NAME", "olist-orders-stream")
EVENTS_PER_SECOND = float(os.getenv("EVENTS_PER_SECOND", 5))
INJECT_BAD_EVENTS = os.getenv("INJECT_BAD_EVENTS", "False").lower() == "true"


def prepare_chronological_events(orders_path, items_path, sample_orders=50):
    print("Reading and preparing dataset files...")
    df_orders = pd.read_csv(orders_path)
    df_items = pd.read_csv(items_path)

    # Limit sample size for quick testing (set sample_orders=None for full dataset replay)
    if sample_orders:
        df_orders = df_orders.head(sample_orders)

    # Group order items by order_id to include with ORDER_PURCHASED events
    items_grouped = (
        df_items[df_items["order_id"].isin(df_orders["order_id"])]
        .groupby("order_id")
        .apply(
            lambda x: x[["order_item_id", "product_id", "seller_id", "price", "freight_value"]].to_dict(orient="records"),
            include_groups=False,
        )
        .to_dict()
    )

    events = []

    # Order lifecycle milestones in chronological sequence (preventing future data leakage)
    milestones = [
        ("order_purchase_timestamp", "ORDER_PURCHASED"),
        ("order_approved_at", "ORDER_APPROVED"),
        ("order_delivered_carrier_date", "ORDER_SHIPPED"),
        ("order_delivered_customer_date", "ORDER_DELIVERED"),
    ]

    for _, row in df_orders.iterrows():
        order_id = row["order_id"]
        for col_name, event_type in milestones:
            event_time = row[col_name]
            if pd.notna(event_time) and str(event_time).strip() != "":
                payload = {
                    "event_id": str(uuid.uuid4()),
                    "order_id": order_id,
                    "customer_id": row["customer_id"],
                    "event_type": event_type,
                    "original_event_time": str(event_time),
                    "schema_version": "1.0",
                }
                # Attach item details and estimated delivery only at purchase time
                if event_type == "ORDER_PURCHASED":
                    payload["items"] = items_grouped.get(order_id, [])
                    payload["estimated_delivery_date"] = str(row["order_estimated_delivery_date"])

                events.append(payload)

    # Sort all events chronologically by original timestamp
    events.sort(key=lambda x: x["original_event_time"])
    print(f"Prepared {len(events)} chronological events ready for streaming.")
    return events


def inject_bad_event():
    """Generate synthetic malformed or late-arriving events for Silver Quarantine testing."""
    bad_types = [
        {
            "event_id": str(uuid.uuid4()),
            "order_id": None,
            "event_type": "ORDER_PURCHASED",
            "price": -50,
            "schema_version": "1.0",
        },
        {
            "event_id": str(uuid.uuid4()),
            "order_id": "bad_order_999",
            "event_type": "ORDER_DELIVERED",
            "original_event_time": "1990-01-01 00:00:00",
            "schema_version": "1.0",
        },
    ]
    return random.choice(bad_types)


def run_producer():
    orders_file = os.path.join("Data", "olist_orders_dataset.csv")
    items_file = os.path.join("Data", "olist_order_items_dataset.csv")

    events = prepare_chronological_events(orders_file, items_file, sample_orders=None)

    is_dry_run = CONNECTION_STR == "DRY_RUN" or not CONNECTION_STR.startswith("Endpoint=")
    producer = None

    if not is_dry_run:
        producer = EventHubProducerClient.from_connection_string(
            conn_str=CONNECTION_STR, eventhub_name=EVENTHUB_NAME
        )
        print(f"Connected to Azure Event Hub: {EVENTHUB_NAME}")
    else:
        print("Running in local DRY RUN mode — printing events to console:")

    sleep_interval = 1.0 / EVENTS_PER_SECOND if EVENTS_PER_SECOND > 0 else 0

    try:
        for i, event in enumerate(events, start=1):
            # Inject a synthetic bad event every 10 records if enabled
            if INJECT_BAD_EVENTS and i % 10 == 0:
                bad_ev = inject_bad_event()
                bad_ev["replay_time"] = datetime.now(timezone.utc).isoformat()
                send_single_event(producer, bad_ev, is_dry_run, is_bad=True)

            # Stamp actual replay time right before transmission
            event["replay_time"] = datetime.now(timezone.utc).isoformat()
            send_single_event(producer, event, is_dry_run)

            time.sleep(sleep_interval)

    except KeyboardInterrupt:
        print("\nStream stopped manually by user.")
    finally:
        if producer:
            producer.close()
        print("Streaming finished.")


def send_single_event(producer, payload, is_dry_run, is_bad=False):
    json_str = json.dumps(payload)
    tag = "[BAD EVENT]" if is_bad else "[SENT]"
    if is_dry_run:
        print(f"{tag} {json_str}")
    else:
        batch = producer.create_batch()
        batch.add(EventData(json_str))
        producer.send_batch(batch)
        print(f"{tag} order_id={payload.get('order_id')} | type={payload.get('event_type')}")


if __name__ == "__main__":
    run_producer()