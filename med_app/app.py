from flask import Flask, render_template, request, redirect, url_for, flash, jsonify
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from auth import User
from patient_model import PatientManager
from database import init_sqlite
import json
from bson import ObjectId

class JSONEncoder(json.JSONEncoder):
    def default(self, obj):
        if isinstance(obj, ObjectId):
            return str(obj)
        return super(JSONEncoder, self).default(obj)

app = Flask(__name__)
app.secret_key = 'your-secret-key-here'  # Change this in production
app.json_encoder = JSONEncoder

# Initialize login manager
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'info'

@login_manager.user_loader
def load_user(user_id):
    return User.get(user_id)

# Initialize database
init_sqlite()
patient_manager = PatientManager()

@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        username = request.form['username']
        email = request.form['email']
        password = request.form['password']
        
        user = User.create(username, email, password)
        if user:
            flash('Registration successful! Please login.', 'success')
            return redirect(url_for('login'))
        else:
            flash('Username or email already exists.', 'error')
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form['username']
        password = request.form['password']
        
        user = User.authenticate(username, password)
        if user:
            login_user(user)
            next_page = request.args.get('next')
            return redirect(next_page or url_for('dashboard'))
        else:
            flash('Invalid username or password.', 'error')
    
    return render_template('login.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))

@app.route('/dashboard')
@login_required
def dashboard():
    return render_template('dashboard.html')

@app.route('/patients')
@login_required
def patients():
    patient_list = patient_manager.get_all_patients(current_user.id)
    return render_template('patients.html', patients=patient_list)

@app.route('/api/patients', methods=['GET', 'POST'])
@login_required
def api_patients():
    if request.method == 'GET':
        patients = patient_manager.get_all_patients(current_user.id)
        return jsonify([patient.__dict__ for patient in patients])
    
    elif request.method == 'POST':
        data = request.get_json()
        
        patient_data = {
            'gender': data.get('gender'),
            'age': data.get('age'),
            'hypertension': data.get('hypertension', 0),
            'heart_disease': data.get('heart_disease', 0),
            'ever_married': data.get('ever_married'),
            'work_type': data.get('work_type'),
            'residence_type': data.get('residence_type'),
            'avg_glucose_level': data.get('avg_glucose_level'),
            'bmi': data.get('bmi'),
            'smoking_status': data.get('smoking_status'),
            'stroke': data.get('stroke', 0)
        }
        
        patient = patient_manager.create_patient(patient_data, current_user.id)
        return jsonify({'message': 'Patient created successfully', 'patient': patient.__dict__}), 201

@app.route('/api/patients/<patient_id>', methods=['GET', 'PUT', 'DELETE'])
@login_required
def api_patient(patient_id):
    if request.method == 'GET':
        patient = patient_manager.get_patient(patient_id)
        if patient and patient.created_by == current_user.id:
            return jsonify(patient.__dict__)
        return jsonify({'error': 'Patient not found'}), 404
    
    elif request.method == 'PUT':
        data = request.get_json()
        patient = patient_manager.get_patient(patient_id)
        
        if patient and patient.created_by == current_user.id:
            update_data = {k: v for k, v in data.items() if k not in ['id', 'created_by', 'created_at']}
            if patient_manager.update_patient(patient_id, update_data):
                return jsonify({'message': 'Patient updated successfully'})
        
        return jsonify({'error': 'Patient not found'}), 404
    
    elif request.method == 'DELETE':
        patient = patient_manager.get_patient(patient_id)
        
        if patient and patient.created_by == current_user.id:
            if patient_manager.delete_patient(patient_id):
                return jsonify({'message': 'Patient deleted successfully'})
        
        return jsonify({'error': 'Patient not found'}), 404

# Add these new routes after your existing routes

@app.route('/patients/view/<patient_id>')
@login_required
def view_patient(patient_id):
    patient = patient_manager.get_patient(patient_id)
    if not patient or patient.created_by != current_user.id:
        flash('Patient not found or access denied.', 'error')
        return redirect(url_for('patients'))
    return render_template('view_patient.html', patient=patient)

@app.route('/patients/edit/<patient_id>', methods=['GET', 'POST'])
@login_required
def edit_patient(patient_id):
    patient = patient_manager.get_patient(patient_id)
    if not patient or patient.created_by != current_user.id:
        flash('Patient not found or access denied.', 'error')
        return redirect(url_for('patients'))
    
    if request.method == 'POST':
        update_data = {
            'gender': request.form.get('gender'),
            'age': int(request.form.get('age')),
            'hypertension': 1 if request.form.get('hypertension') == '1' else 0,
            'heart_disease': 1 if request.form.get('heart_disease') == '1' else 0,
            'ever_married': request.form.get('ever_married'),
            'work_type': request.form.get('work_type'),
            'residence_type': request.form.get('residence_type'),
            'avg_glucose_level': float(request.form.get('avg_glucose_level') or 0),
            'bmi': float(request.form.get('bmi') or 0),
            'smoking_status': request.form.get('smoking_status'),
            'stroke': 1 if request.form.get('stroke') == '1' else 0
        }
        
        if patient_manager.update_patient(patient_id, update_data):
            flash('Patient updated successfully!', 'success')
            return redirect(url_for('view_patient', patient_id=patient_id))
        else:
            flash('Failed to update patient.', 'error')
    
    return render_template('edit_patient.html', patient=patient)

@app.route('/patients/delete/<patient_id>', methods=['POST'])
@login_required
def delete_patient(patient_id):
    patient = patient_manager.get_patient(patient_id)
    if not patient or patient.created_by != current_user.id:
        flash('Patient not found or access denied.', 'error')
        return redirect(url_for('patients'))
    
    if patient_manager.delete_patient(patient_id):
        flash('Patient deleted successfully!', 'success')
    else:
        flash('Failed to delete patient.', 'error')
    
    return redirect(url_for('patients'))

# API route for patient deletion
@app.route('/api/patients/<patient_id>', methods=['DELETE'])
@login_required
def api_delete_patient(patient_id):
    patient = patient_manager.get_patient(patient_id)
    if patient and patient.created_by == current_user.id:
        if patient_manager.delete_patient(patient_id):
            return jsonify({'message': 'Patient deleted successfully'})
    return jsonify({'error': 'Patient not found'}), 404

if __name__ == '__main__':
    app.run(debug=True)