from flask import Flask, request, jsonify
from flask_cors import CORS 
from models import *
import pytz

app = Flask(__name__)
CORS(
    app,
    origins=[
        "http://localhost:5173",               # local dev
        "https://fc-itw-melnard.web.app"      # production frontend
    ],
    supports_credentials=False               
)

# Timezone
@app.route('/timezone/<key>', methods=['GET', 'POST'])
def timezone_key(key):
    if request.method == 'GET':
        return jsonify({'timezone': get_timezone(key)})
    else:
        data = request.get_json() or {}
        tz_str = data.get('timezone')
        if not tz_str or tz_str not in pytz.all_timezones:
            return jsonify({'error': 'Invalid timezone'}), 400
        set_timezone(tz_str, key)
        return jsonify({'timezone': tz_str, 'key': key}), 201


@app.route('/timezones', methods=['GET'])
def timezones():
    # Return all timezone records stored in Datastore
    return jsonify({'timezones': get_all_timezones()})

# Workers
@app.route('/workers', methods=['GET', 'POST'])
def workers():
    if request.method == 'GET':
        return jsonify(get_workers())
    else:
        data = request.get_json() or {}
        name = data.get('name')
        if not name:
            return jsonify({'error': 'Missing name'}), 400
        worker = create_worker(name)
        return jsonify(worker), 201

@app.route('/workers/<int:worker_id>', methods=['GET', 'PUT', 'DELETE'])
def worker_detail(worker_id):
    if request.method == 'GET':
        w = get_worker(worker_id)
        if not w:
            return jsonify({'error': 'Not found'}), 404
        return jsonify(w)
    elif request.method == 'PUT':
        data = request.get_json() or {}
        name = data.get('name')
        if not name:
            return jsonify({'error': 'Missing name'}), 400
        updated = update_worker(worker_id, name)
        if not updated:
            return jsonify({'error': 'Not found'}), 404
        return jsonify(updated)
    else:
        delete_worker(worker_id)
        return '', 204

# Shifts
@app.route('/shifts', methods=['GET', 'POST'])
def shifts():
    if request.method == 'GET':
        return jsonify(get_shifts())
    else:
        data = request.get_json() or {}
        tz_str = data.get('tz_str')
        if not tz_str or tz_str not in pytz.all_timezones:
            return jsonify({'error': 'Invalid or missing tz_str'}), 400
        try:
            shift = create_shift(
                worker_id=data['worker_id'],
                start_dt=data['start'],
                end_dt=data['end'],
                tz_str=tz_str
            )
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        return jsonify(shift), 201

@app.route('/shifts/<int:shift_id>', methods=['GET', 'PUT', 'DELETE'])
def shift_detail(shift_id):
    if request.method == 'GET':
        s = get_shift(shift_id)
        if not s:
            return jsonify({'error': 'Not found'}), 404
        return jsonify(s)
    elif request.method == 'PUT':
        data = request.get_json() or {}
        tz_str = data.get('tz_str')
        if not tz_str or tz_str not in pytz.all_timezones:
            return jsonify({'error': 'Invalid or missing tz_str'}), 400
        try:
            shift = update_shift(shift_id, data['start'], data['end'], tz_str)
        except ValueError as e:
            return jsonify({'error': str(e)}), 400
        if not shift:
            return jsonify({'error': 'Not found'}), 404
        return jsonify(shift)
    else:
        delete_shift(shift_id)
        return '', 204

if __name__ == '__main__':
    app.run(debug=True)
