from flask import Flask, render_template, request, jsonify, session, send_file
from flask_cors import CORS
import json
import os
from datetime import datetime
import mysql.connector
from mysql.connector import Error
import traceback
import pandas as pd
from io import BytesIO

app = Flask(__name__)
app.secret_key = 'hospital-system-secret-key-2024'
CORS(app)  


DB_CONFIG = {
    'host': 'localhost',
    'user': 'root',
    'password': '',  
    'database': 'hospital_system'
}

def get_db_connection():
    """Create and return database connection"""
    try:
        conn = mysql.connector.connect(
            host=DB_CONFIG['host'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            database=DB_CONFIG['database']
        )
        return conn
    except Error as e:
        print(f"Error connecting to MySQL: {e}")
        try:
            conn = mysql.connector.connect(
                host=DB_CONFIG['host'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password']
            )
            return conn
        except:
            return None

def load_json_data(filename):
    """Load data from JSON file"""
    try:
        if os.path.exists(f'data/{filename}'):
            with open(f'data/{filename}', 'r', encoding='utf-8') as f:
                return json.load(f)
    except Exception as e:
        print(f"Error loading {filename}: {e}")
    return []

def save_json_data(filename, data):
    """Save data to JSON file"""
    try:
        if not os.path.exists('data'):
            os.makedirs('data')
        
        with open(f'data/{filename}', 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error saving {filename}: {e}")
        return False



@app.route('/')
def index():
    """Serve the main HTML file"""
    return render_template('index.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    """API endpoint for login"""
    try:
        data = request.json
        username = data.get('username')
        password = data.get('password')
        
        if not username or not password:
            return jsonify({
                'success': False,
                'message': 'Username dan password diperlukan!'
            }), 400
        
      
        conn = get_db_connection()
        if conn and DB_CONFIG['database']:
            try:
                cursor = conn.cursor(dictionary=True)
                cursor.execute(f"USE {DB_CONFIG['database']}")
                cursor.execute('''
                    SELECT id, username, name, role, email, phone, specialization
                    FROM users 
                    WHERE username = %s AND password = %s
                ''', (username, password))
                
                user = cursor.fetchone()
                cursor.close()
                conn.close()
                
                if user:
                    
                    session['user_id'] = user['id']
                    session['username'] = user['username']
                    session['role'] = user['role']
                    session['name'] = user['name']
                    
                    return jsonify({
                        'success': True,
                        'message': 'Login berhasil!',
                        'user': user
                    })
            except Exception as e:
                print(f"MySQL error: {e}")
        
        
        users = load_json_data('users.json')
        user = next((u for u in users if u['username'] == username and u['password'] == password), None)
        
        if user:
            
            user_response = user.copy()
            if 'password' in user_response:
                user_response.pop('password')
            
           
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['name'] = user['name']
            
            return jsonify({
                'success': True,
                'message': 'Login berhasil!',
                'user': user_response
            })
        
        return jsonify({
            'success': False,
            'message': 'Username atau password salah!'
        }), 401
        
    except Exception as e:
        print(f"Login error: {e}")
        return jsonify({
            'success': False,
            'message': f'Server error: {str(e)}'
        }), 500

from werkzeug.security import generate_password_hash

@app.route('/api/register', methods=['POST'])
def api_register():
    """API endpoint for registration using MySQL"""
    try:
        data = request.json
        
        required_fields = ['username', 'password', 'name', 'email', 'phone', 'role']
        for field in required_fields:
            if field not in data:
                return jsonify({'success': False, 'message': f'Field {field} diperlukan!'}), 400

        if data['password'] != data.get('confirm_password', ''):
            return jsonify({'success': False, 'message': 'Password tidak cocok!'}), 400

        if len(data['password']) < 6:
            return jsonify({'success': False, 'message': 'Password minimal 6 karakter!'}), 400

      
        conn = get_db_connection()
        if not conn:
            return jsonify({'success': False, 'message': 'Database connection failed'}), 500

        cursor = conn.cursor(dictionary=True)

        
        cursor.execute("SELECT * FROM users WHERE username = %s", (data['username'],))
        if cursor.fetchone():
            cursor.close()
            conn.close()
            return jsonify({'success': False, 'message': 'Username sudah digunakan!'}), 400

        
        hashed_password = generate_password_hash(data['password'])
        cursor.execute("""
            INSERT INTO users (username, password, name, email, phone, role, specialization, created_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        """, (
            data['username'],
            hashed_password,
            data['name'],
            data['email'],
            data['phone'],
            data['role'],
            data.get('specialization'),
            datetime.now()
        ))

        user_id = cursor.lastrowid  
        conn.commit()

       
        if data['role'] == 'doctor':
            cursor.execute("""
                INSERT INTO doctors (user_id, name, specialization)
                VALUES (%s, %s, %s)
            """, (
                user_id,
                data['name'],
                data.get('specialization', 'Umum')
            ))
            conn.commit()

        cursor.close()
        conn.close()

        return jsonify({'success': True, 'message': 'Pendaftaran berhasil! Silakan login.'}), 201

    except Exception as e:
        print(f"Register error: {e}")
        return jsonify({'success': False, 'message': f'Server error: {str(e)}'}), 500


@app.route('/api/logout', methods=['POST'])
def api_logout():
    """API endpoint for logout"""
    session.clear()
    return jsonify({
        'success': True,
        'message': 'Logout berhasil!'
    })

@app.route('/api/dashboard/stats', methods=['GET'])
def dashboard_stats():
    """Get dashboard statistics"""
    try:
        # Fallback to JSON
        patients = load_json_data('patients.json')
        appointments = load_json_data('appointments.json')
        doctors = load_json_data('doctors.json')
        
        stats = {
            'total_patients': len(patients),
            'total_appointments': len(appointments),
            'total_doctors': len(doctors),
            'total_checkups': len(patients) * 2,
            'monthly_appointments': len(appointments),
            'high_risk': 2,
            'low_risk': len(patients) - 2
        }
        
        return jsonify(stats)
        
    except Exception as e:
        print(f"Dashboard stats error: {e}")
        return jsonify({
            'total_patients': 5,
            'total_appointments': 3,
            'total_doctors': 3,
            'total_checkups': 10,
            'monthly_appointments': 3,
            'high_risk': 2,
            'low_risk': 3
        })

@app.route('/api/patients', methods=['GET'])
def get_patients():
    """Get all patients"""
    try:
        patients = load_json_data('patients.json')
        return jsonify(patients)
        
    except Exception as e:
        print(f"Get patients error: {e}")
        return jsonify([])

@app.route('/api/patients', methods=['POST'])
def add_patient():
    """Add new patient"""
    try:
        data = request.json
        
        if not data.get('name'):
            return jsonify({
                'success': False,
                'message': 'Nama pasien diperlukan!'
            }), 400
        
        patients = load_json_data('patients.json')
        new_patient = {
            'id': len(patients) + 1,
            'name': data.get('name'),
            'dob': data.get('dob'),
            'gender': data.get('gender'),
            'address': data.get('address'),
            'phone': data.get('phone'),
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        patients.append(new_patient)
        save_json_data('patients.json', patients)
        
        return jsonify({
            'success': True,
            'message': 'Pasien berhasil ditambahkan!',
            'patient': new_patient
        })
        
    except Exception as e:
        print(f"Add patient error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/patients/<int:patient_id>', methods=['DELETE'])
def delete_patient(patient_id):
    """Delete patient by ID"""
    try:
        patients = load_json_data('patients.json')
        patients = [p for p in patients if p['id'] != patient_id]
        save_json_data('patients.json', patients)
        
        return jsonify({
            'success': True,
            'message': 'Pasien berhasil dihapus!'
        })
        
    except Exception as e:
        print(f"Delete patient error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/patients/<int:patient_id>', methods=['PUT'])
def update_patient(patient_id):
    """Update patient by ID"""
    try:
        data = request.json
        patients = load_json_data('patients.json')
        
        for i, patient in enumerate(patients):
            if patient['id'] == patient_id:
                patients[i].update({
                    'name': data.get('name', patient['name']),
                    'dob': data.get('dob', patient['dob']),
                    'gender': data.get('gender', patient['gender']),
                    'address': data.get('address', patient['address']),
                    'phone': data.get('phone', patient['phone'])
                })
                break
        
        save_json_data('patients.json', patients)
        
        return jsonify({
            'success': True,
            'message': 'Pasien berhasil diperbarui!'
        })
        
    except Exception as e:
        print(f"Update patient error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/doctors', methods=['GET'])
def get_doctors():
    """Get all doctors"""
    try:
        doctors = load_json_data('doctors.json')
        return jsonify(doctors)
        
    except Exception as e:
        print(f"Get doctors error: {e}")
        return jsonify([])

@app.route('/api/doctors', methods=['POST'])
def add_doctor():
    """Add new doctor"""
    try:
        data = request.json
        
        if not data.get('name'):
            return jsonify({
                'success': False,
                'message': 'Nama dokter diperlukan!'
            }), 400
        
        doctors = load_json_data('doctors.json')
        new_doctor = {
            'id': len(doctors) + 1,
            'name': data.get('name'),
            'specialization': data.get('specialization', 'Umum'),
            'user_id': data.get('user_id')
        }
        
        doctors.append(new_doctor)
        save_json_data('doctors.json', doctors)
        
        return jsonify({
            'success': True,
            'message': 'Dokter berhasil ditambahkan!',
            'doctor': new_doctor
        })
        
    except Exception as e:
        print(f"Add doctor error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/doctors/<int:doctor_id>', methods=['DELETE'])
def delete_doctor(doctor_id):
    """Delete doctor by ID"""
    try:
        doctors = load_json_data('doctors.json')
        doctors = [d for d in doctors if d['id'] != doctor_id]
        save_json_data('doctors.json', doctors)
        
        return jsonify({
            'success': True,
            'message': 'Dokter berhasil dihapus!'
        })
        
    except Exception as e:
        print(f"Delete doctor error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/doctors/<int:doctor_id>', methods=['PUT'])
def update_doctor(doctor_id):
    """Update doctor by ID"""
    try:
        data = request.json
        doctors = load_json_data('doctors.json')
        
        for i, doctor in enumerate(doctors):
            if doctor['id'] == doctor_id:
                doctors[i].update({
                    'name': data.get('name', doctor['name']),
                    'specialization': data.get('specialization', doctor['specialization']),
                    'user_id': data.get('user_id', doctor['user_id'])
                })
                break
        
        save_json_data('doctors.json', doctors)
        
        return jsonify({
            'success': True,
            'message': 'Dokter berhasil diperbarui!'
        })
        
    except Exception as e:
        print(f"Update doctor error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/appointments', methods=['GET'])
def get_appointments():
    """Get all appointments"""
    try:
        appointments = load_json_data('appointments.json')
        return jsonify(appointments)
        
    except Exception as e:
        print(f"Get appointments error: {e}")
        return jsonify([])

@app.route('/api/appointments', methods=['POST'])
def add_appointment():
    """Add new appointment"""
    try:
        data = request.json
        
        if not data.get('patient_name') or not data.get('doctor_id') or not data.get('appointment_date'):
            return jsonify({
                'success': False,
                'message': 'Data janji temu tidak lengkap!'
            }), 400
        
        appointments = load_json_data('appointments.json')
        doctors = load_json_data('doctors.json')
        
        doctor = next((d for d in doctors if d['id'] == data.get('doctor_id')), {})
        
        new_appointment = {
            'id': len(appointments) + 1,
            'patient_name': data.get('patient_name'),
            'doctor_id': data.get('doctor_id'),
            'doctor_name': doctor.get('name', 'Dokter Tidak Dikenal'),
            'appointment_date': data.get('appointment_date'),
            'status': data.get('status', 'pending'),
            'notes': data.get('notes', ''),
            'created_at': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        }
        
        appointments.append(new_appointment)
        save_json_data('appointments.json', appointments)
        
        return jsonify({
            'success': True,
            'message': 'Janji temu berhasil dibuat!',
            'appointment': new_appointment
        })
        
    except Exception as e:
        print(f"Add appointment error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/appointments/<int:appointment_id>', methods=['DELETE'])
def delete_appointment(appointment_id):
    """Delete appointment by ID"""
    try:
        appointments = load_json_data('appointments.json')
        appointments = [a for a in appointments if a['id'] != appointment_id]
        save_json_data('appointments.json', appointments)
        
        return jsonify({
            'success': True,
            'message': 'Janji temu berhasil dihapus!'
        })
        
    except Exception as e:
        print(f"Delete appointment error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/appointments/<int:appointment_id>/status', methods=['PUT'])
def update_appointment_status(appointment_id):
    """Update appointment status"""
    try:
        data = request.json
        status = data.get('status')
        
        if status not in ['pending', 'confirmed', 'cancelled']:
            return jsonify({
                'success': False,
                'message': 'Status tidak valid!'
            }), 400
        
        appointments = load_json_data('appointments.json')
        
        for i, appointment in enumerate(appointments):
            if appointment['id'] == appointment_id:
                appointments[i]['status'] = status
                break
        
        save_json_data('appointments.json', appointments)
        
        return jsonify({
            'success': True,
            'message': 'Status janji temu berhasil diperbarui!'
        })
        
    except Exception as e:
        print(f"Update appointment status error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/health-check', methods=['POST'])
def health_check():
    """Analyze health data"""
    try:
        data = request.json
        
        required_fields = ['age', 'weight', 'height', 'blood_sugar', 'blood_pressure']
        for field in required_fields:
            if field not in data:
                return jsonify({
                    'success': False,
                    'message': f'Field {field} diperlukan!'
                }), 400
        
        try:
            age = int(data.get('age', 0))
            weight = float(data.get('weight', 0))
            height = float(data.get('height', 0)) / 100
            blood_sugar = int(data.get('blood_sugar', 0))
            blood_pressure = int(data.get('blood_pressure', 0))
            
            if height <= 0:
                return jsonify({
                    'success': False,
                    'message': 'Tinggi badan harus lebih dari 0!'
                }), 400
                
        except ValueError:
            return jsonify({
                'success': False,
                'message': 'Data kesehatan harus berupa angka!'
            }), 400
        
        bmi = weight / (height * height) if height > 0 else 0
        
        if bmi < 18.5:
            bmi_category = 'Kurus'
        elif bmi < 25:
            bmi_category = 'Normal'
        elif bmi < 30:
            bmi_category = 'Gemuk'
        else:
            bmi_category = 'Obesitas'
        
        if blood_sugar < 70:
            sugar_status = 'Rendah'
        elif blood_sugar <= 140:
            sugar_status = 'Normal'
        else:
            sugar_status = 'Tinggi'
        
        if blood_pressure < 90:
            pressure_status = 'Rendah'
        elif blood_pressure <= 140:
            pressure_status = 'Normal'
        else:
            pressure_status = 'Tinggi (Hipertensi)'
        
        risk_level = 'Rendah'
        recommendation = 'Kondisi kesehatan Anda baik. Pertahankan gaya hidup sehat.'
        
        if bmi >= 30 or blood_sugar > 140 or blood_pressure > 140 or age > 60:
            risk_level = 'Tinggi'
            recommendation = '⚠️ Anda berisiko tinggi. Segera konsultasi dengan dokter untuk pemeriksaan lebih lanjut.'
        elif bmi >= 25 or blood_sugar > 120 or blood_pressure > 130:
            risk_level = 'Sedang'
            recommendation = 'Perhatikan kondisi kesehatan Anda. Lakukan pemeriksaan rutin dan terapkan pola hidup sehat.'
        
        result = {
            'bmi': round(bmi, 1),
            'bmi_category': bmi_category,
            'blood_sugar': blood_sugar,
            'sugar_status': sugar_status,
            'blood_pressure': blood_pressure,
            'pressure_status': pressure_status,
            'risk_level': risk_level,
            'recommendation': recommendation
        }
        
        return jsonify({
            'success': True,
            'result': result
        })
        
    except Exception as e:
        print(f"Health check error: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error: {str(e)}'
        }), 500

@app.route('/api/chatbot', methods=['POST'])
def chatbot():
    """Chatbot API endpoint"""
    try:
        data = request.json
        message = data.get('message', '').lower()
        
        responses = {
            'demam': "Demam bisa disebabkan oleh infeksi. Istirahat yang cukup dan minum air putih. Jika demam >3 hari atau suhu >39°C, segera konsultasi dokter.",
            'batuk': "Batuk bisa gejala flu. Minum air hangat dan istirahat yang cukup. Gunakan masker untuk mencegah penularan.",
            'pilek': "Perbanyak istirahat dan konsumsi vitamin C. Gunakan masker untuk mencegah penularan.",
            'pusing': "Sakit kepala bisa karena stres. Coba istirahat di ruangan gelap dan minum air putih.",
            'sakit kepala': "Sakit kepala bisa karena stres atau kurang tidur. Istirahat yang cukup dan kelola stres.",
            'mual': "Gangguan pencernaan. Hindari makanan pedas dan berminyak. Konsumsi makanan hambar seperti bubur.",
            'tekanan darah': "Tekanan darah normal <140/90 mmHg. Kurangi garam dan olahraga teratur.",
            'gula darah': "Gula darah normal puasa 70-100 mg/dL. Kontrol asupan karbohidrat.",
            'olahraga': "Olahraga yang disarankan: 30 menit/hari, 5x seminggu. Jenis: jalan cepat, bersepeda, berenang.",
            'makan sehat': "Pola makan sehat: perbanyak sayur, buah, protein tanpa lemak. Kurangi gula, garam, dan lemak jenuh.",
            'diare': "Hindari makanan pedas dan berminyak. Perbanyak minum air putih untuk mencegah dehidrasi.",
            'flu': "Istirahat yang cukup, minum air putih, dan konsumsi vitamin C. Gunakan masker untuk mencegah penularan."
        }
        
        response = "Maaf, saya belum paham pertanyaan Anda. Sebagai asisten kesehatan, saya bisa membantu dengan gejala umum seperti demam, batuk, atau sakit kepala."
        
        for keyword, resp in responses.items():
            if keyword in message:
                response = resp
                break
        
        if any(greet in message for greet in ['halo', 'hai', 'hallo', 'hi', 'hello']):
            response = "Halo! Saya asisten kesehatan virtual. Silakan tanyakan gejala atau masalah kesehatan Anda."
        elif 'terima kasih' in message:
            response = "Sama-sama! Semoga lekas sembuh. Jaga selalu kesehatan Anda! 😊"
        elif 'apa kabar' in message:
            response = "Saya baik, terima kasih! Bagaimana dengan kesehatan Anda hari ini?"
        elif 'selamat' in message:
            response = "Terima kasih! Selamat datang di konsultasi kesehatan virtual."
        
        return jsonify({
            'response': response
        })
        
    except Exception as e:
        print(f"Chatbot error: {e}")
        return jsonify({
            'response': 'Maaf, terjadi kesalahan pada sistem. Silakan coba lagi.'
        })

@app.route('/api/export/patients/excel', methods=['GET'])
def export_patients_excel():
    """Export patients data to Excel"""
    try:
        patients = load_json_data('patients.json')
        
       
        df = pd.DataFrame(patients)
        
        
        if 'created_at' in df.columns:
            df = df.drop('created_at', axis=1)
        
       
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Data Pasien', index=False)
            
            
            workbook = writer.book
            worksheet = writer.sheets['Data Pasien']
            
            
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 30)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        output.seek(0)
        
        
        filename = f'data_pasien_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        print(f"Export Excel error: {e}")
        traceback.print_exc()
        return jsonify({
            'success': False,
            'message': f'Error exporting to Excel: {str(e)}'
        }), 500

@app.route('/api/export/doctors/excel', methods=['GET'])
def export_doctors_excel():
    """Export doctors data to Excel"""
    try:
        doctors = load_json_data('doctors.json')
        
        df = pd.DataFrame(doctors)
        
       
        if 'user_id' in df.columns:
            df = df.drop('user_id', axis=1)
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Data Dokter', index=False)
            
            workbook = writer.book
            worksheet = writer.sheets['Data Dokter']
            
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 30)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        output.seek(0)
        
        filename = f'data_dokter_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        print(f"Export doctors Excel error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error exporting to Excel: {str(e)}'
        }), 500

@app.route('/api/export/appointments/excel', methods=['GET'])
def export_appointments_excel():
    """Export appointments data to Excel"""
    try:
        appointments = load_json_data('appointments.json')
        
        df = pd.DataFrame(appointments)
        
       
        if 'appointment_date' in df.columns:
            df['appointment_date'] = pd.to_datetime(df['appointment_date']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        if 'created_at' in df.columns:
            df['created_at'] = pd.to_datetime(df['created_at']).dt.strftime('%Y-%m-%d %H:%M:%S')
        
        output = BytesIO()
        with pd.ExcelWriter(output, engine='openpyxl') as writer:
            df.to_excel(writer, sheet_name='Data Janji Temu', index=False)
            
            workbook = writer.book
            worksheet = writer.sheets['Data Janji Temu']
            
            for column in worksheet.columns:
                max_length = 0
                column_letter = column[0].column_letter
                for cell in column:
                    try:
                        if len(str(cell.value)) > max_length:
                            max_length = len(str(cell.value))
                    except:
                        pass
                adjusted_width = min(max_length + 2, 30)
                worksheet.column_dimensions[column_letter].width = adjusted_width
        
        output.seek(0)
        
        filename = f'data_janji_temu_{datetime.now().strftime("%Y%m%d_%H%M%S")}.xlsx'
        
        return send_file(
            output,
            mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            as_attachment=True,
            download_name=filename
        )
        
    except Exception as e:
        print(f"Export appointments Excel error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error exporting to Excel: {str(e)}'
        }), 500

@app.route('/api/user/check', methods=['GET'])
def check_user():
    """Check if user is logged in"""
    if 'user_id' in session:
        return jsonify({
            'success': True,
            'user': {
                'id': session.get('user_id'),
                'username': session.get('username'),
                'name': session.get('name'),
                'role': session.get('role')
            }
        })
    else:
        return jsonify({'success': False, 'message': 'Not logged in'}), 401

@app.route('/api/init-data', methods=['GET'])
def init_data():
    """Initialize demo data if not exists"""
    try:
       
        if not os.path.exists('data'):
            os.makedirs('data')
        
        
        if not os.path.exists('data/users.json'):
            demo_users = [
                {
                    "id": 1,
                    "username": "dokter",
                    "password": "dokter123",
                    "name": "Dr. Demo Dokter",
                    "role": "doctor",
                    "email": "dokter@example.com",
                    "phone": "081234567890",
                    "specialization": "Umum",
                    "created_at": "2024-01-01 08:00:00"
                },
                {
                    "id": 2,
                    "username": "staff",
                    "password": "staff123",
                    "name": "Staff Demo",
                    "role": "staff",
                    "email": "staff@example.com",
                    "phone": "081298765432",
                    "specialization": None,
                    "created_at": "2024-01-01 08:00:00"
                },
                {
                    "id": 3,
                    "username": "admin",
                    "password": "admin123",
                    "name": "Admin Sistem",
                    "role": "admin",
                    "email": "admin@example.com",
                    "phone": "081112223334",
                    "specialization": None,
                    "created_at": "2024-01-01 08:00:00"
                },
                {
                    "id": 4,
                    "username": "pasien1",
                    "password": "pasien123",
                    "name": "Pasien Demo",
                    "role": "patient",
                    "email": "pasien@example.com",
                    "phone": "081555666777",
                    "specialization": None,
                    "created_at": "2024-01-01 08:00:00"
                }
            ]
            save_json_data('users.json', demo_users)
        
        
        if not os.path.exists('data/patients.json'):
            demo_patients = [
                {
                    "id": 1,
                    "name": "FAHMI UNESA",
                    "dob": "1990-05-15",
                    "gender": "Laki-laki",
                    "address": "Jl. Unesa No. 1",
                    "phone": "081234567891",
                    "created_at": "2024-01-10 08:30:00"
                },
                {
                    "id": 2,
                    "name": "ARZHA UNESA",
                    "dob": "1985-11-22",
                    "gender": "Laki-laki",
                    "address": "Jl. Unesa No. 2",
                    "phone": "081234567892",
                    "created_at": "2024-01-12 14:20:00"
                },
                {
                    "id": 3,
                    "name": "VENA UNESA",
                    "dob": "1995-03-08",
                    "gender": "Perempuan",
                    "address": "Jl. Unesa No. 3",
                    "phone": "081234567893",
                    "created_at": "2024-01-15 10:15:00"
                },
                {
                    "id": 4,
                    "name": "BUDI SANTOSO",
                    "dob": "1978-07-30",
                    "gender": "Laki-laki",
                    "address": "Jl. Unesa No. 4",
                    "phone": "081234567894",
                    "created_at": "2024-01-18 09:45:00"
                }
            ]
            save_json_data('patients.json', demo_patients)
        
        
        if not os.path.exists('data/doctors.json'):
            demo_doctors = [
                {
                    "id": 1,
                    "name": "Dr. Ahmad Santoso",
                    "specialization": "Penyakit Dalam",
                    "user_id": 1
                },
                {
                    "id": 2,
                    "name": "Dr. Sari Dewi",
                    "specialization": "Anak",
                    "user_id": None
                },
                {
                    "id": 3,
                    "name": "Dr. Budi Pratama",
                    "specialization": "Bedah",
                    "user_id": None
                }
            ]
            save_json_data('doctors.json', demo_doctors)
        
        
        if not os.path.exists('data/appointments.json'):
            demo_appointments = [
                {
                    "id": 1,
                    "patient_name": "FAHMI UNESA",
                    "doctor_id": 1,
                    "doctor_name": "Dr. Ahmad Santoso",
                    "appointment_date": "2024-01-25 10:00:00",
                    "status": "confirmed",
                    "notes": "Pemeriksaan rutin",
                    "created_at": "2024-01-20 09:00:00"
                },
                {
                    "id": 2,
                    "patient_name": "ARZHA UNESA",
                    "doctor_id": 2,
                    "doctor_name": "Dr. Sari Dewi",
                    "appointment_date": "2024-01-26 14:30:00",
                    "status": "pending",
                    "notes": "Konsultasi kesehatan",
                    "created_at": "2024-01-21 11:00:00"
                },
                {
                    "id": 3,
                    "patient_name": "VENA UNESA",
                    "doctor_id": 3,
                    "doctor_name": "Dr. Budi Pratama",
                    "appointment_date": "2024-01-27 09:15:00",
                    "status": "confirmed",
                    "notes": "Pemeriksaan umum",
                    "created_at": "2024-01-22 14:00:00"
                }
            ]
            save_json_data('appointments.json', demo_appointments)
        
        return jsonify({
            'success': True,
            'message': 'Data initialized successfully!'
        })
        
    except Exception as e:
        print(f"Init data error: {e}")
        return jsonify({
            'success': False,
            'message': f'Error initializing data: {str(e)}'
        }), 500

if __name__ == '__main__':
    print("=" * 60)
    print("SISTEM RUMAH SAKIT UNESA")
    print("=" * 60)
    
    
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    
    try:
        init_data()
        print("✓ Demo data initialized successfully!")
    except Exception as e:
        print(f"⚠ Data initialization error: {e}")
    
    print("✓ Server starting on http://localhost:5000")
    print("=" * 60)
    
    if __name__ == '__main__':
     with app.app_context():
        init_data()  # run initialization inside app context
    
    app.run(debug=True, port=5000, host='0.0.0.0')

