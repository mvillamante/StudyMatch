from flask import Flask, render_template, redirect, url_for, session, request, jsonify, flash
from models import student_model as model

app = Flask(__name__)
app.secret_key = '31fee7608f3b67c15e8619d16a4bebaf' 

cluster_data_mapping = {
    '1': {'id': '0001', 'title': 'The High Achievers', 'description': 'This group shows strong overall academic performance, especially in exams related to goal objects and other materials. They tend to dedicate more study time to goal materials, and their efforts translate into high scores.'},
    '2': {'id': '0002', 'title': 'The Low-Performing Minimizers', 'description': 'This group generally exhibits lower study effort across all categories and consequently achieves low exam performance for both goal and related objects. They might be disengaged or struggling students.'},
    '3': {'id': '0003', 'title': 'The Relational Achievers', 'description': 'This group performs exceptionally well on exams related to other materials, suggesting good transferable skills or focused study on those areas. However, they significantly underperform on exams directly related to goal objects, possibly due to less focused study on those specific materials.'},
    '4': {'id': '0004', 'title': 'The Goal-Oriented Specialists', 'description': 'This group excels specifically in exams pertaining to goal objects, demonstrating effective learning in their primary study area. Conversely, their performance on related material exams is quite low, suggesting a highly focused approach that might neglect broader, related topics.'},
    '5': {'id': '0005', 'title': 'The Repetition-Driven Performer', 'description': 'This group relies heavily on repetition as their primary study strategy for goal materials, and this method seems to pay off with strong performance on goal object exams. Their success appears to be driven by persistent review.'},
    '6': {'id': '0006', 'title': 'The Broad Explorers', 'description': 'This group dedicates a substantial amount of time to studying materials related to goal objects. While their performance on goal object exams is good, their performance on related object exams is lower, which might suggest a focus on exploration or breadth of knowledge rather than strictly exam-driven learning for related topics.'}
}
input_display_labels = {
    'stg': 'Study Time for Goal Materials',
    'scg': 'Repetition for Goal Materials',
    'str': 'Study Time for Related Objects',
    'lpr': 'Exam Performance for Related Objects',
    'peg': 'Exam Performance for Goal Objects'
}

# route for default landing page
@app.route('/')
def index():
    return redirect(url_for('login_page'))

# user login
@app.route('/login', methods=['GET', 'POST'])
def login_page():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')

        if not username or not password:
            flash('Please enter both username and password.', 'error')
            return render_template('index.html')

        result = model.UserModel.login_user(username, password)


        if result and result['status'] == 'success':
            session['username'] = result['username']
            session['user_id'] = result['user_id']
            session['role'] = result['role']

            if result['role'] == 'student':
                session['student_id'] = result['student_id']
                return redirect(url_for('student_dashboard'))
            elif result['role'] == 'educator':
                session['educator_id'] = result['educator_id']
                return redirect(url_for('educator_dashboard'))
            else:
                return redirect(url_for('role_page'))
        else:
            message = result['message'] if result and 'message' in result else 'Invalid username or password.'
            flash(message, 'error')
            return render_template('index.html')
        
    return render_template('index.html')

# user logout
@app.route('/logout')
def logout():
    session.pop('username', None)
    session.pop('user_id', None)
    session.pop('role', None)
    session.pop('educator_id', None)
    session.pop('student_id', None)

    flash('You have been logged out successfully.', 'info')

    return redirect(url_for('login_page')) 

# registration of user 
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        role = request.form.get('role')
        username = request.form.get('username')
        password = request.form.get('password')
        fname = request.form.get('firstName')
        lname = request.form.get('lastName')

        if not all([role, username, password, fname, lname]):
            return jsonify({"status": "error", "message": "All fields are required."})

        user_registration_result = model.UserModel.register_user(username, password, role)

        if user_registration_result['status'] == 'success':
            user_id = user_registration_result['user_id']

            if role == 'educator':
                educator_id = request.form.get('educator_id') 
                if not educator_id:
                    return jsonify({"status": "error", "message": "Employee ID is required for educators."})
                role_registration_result = model.EducatorModel.register_educator(educator_id, user_id, fname, lname)
                specific_role_id = educator_id
            elif role == 'student':
                student_id = request.form.get('student_id') 
                if not student_id:
                    return jsonify({"status": "error", "message": "Student ID is required for students."})
                role_registration_result = model.StudentModel.register_student(student_id, user_id, fname, lname)
                specific_role_id = student_id
            else:
                return jsonify({"status": "error", "message": "Invalid role specified."})

            if role_registration_result['status'] == 'success':
                session['user_id'] = user_id
                session['role'] = role
                session['username'] = username

                if role == 'educator':
                    session['educator_id'] = specific_role_id
                elif role == 'student':
                    session['student_id'] = specific_role_id

                return jsonify({"status": "success", "message": "Registration successful!", "redirect": url_for(f'{role}_dashboard')})
            else:
                return jsonify(role_registration_result)
        else:
            return jsonify(user_registration_result)

    return render_template('role.html')


