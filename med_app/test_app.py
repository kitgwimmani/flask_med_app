import unittest
import json
from app import app, patient_manager
from auth import User

class TestPatientManagementSystem(unittest.TestCase):
    
    def setUp(self):
        """Set up test client before each test"""
        self.app = app
        self.app.config['TESTING'] = True
        self.app.config['WTF_CSRF_ENABLED'] = False
        self.client = self.app.test_client()
        
        # Test user data
        self.test_user = {
            'username': 'testuser',
            'email': 'test@example.com', 
            'password': 'testpassword123'
        }
        
        # Test patient data
        self.test_patient_data = {
            'gender': 'Male',
            'age': 45,
            'hypertension': 1,
            'heart_disease': 0,
            'ever_married': 'Yes',
            'work_type': 'Private',
            'residence_type': 'Urban',
            'avg_glucose_level': 105.5,
            'bmi': 26.5,
            'smoking_status': 'Formerly smoked',
            'stroke': 0
        }

    def create_test_user(self):
        """Helper method to create a test user"""
        return User.create(
            self.test_user['username'],
            self.test_user['email'], 
            self.test_user['password']
        )

    def login(self, username=None, password=None):
        """Helper method to login"""
        return self.client.post('/login', data=dict(
            username=username or self.test_user['username'],
            password=password or self.test_user['password']
        ), follow_redirects=True)

    def logout(self):
        """Helper method to logout"""
        return self.client.get('/logout', follow_redirects=True)

    def create_test_patient(self, user_id=1):
        """Helper method to create a test patient"""
        return patient_manager.create_patient(self.test_patient_data, user_id)

    # Authentication Tests
    def test_user_registration(self):
        """Test user registration works"""
        response = self.client.post('/register', data=dict(
            username='newuser',
            email='new@example.com',
            password='newpassword123'
        ), follow_redirects=True)
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Registration successful', response.data)

    def test_user_login(self):
        """Test user login works"""
        self.create_test_user()
        response = self.login()
        
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Dashboard', response.data)

    def test_user_logout(self):
        """Test user logout works"""
        self.create_test_user()
        self.login()
        response = self.logout()
        
        self.assertIn(b'You have been logged out', response.data)

    # Dashboard Tests (Simple Version)
    def test_dashboard_requires_login(self):
        """Test dashboard requires authentication"""
        response = self.client.get('/dashboard', follow_redirects=True)
        self.assertIn(b'Login', response.data)

    def test_dashboard_content(self):
        """Test dashboard shows basic content"""
        self.create_test_user()
        self.login()
        
        response = self.client.get('/dashboard')
        
        # Check for basic dashboard content
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'<h1>Dashboard</h1>', response.data)
        self.assertIn(b'Welcome to the Patient Management System', response.data)
        self.assertIn(b'Patient Records', response.data)
        self.assertIn(b'View Patients', response.data)

    # Patient Routes Tests
    def test_patients_route_requires_login(self):
        """Test patients route requires authentication"""
        response = self.client.get('/patients', follow_redirects=True)
        self.assertIn(b'Login', response.data)

    def test_patients_route_accessible(self):
        """Test patients route works when logged in"""
        self.create_test_user()
        self.login()
        
        response = self.client.get('/patients')
        self.assertEqual(response.status_code, 200)
        self.assertIn(b'Patient Management', response.data)

    # Patient API Tests
    def test_create_patient_via_api(self):
        """Test creating a patient via API"""
        self.create_test_user()
        self.login()
        
        response = self.client.post('/api/patients', 
            data=json.dumps(self.test_patient_data),
            content_type='application/json'
        )
        
        self.assertEqual(response.status_code, 201)
        data = json.loads(response.data)
        self.assertIn('message', data)
        self.assertIn('patient', data)

    def test_get_patients_via_api(self):
        """Test getting patients via API"""
        self.create_test_user()
        self.login()
        
        response = self.client.get('/api/patients')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIsInstance(data, list)

    def test_delete_patient_via_api(self):
        """Test deleting a patient via API"""
        self.create_test_user()
        self.login()
        
        # First create a patient
        patient = self.create_test_patient(1)
        
        response = self.client.delete(f'/api/patients/{patient.id}')
        self.assertEqual(response.status_code, 200)
        
        data = json.loads(response.data)
        self.assertIn('message', data)

    # Patient Model Tests
    def test_patient_creation(self):
        """Test patient model creation"""
        patient = patient_manager.create_patient(self.test_patient_data, 1)
        
        self.assertIsNotNone(patient.id)
        self.assertEqual(patient.gender, 'Male')
        self.assertEqual(patient.age, 45)
        self.assertEqual(patient.created_by, 1)

    def test_get_patient(self):
        """Test retrieving a patient"""
        created_patient = self.create_test_patient()
        retrieved_patient = patient_manager.get_patient(created_patient.id)
        
        self.assertIsNotNone(retrieved_patient)
        self.assertEqual(retrieved_patient.gender, 'Male')

    def test_update_patient(self):
        """Test updating a patient"""
        patient = self.create_test_patient()
        update_data = {'age': 50, 'bmi': 28.0}
        
        success = patient_manager.update_patient(patient.id, update_data)
        self.assertTrue(success)

    def test_delete_patient(self):
        """Test deleting a patient"""
        patient = self.create_test_patient()
        
        success = patient_manager.delete_patient(patient.id)
        self.assertTrue(success)

    # Navigation Tests
    def test_navigation_links(self):
        """Test that navigation works correctly"""
        self.create_test_user()
        self.login()
        
        # Test dashboard link
        response = self.client.get('/dashboard')
        self.assertIn(b'href="/patients"', response.data)  # Patients link in dashboard
        
        # Test patients page
        response = self.client.get('/patients')
        self.assertIn(b'Patient Management', response.data)

    # Error Handling Tests
    def test_invalid_login(self):
        """Test invalid login handling"""
        self.create_test_user()
        response = self.login(password='wrongpassword')
        self.assertIn(b'Invalid username or password', response.data)

    def test_duplicate_registration(self):
        """Test duplicate username registration"""
        self.create_test_user()
        
        response = self.client.post('/register', data=dict(
            username='testuser',  # Same username
            email='different@example.com',
            password='password123'
        ), follow_redirects=True)
        
        self.assertIn(b'Username or email already exists', response.data)

    def test_nonexistent_route(self):
        """Test 404 for nonexistent routes"""
        self.create_test_user()
        self.login()
        
        response = self.client.get('/nonexistent-route')
        self.assertEqual(response.status_code, 404)

    # Security Tests
    def test_api_access_without_auth(self):
        """Test API endpoints require authentication"""
        response = self.client.get('/api/patients')
        self.assertEqual(response.status_code, 401)  # Unauthorized

    def test_user_session_persistence(self):
        """Test user session works correctly"""
        self.create_test_user()
        
        # Login
        self.login()
        
        # Access protected route
        response = self.client.get('/dashboard')
        self.assertEqual(response.status_code, 200)
        
        # Logout
        self.logout()
        
        # Try to access protected route again
        response = self.client.get('/dashboard', follow_redirects=True)
        self.assertIn(b'Login', response.data)

if __name__ == '__main__':
    # Run tests with verbose output
    unittest.main(verbosity=2)