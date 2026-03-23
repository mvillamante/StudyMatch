import mysql.connector
import pathlib
from werkzeug.security import check_password_hash, generate_password_hash 
import random
import string
import numpy as np
import sys
import pickle
import os

model_filename = 'finalModel.pkl'
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, model_filename)

try:
    from .MyConnection import MyConnection
except ImportError:
    sys.path.append("C:/xampp/htdocs/IT140P/model")
    from MyConnection import MyConnection

try:
    mydb = MyConnection("localhost", "root", "", "studymatch_db").connect()
    print("Database connection established successfully.")
except mysql.connector.Error as err:
    print(f"Error connecting to database: {err}")
    mydb = None

class UserModel:
    # To login as user
    def login_user(username, password):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql = """
            SELECT 
                u.user_id, 
                u.username, 
                u.password_hash, 
                u.role,
                e.educator_id,  
                s.student_id    
            FROM users u
            LEFT JOIN educators e ON u.user_id = e.user_id
            LEFT JOIN students s ON u.user_id = s.user_id
            WHERE u.username = %s
            """
            cursor.execute(sql, (username,))
            user = cursor.fetchone()
            cursor.close()

            if user and check_password_hash(user['password_hash'], password):
                print("Password match!")
                result = {
                    "status": "success",
                    "username": user['username'],
                    "user_id": user['user_id'],
                    "role": user['role']
                }

                if user['educator_id']:
                    result['educator_id'] = user['educator_id']

                if user['student_id']:
                    result['student_id'] = user['student_id']

                return result
            else:
                print("Password mismatch.")
                return {"status": "error", "message": "Invalid username or password."}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}
        
    # Register user
    def register_user(username, password, role):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()
            hashed_password = generate_password_hash(password, method='scrypt')
            sql = "INSERT INTO users (username, password_hash, role) VALUES (%s, %s, %s)"
            cursor.execute(sql, (username, hashed_password, role))
            mydb.commit()
            user_id = cursor.lastrowid 
            cursor.close()
            return {"status": "success", "user_id": user_id, "message": "User registered successfully."}
        except mysql.connector.Error as err:
            mydb.rollback()
            if "Duplicate entry" in str(err) and "username" in str(err):
                return {"status": "error", "message": "Username already exists."}
            return {"status": "error", "message": str(err)}

class EducatorModel:
    # To register as an educator
    def register_educator(educator_id, user_id, fname, lname):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()
            sql = "INSERT INTO educators (educator_id, user_id, fname, lname) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (educator_id, user_id, fname, lname))
            mydb.commit()
            cursor.close()
            return {"status": "success", "message": "Educator registered successfully."}
        except mysql.connector.Error as err:
            mydb.rollback()
            if "Duplicate entry" in str(err):
                if "educator_id" in str(err):
                    return {"status": "error", "message": "Employee ID already exists."}
            return {"status": "error", "message": str(err)}