# student dashboard
@app.route('/student_dashboard')
def student_dashboard():
    if 'role' in session and session['role'] == 'student':
        return render_template('student_dashboard.html', user_id=session['user_id'])
    else:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))
    
# recommendations
@app.route('/recommendations')
def recommendations():
    if 'role' in session and session['role'] == 'student':
        return render_template('recommendations.html', user_id=session['user_id'])
    else:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))

# get student recommendation when clustering is completed
@app.route('/student/recommendation/<int:class_id>/<int:cluster_id>')
def student_recommendation_page(class_id, cluster_id):
    if session.get('role') != 'student':
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))

    student_id = session.get('student_id')
    if not student_id:
        flash('Student ID not found in session.', 'error')
        return redirect(url_for('login_page'))
    
    performance_data_result = model.StudentModel.get_student_performance(student_id, class_id)
    if performance_data_result['status'] != 'success':
        flash(performance_data_result['message'], 'error')
        return redirect(url_for('student_dashboard'))
    
    performance_data = performance_data_result['data']
    
    cluster_info = cluster_data_mapping.get(str(cluster_id))
    if not cluster_info:
        flash('Cluster information not found.', 'error')
        return redirect(url_for('student_dashboard'))

    return render_template(
        'recommendation.html',
        cluster_title=cluster_info['title'],
        cluster_description=cluster_info['description'],
        summary_inputs={
            'stg': performance_data.get('stg'),
            'scg': performance_data.get('scg'),
            'str': performance_data.get('str'),
            'lpr': performance_data.get('lpr'),
            'peg': performance_data.get('peg'),
        },
        input_labels=input_display_labels,
        cluster_id_for_image=str(cluster_id).zfill(4)
    )

# get input
@app.route('/get_input')
def get_input():
    if 'role' in session and session['role'] == 'student':
        return render_template('get_input.html', user_id=session['user_id'])
    else:
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))


# to join a class
@app.route('/api/student/join_class', methods=['POST'])
def api_join_class():
    student_id = session['student_id']
    data = request.json
    join_code = data.get('join_code')

    if not join_code:
        return jsonify({"status": "error", "message": "Join code is required."}), 400

    result = model.StudentModel.join_class(student_id, join_code)
    return jsonify(result)

# educator dashboard 
@app.route('/educator_dashboard')
def educator_dashboard():
    if 'user_id' not in session or session['role'] != 'educator':
        return redirect(url_for('login_page'))
    
    return render_template('educator_dashboard.html')

# to create a class
@app.route('/api/class/create', methods=['POST'])
def api_create_class():
    educator_id = session.get('educator_id')
    
    if not educator_id:
        return jsonify({"status": "error", "message": "Unauthorized or session expired."}), 401

    data = request.get_json()
    className = data.get('className')
    classDescription = data.get('classDescription')

    if not className:
        return jsonify({"status": "error", "message": "Class Name is required."}), 400

    result = model.ClassModel.create_class(educator_id, className, classDescription)

    if result['status'] == 'success':
        return jsonify({"status": "success", "message": "Class created successfully.", "join_code": result['join_code']})
    else:
        return jsonify(result), 500
    
# get educator classes
@app.route('/api/educator/classes', methods=['GET'])
def api_get_educator_classes():
    educator_id = session.get('educator_id')

    if not educator_id:
        return jsonify({"status": "error", "message": "Unauthorized or session expired."}), 401

    result = model.ClassModel.get_educator_classes(educator_id)

    if result['status'] == 'success':
        return jsonify({"status": "success", "classes": result['data']})
    else:
        return jsonify(result), 500

