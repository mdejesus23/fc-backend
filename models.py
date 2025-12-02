from google.cloud import datastore
import os
from dotenv import load_dotenv

load_dotenv()

# Automatically uses gcloud CLI authentication (Application Default Credentials)
project_id = os.getenv('GCP_PROJECT_ID', 'fc-itw-melnard')
client = datastore.Client(project=project_id)

# Timezone Setting
def get_timezone(key):
    """Retrieve the timezone string for a given key, or 'UTC' if not set."""
    entity_key = client.key('Timezone', str(key))
    entity = client.get(entity_key)
    return entity['value'] if entity else 'UTC'

def set_timezone(tz_str, key):
    """Store a timezone string under a given key."""
    entity_key = client.key('Timezone', str(key))
    entity = datastore.Entity(entity_key)
    entity.update({'value': tz_str})
    client.put(entity)
    return tz_str


def get_all_timezones():
    """Return all stored timezone entries as a list of {key, timezone} dicts."""
    query = client.query(kind='Timezone')
    results = []
    for e in query.fetch():
        # key can be a name (string) or numeric id
        k = getattr(e.key, 'name', None) or getattr(e.key, 'id', None)
        results.append({'key': k, 'timezone': e.get('value')})
    return results

# Worker CRUD
def create_worker(name):
    key = client.key('Worker')
    worker = datastore.Entity(key)
    worker.update({'name': name})
    client.put(worker)
    w = dict(worker)
    w['id'] = worker.key.id
    return w


def get_workers():
    query = client.query(kind='Worker')
    workers = []
    for w in query.fetch():
        worker_dict = dict(w)
        worker_dict['id'] = w.key.id  # add the Datastore ID
        workers.append(worker_dict)
    return workers


def get_worker(worker_id):
    key = client.key('Worker', int(worker_id))
    worker = client.get(key)
    if not worker:
        return None
    w = dict(worker)
    w['id'] = worker.key.id
    return w


def update_worker(worker_id, name):
    # fetch entity and update
    key = client.key('Worker', int(worker_id))
    worker = client.get(key)
    if worker:
        worker['name'] = name
        client.put(worker)
        w = dict(worker)
        w['id'] = worker.key.id
        return w
    return None

def delete_worker(worker_id):
    key = client.key('Worker', int(worker_id))
    client.delete(key)

# Shift CRUD
from datetime import datetime
import pytz

def create_shift(worker_id, start_dt, end_dt, tz_str):
    # convert ISO datetime string to aware datetime in timezone
    tz = pytz.timezone(tz_str)
    start = tz.localize(datetime.fromisoformat(start_dt))
    end = tz.localize(datetime.fromisoformat(end_dt))

    if (end - start).total_seconds() / 3600 > 12:
        raise ValueError("Shift cannot exceed 12 hours.")

    # Check overlapping for the same worker
    query = client.query(kind='Shift')
    query.add_filter('worker_id', '=', int(worker_id))
    shifts = list(query.fetch())
    for s in shifts:
        s_start = datetime.fromisoformat(s['start'])
        s_end = datetime.fromisoformat(s['end'])
        # Convert to naive datetimes for comparison if needed
        if s_start.tzinfo is not None and start.tzinfo is None:
            s_start = s_start.replace(tzinfo=None)
        if s_end.tzinfo is not None and end.tzinfo is None:
            s_end = s_end.replace(tzinfo=None)
        if not (end <= s_start or start >= s_end):
            raise ValueError("Shift overlaps with existing shift.")

    key = client.key('Shift')
    shift = datastore.Entity(key)
    shift.update({
        'worker_id': int(worker_id),
        'start': start.isoformat(),
        'end': end.isoformat(),
        'duration_hours': (end - start).total_seconds() / 3600
    })
    client.put(shift)
    s = dict(shift)
    s['id'] = shift.key.id
    return s

def get_shifts():
    query = client.query(kind='Shift')
    shifts = []
    for w in query.fetch():
        shift_dict = dict(w)
        shift_dict['id'] = w.key.id  # add the Datastore ID
        shifts.append(shift_dict)
    return shifts

def get_shift(shift_id):
    key = client.key('Shift', int(shift_id))
    shift = client.get(key)
    if not shift:
        return None
    shift_dict = dict(shift)
    shift_dict['id'] = shift.key.id
    return shift_dict

def update_shift(shift_id, start_dt, end_dt, tz_str):
    # Fetch the actual Datastore entity (not the dict returned by get_shift)
    key = client.key('Shift', int(shift_id))
    shift = client.get(key)
    if not shift:
        return None

    tz = pytz.timezone(tz_str)
    start = tz.localize(datetime.fromisoformat(start_dt))
    end = tz.localize(datetime.fromisoformat(end_dt))

    # Validate duration
    if (end - start).total_seconds() / 3600 > 12:
        raise ValueError("Shift cannot exceed 12 hours.")

    # Check overlapping (exclude the shift being updated)
    query = client.query(kind='Shift')
    query.add_filter('worker_id', '=', int(shift['worker_id']))
    shifts = list(query.fetch())
    for s in shifts:
        # s is an Entity; skip the current shift id
        if getattr(s.key, 'id', None) == int(shift_id):
            continue
        s_start = datetime.fromisoformat(s['start'])
        s_end = datetime.fromisoformat(s['end'])
        # Convert to naive datetimes for comparison if needed
        if s_start.tzinfo is not None and start.tzinfo is None:
            s_start = s_start.replace(tzinfo=None)
        if s_end.tzinfo is not None and end.tzinfo is None:
            s_end = s_end.replace(tzinfo=None)
        if not (end <= s_start or start >= s_end):
            raise ValueError("Shift overlaps with existing shift.")

    # Update entity and persist
    shift.update({
        'start': start.isoformat(),
        'end': end.isoformat(),
        'duration_hours': (end - start).total_seconds() / 3600
    })
    client.put(shift)

    # Return a plain dict including the Datastore id
    shift_dict = dict(shift)
    shift_dict['id'] = shift.key.id
    return shift_dict

def delete_shift(shift_id):
    key = client.key('Shift', int(shift_id))
    client.delete(key)
