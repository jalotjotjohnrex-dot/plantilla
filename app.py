import os
from dotenv import load_dotenv # type: ignore
from flask import Flask, render_template, request, redirect, url_for, session, flash # type: ignore
from database import get_db_connection # type: ignore
from datetime import date, datetime

# Load environment variables from .env file
load_dotenv()

app = Flask(__name__)
# Uses the secret key from .env, or a default if not found
app.secret_key = os.getenv('SECRET_KEY', 'lgu_boac_2026_secret')

# ---------------- NOTIFICATION SYSTEM ----------------
system_notifications = [
    {
        "user": "System", 
        "action": "Startup", 
        "target": "Plantilla 2026", 
        "details": "System initialized for Municipal Government of Boac.", 
        "time": "Today", 
        "status": "info"
    }
]

milestones_list = []

def add_notification(user, action, target, details, status="info"):
    new_log = {
        "user": user,
        "action": action,
        "target": target,
        "details": details,
        "time": datetime.now().strftime("%I:%M %p"),
        "status": status 
    }
    system_notifications.insert(0, new_log)
    if len(system_notifications) > 50:
        system_notifications.pop()

@app.route('/notifications')
def notifications():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    return render_template('notifications.html', 
                          activity=system_notifications, 
                          milestones=milestones_list, 
                          unread_count=len(system_notifications),
                          current_time=datetime.now().strftime("%I:%M %p"))

# ---------------- AGE CALCULATION ----------------
def calculate_age(birthdate):
    if not birthdate:
        return "N/A"
    today = date.today()
    try:
        age = today.year - birthdate.year - ((today.month, today.day) < (birthdate.month, birthdate.day))
        return age
    except:
        return "N/A"

# ---------------- REAL-TIME BIRTHDAY CHECK ----------------
def is_birthday_today(birthdate):
    if not birthdate:
        return False
    today = datetime.now()
    return today.month == birthdate.month and today.day == birthdate.day

# ---------------- LOYALTY CALCULATION ----------------
def calculate_loyalty(appt_date):
    if not appt_date:
        return {"years": 0, "is_milestone": False, "is_milestone_year": False}
    
    today = date.today()
    
    try:
        years = today.year - appt_date.year - ((today.month, today.day) < (appt_date.month, appt_date.day))
        target_milestones = [5, 10, 15, 20, 25, 30, 35, 40]
        is_milestone_year = (years in target_milestones)
        is_anniversary_day = (today.month == appt_date.month and today.day == appt_date.day)
        
        return {
            "years": max(0, years), 
            "is_milestone": is_anniversary_day and is_milestone_year,
            "is_milestone_year": is_milestone_year
        }
    except:
        return {"years": 0, "is_milestone": False, "is_milestone_year": False}

# ---------------- LOGIN ----------------
@app.route('/')
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = request.form.get('username')
        pw = request.form.get('password')
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT * FROM admins WHERE username = %s AND password = %s", (user, pw))
        admin = cursor.fetchone()
        conn.close()
        if admin:
            session['logged_in'] = True
            session['username'] = user
            session['alerts_shown'] = False 
            add_notification(user, "Login", "System Session", f"User {user} logged into the portal.", "success")
            return redirect(url_for('dashboard'))
        flash('Invalid username or password.', 'danger')
    return render_template('login.html')

