from database import get_patients_collection
from bson import ObjectId
from datetime import datetime

class Patient:
    def __init__(self, data):
        self.id = str(data.get('_id')) if data.get('_id') else None
        self.gender = data.get('gender')
        self.age = data.get('age')
        self.hypertension = data.get('hypertension', 0)
        self.heart_disease = data.get('heart_disease', 0)
        self.ever_married = data.get('ever_married')
        self.work_type = data.get('work_type')
        self.residence_type = data.get('residence_type')
        self.avg_glucose_level = data.get('avg_glucose_level')
        self.bmi = data.get('bmi')
        self.smoking_status = data.get('smoking_status')
        self.stroke = data.get('stroke', 0)
        self.created_by = data.get('created_by')
        self.created_at = data.get('created_at', datetime.utcnow())
        self.updated_at = data.get('updated_at', datetime.utcnow())

    def to_dict(self):
        data = {
            'gender': self.gender,
            'age': self.age,
            'hypertension': self.hypertension,
            'heart_disease': self.heart_disease,
            'ever_married': self.ever_married,
            'work_type': self.work_type,
            'residence_type': self.residence_type,
            'avg_glucose_level': self.avg_glucose_level,
            'bmi': self.bmi,
            'smoking_status': self.smoking_status,
            'stroke': self.stroke,
            'created_by': self.created_by,
            'created_at': self.created_at,
            'updated_at': self.updated_at
        }
        if self.id:
            data['_id'] = ObjectId(self.id)
        return data

    @staticmethod
    def from_dict(data):
        return Patient(data)

class PatientManager:
    def __init__(self):
        self.collection = get_patients_collection()

    def create_patient(self, patient_data, user_id):
        patient = Patient(patient_data)
        patient.created_by = user_id
        result = self.collection.insert_one(patient.to_dict())
        patient.id = str(result.inserted_id)
        return patient

    def get_patient(self, patient_id):
        try:
            data = self.collection.find_one({'_id': ObjectId(patient_id)})
            return Patient.from_dict(data) if data else None
        except:
            return None

    def get_all_patients(self, user_id=None):
        query = {'created_by': user_id} if user_id else {}
        patients = self.collection.find(query).sort('created_at', -1)
        return [Patient.from_dict(patient) for patient in patients]

    def update_patient(self, patient_id, update_data):
        update_data['updated_at'] = datetime.utcnow()
        result = self.collection.update_one(
            {'_id': ObjectId(patient_id)},
            {'$set': update_data}
        )
        return result.modified_count > 0

    def delete_patient(self, patient_id):
        result = self.collection.delete_one({'_id': ObjectId(patient_id)})
        return result.deleted_count > 0

    def search_patients(self, query, user_id=None):
        search_query = {}
        if user_id:
            search_query['created_by'] = user_id
        
        if query.get('gender'):
            search_query['gender'] = query['gender']
        if query.get('work_type'):
            search_query['work_type'] = query['work_type']
        if query.get('residence_type'):
            search_query['residence_type'] = query['residence_type']
        if query.get('smoking_status'):
            search_query['smoking_status'] = query['smoking_status']
        
        patients = self.collection.find(search_query).sort('created_at', -1)
        return [Patient.from_dict(patient) for patient in patients]