from flask import Blueprint, render_template, jsonify
from auth import login_required
from database import get_db_connection

map_bp = Blueprint('map', __name__, url_prefix='/map')

@map_bp.route('/')
@login_required
def index():
    """Harita ana sayfası"""
    return render_template('map/index.html')

@map_bp.route('/api/apartments')
@login_required
def get_apartment_map_data():
    """Daire marker verilerini JSON olarak döndür"""
    conn = get_db_connection()
    
    # Önce tüm daireleri al
    apartments = conn.execute('''
        SELECT 
            a.id,
            a.block,
            a.floor,
            a.number,
            COALESCE(a.latitude, 0) as latitude,
            COALESCE(a.longitude, 0) as longitude
        FROM apartments a
    ''').fetchall()
    
    result = []
    for apt in apartments:
        # Her daire için sakinleri al
        residents = conn.execute('''
            SELECT 
                r.full_name,
                r.phone,
                r.email
            FROM residents r
            WHERE r.apartment_id = ? AND r.is_active = 1
        ''', (apt['id'],)).fetchall()
        
        # Doluluk durumunu belirle
        occupancy_status = 'occupied' if len(residents) > 0 else 'empty'
        
        # Sakinleri listeye çevir
        residents_list = [{
            'name': r['full_name'],
            'phone': r['phone'] or '',
            'email': r['email'] or ''
        } for r in residents]
        
        result.append({
            'id': apt['id'],
            'block': apt['block'],
            'floor': apt['floor'],
            'number': apt['number'],
            'latitude': apt['latitude'],
            'longitude': apt['longitude'],
            'residents': residents_list,
            'occupancy_status': occupancy_status
        })
    
    conn.close()
    
    return jsonify(result)

@map_bp.route('/api/block-residents/<block_name>')
@login_required
def get_block_residents(block_name):
    """Belirli bir bloktaki sakinleri döndür"""
    conn = get_db_connection()
    
    # Bloktaki tüm daireleri al
    apartments = conn.execute('''
        SELECT 
            a.id,
            a.block,
            a.floor,
            a.number
        FROM apartments a
        WHERE a.block = ?
        ORDER BY a.floor, a.number
    ''', (block_name,)).fetchall()
    
    result = []
    for apt in apartments:
        # Her daire için sakinleri al
        residents = conn.execute('''
            SELECT 
                r.full_name,
                r.phone,
                r.email
            FROM residents r
            WHERE r.apartment_id = ? AND r.is_active = 1
        ''', (apt['id'],)).fetchall()
        
        # Doluluk durumunu belirle
        occupancy_status = 'occupied' if len(residents) > 0 else 'empty'
        
        # Sakinleri listeye çevir
        residents_list = [{
            'name': r['full_name'],
            'phone': r['phone'] or '',
            'email': r['email'] or ''
        } for r in residents]
        
        result.append({
            'id': apt['id'],
            'block': apt['block'],
            'floor': apt['floor'],
            'number': apt['number'],
            'residents': residents_list,
            'occupancy_status': occupancy_status
        })
    
    conn.close()
    
    return jsonify(result)