# ---------------- DASHBOARD ----------------
@app.route('/dashboard')
def dashboard():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT COUNT(*) as total FROM employees")
    total = cursor.fetchone()['total']
    cursor.execute("SELECT COUNT(*) as active_count FROM employees WHERE is_active = 1")
    active_count = cursor.fetchone()['active_count']
    cursor.execute("SELECT COUNT(*) as inactive_count FROM employees WHERE is_active = 0")
    inactive_count = cursor.fetchone()['inactive_count']
    cursor.execute("SELECT status, COUNT(*) as count FROM employees WHERE is_active = 1 GROUP BY status")
    status_counts = cursor.fetchall()
    
    # Get job order count
    cursor.execute("SELECT COUNT(*) AS job_order_count FROM job_orders WHERE is_active = 1")
    result = cursor.fetchone()
    # dictionary cursor returns {'job_order_count': <number>}
    if result and result.get('job_order_count') is not None:
        job_order_count = result['job_order_count']
    else:
        job_order_count = 0

    conn.close()

    return render_template('dashboard.html', 
                         total=total, 
                         active_count=active_count, 
                         inactive_count=inactive_count, 
                         status_counts=status_counts, 
                         job_order_count=job_order_count,
                         current_year=datetime.now().year)

# ---------------- EMPLOYEES ----------------
@app.route('/employees')
def employees():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
        
    search = request.args.get('search', '').strip().lower()
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    month_map = {
        'january': 1, 'february': 2, 'march': 3, 'april': 4, 'may': 5, 'june': 6,
        'july': 7, 'august': 8, 'september': 9, 'october': 10, 'november': 11, 'december': 12
    }

    # Initialize data variable
    data = []
    
    if search:
        if search == 'inactive':
            cursor.execute("SELECT * FROM employees WHERE is_active = 0 ORDER BY item_no_new ASC")
            data = cursor.fetchall()
        elif search.startswith('sl'):
            val = search.replace("sl", "").strip()
            if val.isdigit():
                cursor.execute("SELECT * FROM employees WHERE step_increment = %s ORDER BY item_no_new ASC", (val,))
            else:
                cursor.execute("SELECT * FROM employees ORDER BY item_no_new ASC")
            data = cursor.fetchall()
        elif search in ['male', 'female', 'm', 'f']:
            gender_search = 'male' if search == 'm' else 'female' if search == 'f' else search
            gender_short = gender_search[0].upper() 
            cursor.execute("SELECT * FROM employees WHERE (LOWER(gender) = %s OR gender = %s) AND is_active = 1 ORDER BY item_no_new ASC", (gender_search, gender_short))
            data = cursor.fetchall()
        elif search.isdigit():
            current_yr = datetime.now().year
            query = f"SELECT * FROM employees WHERE (({current_yr} - YEAR(date_of_birth)) = %s) OR item_no_new LIKE %s OR salary_grade LIKE %s ORDER BY item_no_new ASC"
            search_param = f"%{search}%"
            cursor.execute(query, (search, search_param, search_param))
            data = cursor.fetchall()
        elif "sg" in search:
            val = search.replace("sg", "").strip()
            cursor.execute("SELECT * FROM employees WHERE salary_grade = %s ORDER BY item_no_new ASC", (val,))
            data = cursor.fetchall()
        elif search in month_map:
            cursor.execute("SELECT * FROM employees WHERE MONTH(date_of_birth) = %s ORDER BY item_no_new ASC", (month_map[search],))
            data = cursor.fetchall()
        else:
            # --- ENHANCED UNIVERSAL MULTI-FILTER LOGIC ---
            words = search.split()
            roman_map = {'1':'I', '2':'II', '3':'III', '4':'IV', '5':'V', '6':'VI', '7':'VII', '8':'VIII', '9':'IX', '10':'X'}
            
            # Start with all active employees
            query = "SELECT * FROM employees WHERE is_active = 1"
            params = []
            
            # Track special filters for post-processing
            special_filters: dict = {
                'gender': None,
                'status': None,
                'loyalty_years': None,
                'age': None,
                'salary_grade': None,
                'step_increment': None,
                'level': None,
                'birth_month': None,
                'position_level': None,
                'search_terms': []  # For general text search
            }
            
            i = 0
            while i < len(words):
                word = words[i]
                processed = False
                
                # 1. Gender Filter (male, female, m, f)
                if word in ['male', 'female', 'm', 'f']:
                    g_long = 'male' if word == 'm' else 'female' if word == 'f' else word
                    g_short = g_long[0].upper()
                    special_filters['gender'] = (g_long, g_short)
                    processed = True
                
                # 2. Status Filter
                elif word in ['co-term', 'coterm', 'permanent', 'elective', 'casual']:
                    if 'term' in word:
                        special_filters['status'] = 'CO-TERM'
                    else:
                        special_filters['status'] = word.upper()
                    processed = True
                
                # 3. Loyalty Years Filter
                elif word == 'loyalty' and (i + 1 < len(words)):
                    next_word = words[i + 1]
                    if next_word.isdigit():
                        special_filters['loyalty_years'] = int(next_word)
                        i += 1  # Skip next word
                        processed = True
                
                # 4. Age Filter
                elif word == 'age' and (i + 1 < len(words)):
                    next_word = words[i + 1]
                    if next_word.isdigit():
                        special_filters['age'] = int(next_word)
                        i += 1  # Skip next word
                        processed = True
                
                # 5. Salary Grade Filter (sgX or just number)
                elif word.startswith('sg') and len(word) > 2:
                    sg_val = word[2:]
                    if sg_val.isdigit():
                        special_filters['salary_grade'] = sg_val
                        processed = True
                elif word.isdigit() and len(word) <= 2:  # Potential salary grade
                    # Check if it's likely a salary grade (1-33)
                    if 1 <= int(word) <= 33:
                        special_filters['salary_grade'] = word
                        processed = True
                
                # 6. Step Increment Filter (slX or step X)
                elif word.startswith('sl') and len(word) > 2:
                    sl_val = word[2:]
                    if sl_val.isdigit():
                        special_filters['step_increment'] = sl_val
                        processed = True
                elif word == 'step' and (i + 1 < len(words)):
                    next_word = words[i + 1]
                    if next_word.isdigit():
                        special_filters['step_increment'] = next_word
                        i += 1  # Skip next word
                        processed = True
                
                # 6B. Level Filter (level X)
                elif word == 'level' and (i + 1 < len(words)):
                    next_word = words[i + 1]
                    if next_word.isdigit():
                        # Convert number to ordinal suffix (1->1st, 2->2nd, 3->3rd, 4->4th)
                        num = int(next_word)
                        if num == 1:
                            ordinal = "1st"
                        elif num == 2:
                            ordinal = "2nd"
                        elif num == 3:
                            ordinal = "3rd"
                        else:
                            ordinal = f"{num}th"
                        special_filters['level'] = ordinal
                        i += 1  # Skip next word
                        processed = True
                
                # 7. Birth Month Filter
                elif word in month_map:
                    special_filters['birth_month'] = month_map[word]
                    processed = True
                
                # 8. Position Level (Roman numerals)
                elif word in roman_map:
                    special_filters['position_level'] = roman_map[word]
                    processed = True
                
                # 9. Month abbreviations (jan, feb, etc.)
                elif word in ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec']:
                    month_abbr_map = {
                        'jan': 1, 'feb': 2, 'mar': 3, 'apr': 4, 'may': 5, 'jun': 6,
                        'jul': 7, 'aug': 8, 'sep': 9, 'oct': 10, 'nov': 11, 'dec': 12
                    }
                    special_filters['birth_month'] = month_abbr_map[word]
                    processed = True
                
                # 10. General text search (names, position titles)
                if not processed:
                    special_filters['search_terms'].append(word)
                
                i += 1
            
            # Build SQL query based on special filters
            conditions = []
            
            # Gender filter
            if special_filters['gender']:
                conditions.append("(LOWER(gender) = %s OR gender = %s)")
                params.extend([special_filters['gender'][0], special_filters['gender'][1]])
            
            # Status filter
            if special_filters['status']:
                conditions.append("status = %s")
                params.append(special_filters['status'])
            
            # Salary grade filter
            if special_filters['salary_grade']:
                conditions.append("salary_grade = %s")
                params.append(special_filters['salary_grade'])
            
            # Step increment filter
            if special_filters['step_increment']:
                conditions.append("step_increment = %s")
                params.append(special_filters['step_increment'])
            
            # Level filter
            if special_filters['level']:
                conditions.append("LOWER(level) LIKE %s")
                params.append(f"%{special_filters['level'].lower()}%")
            
            # Birth month filter
            if special_filters['birth_month']:
                conditions.append("MONTH(date_of_birth) = %s")
                params.append(special_filters['birth_month'])
            
            # Position level filter
            if special_filters['position_level']:
                conditions.append("position_title LIKE %s")
                params.append(f"% {special_filters['position_level']}")
            
            # General text search
            if special_filters['search_terms']:
                search_conditions = []
                for term in special_filters['search_terms']:
                    search_conditions.append("""(first_name LIKE %s OR last_name LIKE %s OR middle_name LIKE %s 
                                           OR position_title LIKE %s OR salary_grade LIKE %s
                                           OR item_no_new LIKE %s OR item_no_old LIKE %s)""")
                    search_param = f"%{term}%"
                    params.extend([search_param, search_param, search_param, 
                                 search_param, search_param, search_param, search_param])
                if search_conditions:
                    conditions.append("(" + " AND ".join(search_conditions) + ")") # type: ignore
            
            # Build final query
            if conditions:
                query += " AND " + " AND ".join(conditions)
            
            query += " ORDER BY item_no_new ASC"
            
            if params:
                cursor.execute(query, tuple(params))
            else:
                cursor.execute(query)
            
            data = cursor.fetchall()
            
            # Apply post-processing filters (age and loyalty)
            if special_filters['loyalty_years'] is not None or special_filters['age'] is not None:
                filtered_data = []
                for emp in data:
                    include = True
                    
                    # Loyalty filter
                    if special_filters['loyalty_years'] is not None:
                        loyalty = calculate_loyalty(emp['date_original_appointment'])
                        if loyalty['years'] != special_filters['loyalty_years']:
                            include = False
                    
                    # Age filter
                    if include and special_filters['age'] is not None:
                        age = calculate_age(emp['date_of_birth'])
                        if not (isinstance(age, int) and age == special_filters['age']):
                            include = False
                    
                    if include:
                        filtered_data.append(emp)
                
                data = filtered_data
                
    else:
        cursor.execute("SELECT * FROM employees WHERE is_active = 1 ORDER BY item_no_new ASC")
        data = cursor.fetchall()
    
    milestone_alerts = []
    birthday_alerts = []
    
    global milestones_list
    milestones_list = []

    show_modal = not session.get('alerts_shown', False)

    for index, emp in enumerate(data, start=1):
        emp['display_index'] = index  
        emp['age'] = calculate_age(emp['date_of_birth'])
        emp['is_birthday_today'] = is_birthday_today(emp['date_of_birth'])
        
        loyalty = calculate_loyalty(emp['date_original_appointment'])
        emp['loyalty_years'] = loyalty['years']
        emp['is_milestone'] = loyalty['is_milestone']
        
        full_name = f"{emp['last_name']}, {emp['first_name']}".upper()

        if emp['is_active'] == 1 and emp['is_birthday_today']:
            if show_modal:
                birthday_alerts.append({'full_name': full_name})
                add_notification("System", "Birthday Today", full_name, f"Celebrates birthday today! (Age: {emp['age']})", "info")

        if emp['is_active'] == 1 and loyalty['is_milestone_year']:
            if emp['loyalty_years'] >= 25: m_color, m_icon = "#D4AF37", "bi-trophy-fill"
            elif emp['loyalty_years'] >= 15: m_color, m_icon = "#C0C0C0", "bi-award-fill"
            else: m_color, m_icon = "#CD7F32", "bi-patch-check-fill"

            milestones_list.append({
                "name": full_name,
                "milestone": f"{emp['loyalty_years']} Year Milestone",
                "subtext": f"Appointed: {emp['date_original_appointment']}",
                "icon": m_icon,
                "color": m_color
            })

            if show_modal and emp['is_milestone']:
                milestone_alerts.append({'full_name': full_name, 'years': emp['loyalty_years']})
                add_notification("System", "Loyalty Milestone", full_name, f"Reached {emp['loyalty_years']} years of service", "success")
    
    if (milestone_alerts or birthday_alerts):
        session['alerts_shown'] = True 
    
    conn.close()
    return render_template('employees.html', 
                          employees=data, 
                          count=len(data), 
                          search_val=search, 
                          milestone_alerts=milestone_alerts, 
                          birthday_alerts=birthday_alerts,
                          unread_count=len(system_notifications))

