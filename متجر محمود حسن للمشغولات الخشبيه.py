# -*- coding: utf-8 -*-
import os
os.environ['PYTHONIOENCODING'] = 'utf-8'

from flask import Flask, render_template, request, redirect, url_for, flash, session, jsonify
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import json
from datetime import datetime
import uuid

app = Flask(__name__)
app.secret_key = 'mahmoud_hassan_woodcraft_secret_key_2024'
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# إنشاء مجلد الصور إذا لم يكن موجوداً
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs('static/css', exist_ok=True)
os.makedirs('templates', exist_ok=True)

# بيانات المتجر
STORE_DATA = {
    'products': [],
    'orders': [],
    'admin_password': generate_password_hash('admin123')  # كلمة مرور الإدارة
}

# تحميل البيانات من ملف JSON إذا كان موجوداً
def load_data():
    global STORE_DATA
    try:
        if os.path.exists('store_data.json'):
            with open('store_data.json', 'r', encoding='utf-8') as f:
                STORE_DATA = json.load(f)
    except:
        pass

# حفظ البيانات في ملف JSON
def save_data():
    try:
        with open('store_data.json', 'w', encoding='utf-8') as f:
            json.dump(STORE_DATA, f, ensure_ascii=False, indent=2)
    except:
        pass

# تحميل البيانات عند بدء التطبيق
load_data()

# الصفحة الرئيسية
@app.route('/')
def home():
    return render_template('index.html', products=STORE_DATA['products'])

# صفحة المنتجات
@app.route('/products')
def products():
    search_query = request.args.get('search', '')
    filtered_products = STORE_DATA['products']
    
    if search_query:
        filtered_products = [
            product for product in STORE_DATA['products']
            if search_query.lower() in product['name'].lower() or 
               search_query.lower() in product['description'].lower() or
               search_query.lower() in product.get('category', '').lower()
        ]
    
    return render_template('products.html', products=filtered_products, search_query=search_query)

# صفحة المنتج الواحد
@app.route('/product/<product_id>')
def product_detail(product_id):
    product = next((p for p in STORE_DATA['products'] if p['id'] == product_id), None)
    if not product:
        flash('المنتج غير موجود', 'error')
        return redirect(url_for('products'))
    return render_template('product_detail.html', product=product)

# إضافة منتج للسلة
@app.route('/add_to_cart', methods=['POST'])
def add_to_cart():
    product_id = request.form.get('product_id')
    quantity = int(request.form.get('quantity', 1))
    
    if 'cart' not in session:
        session['cart'] = []
    
    # البحث عن المنتج
    product = next((p for p in STORE_DATA['products'] if p['id'] == product_id), None)
    if not product:
        return jsonify({'success': False, 'message': 'المنتج غير موجود'})
    
    # إضافة للسلة
    cart_item = {
        'product_id': product_id,
        'name': product['name'],
        'price': product['price'],
        'quantity': quantity,
        'image': product['image']
    }
    
    session['cart'].append(cart_item)
    session.modified = True
    
    return jsonify({'success': True, 'message': 'تم إضافة المنتج للسلة'})

# عرض السلة
@app.route('/cart')
def cart():
    cart_items = session.get('cart', [])
    total = sum(item['price'] * item['quantity'] for item in cart_items)
    return render_template('cart.html', cart_items=cart_items, total=total)

# إزالة من السلة
@app.route('/remove_from_cart/<int:index>')
def remove_from_cart(index):
    if 'cart' in session and 0 <= index < len(session['cart']):
        session['cart'].pop(index)
        session.modified = True
        flash('تم إزالة المنتج من السلة', 'success')
    return redirect(url_for('cart'))

