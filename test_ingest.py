import uuid
import sys
import traceback
from app.api.routers.edge_ingest import EdgeIngestPayload, ingest
from app.db.pg_client import get_connection

payload_data = {
    'storage_path': 'edge_storage/frames/test.jpg',
    'camera_id': 'edge-mock',
    'sector_id': None,
    'idempotency_key': str(uuid.uuid4()),
    'metadata': {'probe': True}
}
payload = EdgeIngestPayload(**payload_data)

try:
    print(f"Running ingest with payload: {payload_data}")
    result = ingest(payload)
    print(f"Ingest Result: {result}")
    
    event_id = result.get('event_id')
    
    if event_id:
        print(f"Deleting created rows for event_id: {event_id}")
        with get_connection() as conn:
            with conn.cursor() as cur:
                # Delete rows from job_queue, image_assets, monitoring_events
                cur.execute("DELETE FROM job_queue WHERE event_id = %s", (event_id,))
                cur.execute("DELETE FROM image_assets WHERE event_id = %s", (event_id,))
                cur.execute("DELETE FROM monitoring_events WHERE id = %s", (event_id,))
                conn.commit()
                print("Cleanup successful.")
    else:
        print("Could not retrieve event_id from result.")

except Exception as e:
    print(f"Exception Type: {type(e).__name__}")
    print(f"Exception Message: {e}")
    
    err_msg = str(e).lower()
    if 'row-level security' in err_msg or 'policy' in err_msg:
        print("Classification: RLS related")
    elif 'foreign key' in err_msg or 'violates' in err_msg:
        print("Classification: FK related")
    else:
        print("Classification: Other")
    
    traceback.print_exc()