# ---------------- EDIT/MANAGE/LOGOUT (NO CHANGES) ----------------
@app.route('/edit/<int:id>', methods=['GET', 'POST'])
def edit_employee(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        ln, fn = request.form.get('ln'), request.form.get('fn')
        sql = """UPDATE employees SET 
                  item_no_old=%s, item_no_new=%s, position_title=%s, salary_grade=%s, 
                  annual_salary_authorized=%s, annual_salary_actual=%s, step_increment=%s, level=%s, 
                  last_name=%s, first_name=%s, middle_name=%s, date_of_birth=%s, 
                  date_original_appointment=%s, date_last_promotion=%s, status=%s, gender=%s, is_active=%s
                  WHERE id=%s"""
        active_val = 1 if request.form.get('is_active') == '1' else 0
        val = (request.form.get('old_item'), request.form.get('new_item'), request.form.get('pos'), 
                request.form.get('sg'), request.form.get('auth'), request.form.get('act'), 
                request.form.get('step'), request.form.get('lvl'), ln, fn, 
                request.form.get('mn'), request.form.get('dob'), request.form.get('doa'), 
                request.form.get('dlp'), request.form.get('status'), request.form.get('gender'), 
                active_val, id)
        cursor.execute(sql, val)
        conn.commit()
        add_notification(session.get('username', 'Admin'), "Edited Record", f"{ln}, {fn}".upper(), f"Updated Item #{request.form.get('new_item')}", "warning")
        conn.close()
        flash('Employee record updated successfully!', 'success')
        return redirect(url_for('employees'))
    cursor.execute("SELECT * FROM employees WHERE id = %s", (id,))
    employee = cursor.fetchone()
    conn.close()
    return render_template('edit.html', emp=employee)

@app.route('/manage', methods=['GET', 'POST'])
def manage():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        if 'add' in request.form:
            ln, fn = request.form.get('ln'), request.form.get('fn')
            sql = """INSERT INTO employees (item_no_old, item_no_new, position_title, salary_grade, 
                      annual_salary_authorized, annual_salary_actual, step_increment, level, 
                      last_name, first_name, middle_name, date_of_birth, 
                      date_original_appointment, date_last_promotion, status, gender, is_active) 
                      VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s, 1)"""
            val = (request.form.get('old_item'), request.form.get('new_item'), request.form.get('pos'), 
                    request.form.get('sg'), request.form.get('auth'), request.form.get('act'), 
                    request.form.get('step'), request.form.get('lvl'), ln, fn, 
                    request.form.get('mn'), request.form.get('dob'), request.form.get('doa'), 
                    request.form.get('dlp'), request.form.get('status'), request.form.get('gender'))
            cursor.execute(sql, val)
            conn.commit()
            add_notification(session.get('username', 'Admin'), "Added Record", f"{ln}, {fn}".upper(), "Created new entry.", "success")
            return redirect(url_for('employees'))
        elif 'delete' in request.form:
            emp_id = request.form.get('emp_id')
            cursor.execute("SELECT last_name, first_name FROM employees WHERE id = %s", (emp_id,))
            emp = cursor.fetchone()
            name = f"{emp['last_name']}, {emp['first_name']}".upper() if emp else "Unknown"
            cursor.execute("UPDATE employees SET is_active = 0 WHERE id = %s", (emp_id,))
            conn.commit()
            add_notification(session.get('username', 'Admin'), "Deleted Record", name, "Employee moved to Inactive.", "danger")
            return redirect(url_for('employees'))
    cursor.execute("SELECT id, last_name, first_name FROM employees WHERE is_active = 1 ORDER BY last_name")
    all_emps = cursor.fetchall()
    conn.close()
    return render_template('manage.html', employees=all_emps, next_item=len(all_emps)+1)

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

# --------------- JOB-ORDERS ---------------
@app.route('/job-orders')
def job_orders():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    
    # Auto-deactivate expired contracts (real-time)
    today = datetime.now().date()
    cursor.execute("""
        UPDATE job_orders 
        SET is_active = 0 
        WHERE is_active = 1 AND contract_end_date < %s
    """, (today,))
    conn.commit()
    
    search = request.args.get('search', '').strip().lower()
    office_val = request.args.get('office', '').strip()
    sort_order = request.args.get('sort', 'asc').lower()  # 'asc' or 'desc'
    
    # Validate sort_order to prevent SQL injection
    if sort_order not in ['asc', 'desc']:
        sort_order = 'desc'
    
    base_query = "SELECT * FROM job_orders WHERE is_active = 1"
    params = []
    
    if office_val:
        base_query += " AND LOWER(office_assigned) = LOWER(%s)"
        params.append(office_val)
    
    if search:
        # If searching for "inactive" or "contract done", show only deleted records
        if search == 'inactive' or search == 'contract done':
            base_query = "SELECT * FROM job_orders WHERE is_active = 0"
            params = []
            if office_val:
                base_query += " AND LOWER(office_assigned) = LOWER(%s)"
                params.append(office_val)
        else:
            # Check if search is just a name or office (not a filter)
            is_name_search = not any(word in ['male', 'female', 'm', 'f'] or word.isdigit() 
                                     for word in search.split())
            
            # If it's a name/office search, include both active and inactive
            # Otherwise, only show active records
            if not is_name_search:
                base_query = "SELECT * FROM job_orders WHERE is_active = 1"
                params = []
                if office_val:
                    base_query += " AND LOWER(office_assigned) = LOWER(%s)"
                    params.append(office_val)
            
            words = search.split()
            conditions = []
            
            for word in words:
                if word in ['male', 'female', 'm', 'f']:
                    g_long = 'male' if word in ['male', 'm'] else 'female' if word in ['female', 'f'] else word
                    conditions.append("LOWER(gender) = %s")
                    params.append(g_long)
                elif word.isdigit():
                    if 1 <= int(word) <= 100:  # age
                        conditions.append("age = %s")
                        params.append(word)
                    elif len(word) <= 3:  # salary grade
                        conditions.append("salary_grade = %s")
                        params.append(word)
                else:
                    # name or office - search in both
                    conditions.append("(LOWER(name) LIKE %s OR LOWER(office_assigned) LIKE %s)")
                    params.extend([f"%{word}%", f"%{word}%"])
            
            if conditions:
                base_query += " AND " + " AND ".join(conditions)
    
    # Apply sort order
    base_query += f" ORDER BY id {sort_order.upper()}"
    cursor.execute(base_query, tuple(params))
    data = cursor.fetchall()
    
    conn.close()
    # Calculate next sort order for toggling
    next_sort = 'asc' if sort_order == 'desc' else 'desc'
    return render_template('job_orders.html', job_orders=data, count=len(data), search_val=search, office_val=office_val, sort_order=sort_order, next_sort=next_sort, unread_count=len(system_notifications))

@app.route('/job-orders/edit/<int:id>', methods=['GET', 'POST'])
def edit_job_order(id):
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        name = request.form.get('name')
        gender = request.form.get('gender')
        age = request.form.get('age')
        salary_grade = request.form.get('salary_grade')
        contract_start = request.form.get('contract_start_date')
        contract_end = request.form.get('contract_end_date')
        office = request.form.get('office_assigned')
        is_active = int(request.form.get('is_active', 1))
        
        sql = """UPDATE job_orders SET name=%s, gender=%s, age=%s, salary_grade=%s, 
                 contract_start_date=%s, contract_end_date=%s, office_assigned=%s, is_active=%s WHERE id=%s"""
        cursor.execute(sql, (name, gender, age, salary_grade, contract_start, contract_end, office, is_active, id))
        conn.commit()
        add_notification(session.get('username', 'Admin'), "Edited Record", name, "Updated Job Order information.", "warning")
        conn.close()
        flash('Job Order record updated successfully!', 'success')
        return redirect(url_for('job_orders'))
    
    cursor.execute("SELECT * FROM job_orders WHERE id = %s", (id,))
    job_order = cursor.fetchone()
    conn.close()
    return render_template('edit_job_order.html', job=job_order)

@app.route('/job-orders/manage', methods=['GET', 'POST'])
def manage_job_orders():
    if not session.get('logged_in'):
        return redirect(url_for('login'))
    conn = get_db_connection()
    cursor = conn.cursor(dictionary=True)
    if request.method == 'POST':
        if 'add' in request.form:
            name = request.form.get('name')
            gender = request.form.get('gender')
            age = request.form.get('age')
            salary_grade = request.form.get('salary_grade')
            contract_start = request.form.get('contract_start_date')
            contract_end = request.form.get('contract_end_date')
            office = request.form.get('office_assigned')
            
            sql = """INSERT INTO job_orders (name, gender, age, salary_grade, contract_start_date, contract_end_date, office_assigned) 
                     VALUES (%s,%s,%s,%s,%s,%s,%s)"""
            cursor.execute(sql, (name, gender, age, salary_grade, contract_start, contract_end, office))
            conn.commit()
            add_notification(session.get('username', 'Admin'), "Added Record", name, "Created new Job Order entry.", "success")
            return redirect(url_for('job_orders'))
        elif 'delete' in request.form:
            job_id = request.form.get('job_id')
            cursor.execute("SELECT name FROM job_orders WHERE id = %s", (job_id,))
            job = cursor.fetchone()
            name = job['name'] if job else "Unknown"
            cursor.execute("UPDATE job_orders SET is_active = 0 WHERE id = %s", (job_id,))
            conn.commit()
            add_notification(session.get('username', 'Admin'), "Contract Done", name, "Job Order contract marked as completed.", "warning")
            return redirect(url_for('job_orders'))
        elif 'renew' in request.form:
            job_id = request.form.get('job_id')
            cursor.execute("SELECT name FROM job_orders WHERE id = %s", (job_id,))
            job = cursor.fetchone()
            name = job['name'] if job else "Unknown"
            cursor.execute("UPDATE job_orders SET is_active = 1 WHERE id = %s", (job_id,))
            conn.commit()
            add_notification(session.get('username', 'Admin'), "Contract Renewed", name, "Job Order contract renewed and reactivated.", "success")
            return redirect(url_for('job_orders'))
    
    cursor.execute("SELECT id, name FROM job_orders WHERE is_active = 1 ORDER BY id DESC")
    all_jobs = cursor.fetchall()
    cursor.execute("SELECT id, name FROM job_orders WHERE is_active = 0 ORDER BY id DESC")
    inactive_jobs = cursor.fetchall()
    conn.close()
    return render_template('manage_job_orders.html', job_orders=all_jobs, inactive_jobs=inactive_jobs, unread_count=len(system_notifications))

if __name__ == '__main__':
    # Get port from .env, default to 5001 if not found
    port = int(os.getenv('APP_PORT', 5001))
    # Using host='0.0.0.0' ensures it is visible on the network regardless of IP changes
    app.run(debug=True, host='0.0.0.0', port=port)