class StudentModel:
    # To register as a student
    def register_student(student_id, user_id, fname, lname):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()
            sql = "INSERT INTO students (student_id, user_id, fname, lname) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (student_id, user_id, fname, lname))
            mydb.commit()
            cursor.close()
            return {"status": "success", "message": "Student registered successfully."}
        except mysql.connector.Error as err:
            mydb.rollback()
            if "Duplicate entry" in str(err):
                if "student" in str(err): 
                    return {"status": "error", "message": "Student ID already exists."}
            return {"status": "error", "message": str(err)}

    # To join a class
    def join_class(student_id, join_code):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql_class = "SELECT class_id, className FROM classes WHERE join_code = %s"
            cursor.execute(sql_class, (join_code,))
            class_info = cursor.fetchone()

            if not class_info:
                cursor.close()
                return {"status": "error", "message": "Invalid Join Code."}

            class_id = class_info['class_id']
            class_name = class_info['className']

            sql_check_enrollment = "SELECT * FROM enrollments WHERE student_id = %s AND class_id = %s"
            cursor.execute(sql_check_enrollment, (student_id, class_id))
            if cursor.fetchone():
                cursor.close()
                return {"status": "error", "message": f"You are already enrolled in {class_name}."}

            sql_enroll = "INSERT INTO enrollments (student_id, class_id) VALUES (%s, %s)"
            cursor.execute(sql_enroll, (student_id, class_id))
            mydb.commit()
            cursor.close()
            return {"status": "success", "message": f"Successfully joined class: {class_name}."}
        except mysql.connector.Error as err:
            mydb.rollback()
            return {"status": "error", "message": str(err)}

    # Add student performance (cluster input) for student
    def add_student_performance(student_id, class_id, stg, scg, str_val, lpr, peg):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()
            sql_check = "SELECT studentPerformance_id FROM student_performance WHERE student_id = %s AND class_id = %s"
            cursor.execute(sql_check, (student_id, class_id))
            existing_record = cursor.fetchone()

            if existing_record:
                sql = "UPDATE student_performance SET stg=%s, scg=%s, str=%s, lpr=%s, peg=%s WHERE studentPerformance_id=%s"
                cursor.execute(sql, (stg, scg, str_val, lpr, peg, existing_record[0]))
                message = "Performance data updated successfully." 
            else:
                sql = "INSERT INTO student_performance (student_id, class_id, stg, scg, str, lpr, peg) VALUES (%s, %s, %s, %s, %s, %s, %s)"
                cursor.execute(sql, (student_id, class_id, stg, scg, str_val, lpr, peg)) 
                message = "Performance data added successfully."

            mydb.commit()
            cursor.close()
            return {"status": "success", "message": message}
        except mysql.connector.Error as err:
            mydb.rollback()
            return {"status": "error", "message": str(err)}

    # Get cluster number
    def get_student_performance(student_id, class_id):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql = "SELECT stg, scg, str, lpr, peg FROM student_performance WHERE student_id = %s AND class_id = %s"
            cursor.execute(sql, (student_id, class_id))
            performance_data = cursor.fetchone()
            cursor.close()
            if performance_data:
                return {"status": "success", "data": performance_data}
            else:
                return {"status": "error", "message": "No performance data found for this class."}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}

    # Get enrolled classes for students
    def get_student_enrolled_classes(student_id):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql = """
                SELECT c.class_id, c.className AS class_name, c.classDescription AS description, c.join_code,
                        cl.cluster_id, cl.clusterTitle AS cluster_title, cl.clusterDescription AS cluster_description
                FROM enrollments e
                JOIN classes c ON e.class_id = c.class_id
                LEFT JOIN clusters cl ON e.cluster_id = cl.cluster_id
                WHERE e.student_id = %s
            """
            cursor.execute(sql, (student_id,))
            classes = cursor.fetchall()
            cursor.close()
            return {"status": "success", "data": classes}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}

    # Update cluster per class
    def update_student_cluster_in_enrollment(student_id, class_id, cluster_id):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()
            sql = "UPDATE enrollments SET cluster_id = %s WHERE student_id = %s AND class_id = %s"
            cursor.execute(sql, (cluster_id, student_id, class_id))
            mydb.commit()
            cursor.close()
            return {"status": "success", "message": "Student cluster updated in enrollment."}
        except mysql.connector.Error as err:
            mydb.rollback()
            return {"status": "error", "message": str(err)}

    @classmethod
    def get_cluster_details(cls, cluster_id):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql = "SELECT cluster_id, clusterTitle, clusterDescription FROM clusters WHERE cluster_id = %s"
            cursor.execute(sql, (cluster_id,))
            cluster_info = cursor.fetchone()
            cursor.close()
            if cluster_info:
                return {"status": "success", "data": cluster_info}
            else:
                return {"status": "error", "message": f"Cluster with ID {cluster_id} not found."}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}
        
    @classmethod
    def save_student_cluster(cls, student_id, class_id, stg, scg, str_val, lpr, peg, predicted_cluster):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()

            performance_result = StudentModel.add_student_performance(student_id, class_id, stg, scg, str_val, lpr, peg)
            if performance_result['status'] != 'success':
                return performance_result
        
            sql_check = "SELECT studentPerformance_id from student_performance WHERE student_id = %s AND class_id = %s"
            cursor.execute(sql_check, (student_id, class_id))
            existing_record = cursor.fetchone()

            if not existing_record:
                sql_perf = "INSERT INTO student_performance (student_id, class_id, stg, scg, str, lpr, peg) VALUES (%s, %s, %s, %s, %s, %s, %s)"
                cursor.execute(sql_perf, (student_id, class_id, stg, scg, str_val, lpr, peg))

            sql_enroll = "UPDATE enrollments SET cluster_id = %s WHERE student_id = %s AND class_id = %s"
            cursor.execute(sql_enroll, (predicted_cluster, student_id, class_id))

            mydb.commit()
            cursor.close()
            return {"status": "success", "message": "Student performance and cluster saved successfully."}
        except mysql.connector.Error as err:
            mydb.rollback()
            return {"status": "error", "message": str(err)}
        
