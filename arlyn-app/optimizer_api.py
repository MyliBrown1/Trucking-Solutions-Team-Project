
"""Local development API for Myli's single- and multi-truck optimizers."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import math
from urllib.parse import urlsplit

from optimizer_core import optimize
from multi_truck_optimizer import optimize_trucks

HOST, PORT = '127.0.0.1', 8765

ALLOWED_ORIGINS = (
    {f'http://localhost:{p}' for p in (5173, 5174, 5175)}
    | {f'http://127.0.0.1:{p}' for p in (5173, 5174, 5175)}
)


def finite_number(value, label):
    if isinstance(value, bool):
        raise ValueError(f'{label} must be a finite number')
    try:
        number = float(value)
    except (TypeError, ValueError, OverflowError):
        raise ValueError(f'{label} must be a finite number') from None
    if not math.isfinite(number):
        raise ValueError(f'{label} must be a finite number')
    return number
class Handler(BaseHTTPRequestHandler):
    def _cors(self):
        origin = self.headers.get('Origin', '')
        if origin in ALLOWED_ORIGINS:
            self.send_header('Access-Control-Allow-Origin', origin)
            self.send_header('Vary', 'Origin')
            self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
            self.send_header('Access-Control-Allow-Headers', 'Content-Type')

    def _send(self, status, payload):
        body = json.dumps(payload, allow_nan=False).encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self._cors()
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        if urlsplit(self.path).path not in ('/api/optimize', '/api/optimize-multi'):
            self._send(404, {'error': 'Not found'})
            return
        self.send_response(204)
        self._cors()
        self.end_headers()

    def do_GET(self):
        if urlsplit(self.path).path == '/api/health':
            self._send(200, {
                'status': 'ok',
                'engine': 'Myli single- and multi-truck optimization',
            })
        else:
            self._send(404, {'error': 'Not found'})

    def do_POST(self):
        route = urlsplit(self.path).path
        if route not in ('/api/optimize', '/api/optimize-multi'):
            self._send(404, {'error': 'Not found'})
            return

        origin = self.headers.get('Origin', '')
        if origin and origin not in ALLOWED_ORIGINS:
            self._send(403, {'error': 'Unapproved local website origin'})
            return

        try:
            size = int(self.headers.get('Content-Length', '0'))
            if size < 2 or size > 2_000_000:
                self._send(413, {'error': 'Invalid input size'})
                return

            payload = json.loads(self.rfile.read(size))
            if not isinstance(payload, dict):
                raise ValueError('Expected a JSON object')

            materials = payload.get('materials')
            if not isinstance(materials, list):
                raise ValueError('Expected a materials array')
            if not 1 <= len(materials) <= 1000:
                raise ValueError('Add 1 to 1,000 materials')

            for i, mat in enumerate(materials, 1):
                if not isinstance(mat, dict):
                    raise ValueError(f'Material {i} must be an object')
                units = mat.get('units')
                if not isinstance(units, list) or len(units) > 10000:
                    raise ValueError(f'Material {i} requires a units array (maximum 10,000)')

            if route == '/api/optimize-multi':
                trucks = payload.get('trucks')
                if not isinstance(trucks, list) or not 1 <= len(trucks) <= 100:
                    raise ValueError('Add 1 to 100 trucks')

                validated_trucks = []
                for i, truck in enumerate(trucks, 1):
                    if not isinstance(truck, dict):
                        raise ValueError(f'Truck {i} must be an object')
                    validated_trucks.append({
                        'id': str(truck.get('id', '')).strip(),
                        'trailer': str(truck.get('trailer', '')).strip(),
                        'tare': finite_number(truck.get('tare'), f'Truck {i} tare'),
                    })

                validated_materials = []
                for i, mat in enumerate(materials, 1):
                    validated_units = []
                    for j, unit in enumerate(mat['units'], 1):
                        if not isinstance(unit, dict):
                            raise ValueError(f'Material {i}, unit {j} must be an object')
                        validated_units.append({
                            'net': finite_number(unit.get('net'), f'Material {i}, unit {j} net'),
                            'tare': finite_number(unit.get('tare'), f'Material {i}, unit {j} tare'),
                        })

                    validated_materials.append({
                        'ticket': str(mat.get('ticket', '')).strip(),
                        'name': str(mat.get('name', '')).strip(),
                        'method': str(mat.get('method', '')).strip(),
                        'price': finite_number(mat.get('price'), f'Material {i} price'),
                        'ordered': finite_number(mat.get('ordered'), f'Material {i} ordered'),
                        'inventory': finite_number(mat.get('inventory'), f'Material {i} inventory'),
                        'units': validated_units,
                    })

                plans, remaining, summary = optimize_trucks(
                    validated_trucks, validated_materials
                )
                self._send(200, {
                    'plans': plans,
                    'remaining': remaining,
                    'summary': summary,
                })
                return

            # Preserve original single-truck request and response format.
            tare = float(payload['tare'])
            cargo_limit = float(payload['cargo_limit'])
            rows, totals = optimize(tare, cargo_limit, materials)
            self._send(200, {'rows': rows, 'totals': totals})

        except (ValueError, KeyError, TypeError, OverflowError, json.JSONDecodeError) as exc:
            self._send(400, {'error': str(exc)})
        except Exception:
            self.log_error('Unexpected optimizer error while handling %s', route)
            self._send(500, {'error': 'Unexpected optimizer error; see terminal output'})
if __name__ == '__main__':
    print(f'Optimization API ready at http://{HOST}:{PORT}/api/health')
    print('Leave this window open while running the React application. Press Ctrl+C to stop.')
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()