# إتمام الشراء
@app.route('/checkout', methods=['GET', 'POST'])
def checkout():
    if request.method == 'POST':
        cart_items = session.get('cart', [])
        if not cart_items:
            flash('السلة فارغة', 'error')
            return redirect(url_for('cart'))
        
        # بيانات العميل
        customer_data = {
            'name': request.form.get('name'),
            'email': request.form.get('email'),
            'phone': request.form.get('phone'),
            'address': request.form.get('address')
        }
        
        # إنشاء الطلب
        order = {
            'id': str(uuid.uuid4()),
            'customer': customer_data,
            'items': cart_items.copy(),
            'total': sum(item['price'] * item['quantity'] for item in cart_items),
            'date': datetime.now().isoformat(),
            'status': 'جديد'
        }
        
        STORE_DATA['orders'].append(order)
        save_data()
        
        # تفريغ السلة
        session['cart'] = []
        session.modified = True
        
        flash(f'تم إرسال طلبك بنجاح! رقم الطلب: {order["id"][:8]}', 'success')
        return redirect(url_for('home'))
    
    cart_items = session.get('cart', [])
    total = sum(item['price'] * item['quantity'] for item in cart_items)
    return render_template('checkout.html', cart_items=cart_items, total=total)

# تسجيل دخول الإدارة
@app.route('/admin/login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        password = request.form.get('password')
        if check_password_hash(STORE_DATA['admin_password'], password):
            session['admin'] = True
            flash('مرحباً بك في لوحة الإدارة', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('كلمة المرور غير صحيحة', 'error')
    
    return render_template('admin_login.html')

# لوحة الإدارة
@app.route('/admin')
def admin_dashboard():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    return render_template('admin_dashboard.html', 
                         products=STORE_DATA['products'],
                         orders=STORE_DATA['orders'])

# إضافة منتج جديد
@app.route('/admin/add_product', methods=['GET', 'POST'])
def add_product():
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    if request.method == 'POST':
        # التحقق من الملف المرفوع
        if 'image' not in request.files:
            flash('يجب اختيار صورة للمنتج', 'error')
            return redirect(request.url)
        
        file = request.files['image']
        if file.filename == '':
            flash('يجب اختيار صورة للمنتج', 'error')
            return redirect(request.url)
        
        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            filename = f"{uuid.uuid4()}_{filename}"
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            
            # إنشاء المنتج
            product = {
                'id': str(uuid.uuid4()),
                'name': request.form.get('name'),
                'description': request.form.get('description'),
                'price': float(request.form.get('price')),
                'image': f'uploads/{filename}',
                'category': request.form.get('category'),
                'date_added': datetime.now().isoformat()
            }
            
            STORE_DATA['products'].append(product)
            save_data()
            
            flash('تم إضافة المنتج بنجاح', 'success')
            return redirect(url_for('admin_dashboard'))
    
    return render_template('add_product.html')

# حذف منتج
@app.route('/admin/delete_product/<product_id>')
def delete_product(product_id):
    if not session.get('admin'):
        return redirect(url_for('admin_login'))
    
    STORE_DATA['products'] = [p for p in STORE_DATA['products'] if p['id'] != product_id]
    save_data()
    flash('تم حذف المنتج', 'success')
    return redirect(url_for('admin_dashboard'))

# تسجيل خروج الإدارة
@app.route('/admin/logout')
def admin_logout():
    session.pop('admin', None)
    flash('تم تسجيل الخروج', 'info')
    return redirect(url_for('home'))

# التحقق من أنواع الملفات المسموحة
def allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

if __name__ == '__main__':
    import sys
    import codecs
    
    # إعداد الترميز للوحة التحكم
    if sys.platform.startswith('win'):
        sys.stdout = codecs.getwriter('utf-8')(sys.stdout.detach())
        sys.stderr = codecs.getwriter('utf-8')(sys.stderr.detach())
    
    try:
        print("🚀 بدء تشغيل متجر محمود حسن للمشغولات الخشبية...")
        print("📍 الرابط: http://127.0.0.1:5000")
        print("🔑 لوحة الإدارة: http://127.0.0.1:5000/admin/login")
        print("🔐 كلمة مرور الإدارة: admin123")
        print("-" * 50)
        app.run(debug=True, host='127.0.0.1', port=5000)
    except UnicodeEncodeError:
        # في حالة فشل الترميز، تشغيل بدون رسائل عربية
        app.run(debug=True, host='127.0.0.1', port=5000)