# get student classes
@app.route('/api/student/classes', methods=['GET'])
def get_student_classes():
    student_id = session.get('student_id')

    if not student_id:
        return jsonify({"status": "error", "message": "Unauthorized"}), 401
    
    result = model.StudentModel.get_student_enrolled_classes(student_id)

    return jsonify(result)

# get class name for get input
@app.route('/student/class/<int:class_id>')
def student_class_page(class_id):
    if session.get('role') != 'student':
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))
    
    class_details_result = model.ClassModel.get_class_details(class_id)
    if class_details_result['status'] != 'success':
        flash(class_details_result['message'], 'error')
        return redirect(url_for('student_dashboard'))

    class_data = class_details_result['data']

    return render_template(
        'get_input.html',
        class_id=class_id, 
        class_data=class_data
    )

# get class data per subject
@app.route('/educator/class/<int:class_id>')
def educator_class_page(class_id):
    if session.get('role') != 'educator':
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))
    
    search_term = request.args.get('search')
    
    class_details_result = model.ClassModel.get_class_details(class_id)
    if class_details_result['status'] != 'success':
        flash(class_details_result['message'], 'error')
        return redirect(url_for('educator_dashboard'))
    
    class_data = class_details_result['data']
    
    students_in_class_result = model.ClassModel.get_students_in_class_by_id(class_id, search_term)
    if students_in_class_result['status'] != 'success':
        flash(students_in_class_result['message'], 'error')
        return redirect(url_for('educator_dashboard'))

    students_list = students_in_class_result['data']

    stats = {}
    stats['total_students'] = len(students_list)
    stats['clustered_students'] = sum(1 for s in students_list if s.get('cluster_id'))

    return render_template(
        'student_list.html',
        class_id=class_id, 
        class_data=class_data,
        students=students_list,
        search_term=search_term,
        stats=stats
    )


@app.route('/predict_cluster', methods=['POST'])
def predict_student_cluster():
    if session.get('role') != 'student':
        flash('Unauthorized access.', 'error')
        return redirect(url_for('login_page'))
    
    student_id = session.get('student_id')
    if not student_id:
        flash('Student ID not found in session.', 'error')
        return redirect(url_for('login_page'))
    
    class_id = request.form.get('class_id')
    if not class_id:
        flash('Class ID is missing.', 'error')
        return redirect(url_for('student_dashboard'))
    
    try:
        stg = float(request.form.get('stg'))
        scg = float(request.form.get('scg'))
        str_val = float(request.form.get('str'))
        lpr = float(request.form.get('lpr'))
        peg = float(request.form.get('peg'))

    except (TypeError, ValueError) as e:
        print(f"Error parsing form data: {e}")
        flash("Invalid input. Please enter numeric values only.", 'error')
        return redirect(url_for('student_dashboard'))
    
    input_features = [stg, scg, str_val, lpr, peg]

    cluster_label = model.ClusterModel.predict_cluster(input_features)

    if cluster_label is not None:
        predicted_cluster_id = int(cluster_label)

        save_result = model.StudentModel.save_student_cluster(
            student_id, class_id, stg, scg, str_val, lpr, peg, predicted_cluster_id
        )

        if save_result['status'] != 'success':
            flash(f"An error occurred while saving your data: {save_result['message']}", 'error')
            return redirect(url_for('student_dashboard'))
        
        cluster_info_result = model.StudentModel.get_cluster_details(predicted_cluster_id)

        if cluster_info_result['status'] == 'success':
            cluster_info = cluster_info_result['data']
            
            summary_inputs = {
                'stg': stg,
                'scg': scg,
                'str': str_val,
                'lpr': lpr,
                'peg': peg
            }

            padded_id = str(predicted_cluster_id).zfill(4)

            return render_template('recommendation.html',
                                   cluster_title=cluster_info['clusterTitle'],
                                   cluster_description=cluster_info['clusterDescription'],
                                   summary_inputs=summary_inputs,
                                   input_labels=input_display_labels,
                                   cluster_id_for_image=padded_id
                                  )
        else:
            flash(f"An error occurred: Predicted cluster details not found for ID {cluster_label}.", 'error')
            return redirect(url_for('student_dashboard'))
    else: 
        flash("Failed to predict cluster. Please try again later.", 'error')
        return redirect(url_for('student_dashboard'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)