class ClassModel:
    # To generate a joining code
    def generate_code():
        if not mydb:
            return None
        attempts = 0
        max_attempts = 100
        while attempts < max_attempts:
            code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=6))
            cursor = mydb.cursor()
            sql = "SELECT class_id FROM classes WHERE join_code = %s"
            cursor.execute(sql, (code,))
            if not cursor.fetchone():
                cursor.close()
                return code
            cursor.close()
            attempts += 1
        return None

    # To create a class
    def create_class(educator_id, className, classDescription):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor()
            join_code = ClassModel.generate_code()
            if not join_code:
                return {"status": "error", "message": "Failed to generate unique join code."}

            sql = "INSERT INTO classes (educator_id, className, classDescription, join_code) VALUES (%s, %s, %s, %s)"
            cursor.execute(sql, (educator_id, className, classDescription, join_code))
            mydb.commit()
            class_id = cursor.lastrowid
            cursor.close()
            return {"status": "success", "message": "Class created successfully.", "class_id": class_id, "join_code": join_code}
        except mysql.connector.Error as err:
            mydb.rollback()
            return {"status": "error", "message": str(err)}

    # Get a single class
    def get_class_details(class_id):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True) 
            sql_class = "SELECT className AS name, classDescription AS description FROM classes WHERE class_id = %s"
            cursor.execute(sql_class, (class_id,))
            class_details = cursor.fetchone()
            cursor.close()
            return {"status": "success", "data": class_details}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}
        
    # Get all educator classes
    def get_educator_classes(educator_id):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql = """
                SELECT c.class_id, c.className AS name, c.classDescription AS description, c.join_code,
                         COUNT(e.student_id) AS student_count
                FROM classes c
                LEFT JOIN enrollments e ON c.class_id = e.class_id
                WHERE c.educator_id = %s
                GROUP BY c.class_id, c.className, c.classDescription, c.join_code
                ORDER BY c.class_id DESC
            """
            cursor.execute(sql, (educator_id,))
            classes = cursor.fetchall()
            cursor.close()
            return {"status": "success", "data": classes}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}

    # To get students in class per educator
    def get_students_in_class_by_id(class_id, search_term=None):
        if not mydb:
            return {"status": "error", "message": "Database not connected."}
        try:
            cursor = mydb.cursor(dictionary=True)
            sql = """
                SELECT s.student_id, s.fname AS first_name, s.lname AS last_name,
                    e.cluster_id, cl.clusterTitle AS cluster_title, cl.clusterDescription AS cluster_description,
                    sp.stg AS stg, sp.scg AS scg, sp.str AS str, sp.lpr AS lpr, sp.peg AS peg
                FROM students s
                JOIN enrollments e ON s.student_id = e.student_id
                JOIN classes c ON e.class_id = c.class_id
                LEFT JOIN clusters cl ON e.cluster_id = cl.cluster_id
                -- CORRECTED: Join on both student_id AND class_id
                LEFT JOIN student_performance sp ON s.student_id = sp.student_id AND sp.class_id = c.class_id
                WHERE c.class_id = %s
            """
            params = [class_id]

            if search_term:
                search_term_like = f"%{search_term.lower()}%"
                sql += """
                    AND (LOWER(s.fname) LIKE %s 
                        OR LOWER(s.lname) LIKE %s 
                        OR LOWER(s.student_id) LIKE %s
                        OR LOWER(cl.clusterTitle) LIKE %s)
                """
                params.extend([search_term_like, search_term_like, search_term_like, search_term_like])

            sql += " ORDER BY s.lname, s.fname"
            cursor.execute(sql, tuple(params))
            students = cursor.fetchall()
            cursor.close()
            return {"status": "success", "data": students}
        except mysql.connector.Error as err:
            return {"status": "error", "message": str(err)}

class ClusterModel:
    _clustering_model = None

    @classmethod
    def load_model(cls):
        if cls._clustering_model is None:
            try:
                if os.path.exists(MODEL_PATH):
                    with open(MODEL_PATH, 'rb') as file:
                        cls._clustering_model = pickle.load(file)
                    print(f"Model '{model_filename}' loaded successfully.")
                else:
                    print(f"Error: Model not found.")
            except Exception as e:
                print(f"Error loading model: {e}")
                cls._clustering_model = None
                raise
        return cls._clustering_model
    
    @classmethod
    def predict_cluster(cls, feature_list):
        try:
            model_instance = cls.load_model()
            if model_instance:
                features_to_predict = np.array([feature_list])
                prediction = model_instance.predict(features_to_predict)
                
                predicted_label = prediction[0]
                return predicted_label
            else:
                print("Prediction failed: Model not loaded.")
                return None
        except Exception as e:
            print(f"Prediction error: {e}")
            return None


